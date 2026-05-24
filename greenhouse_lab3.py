import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
from datetime import datetime

DB_PATH = Path("greenhouse.db")


@dataclass
class Rule:
    rule_id: int
    name: str
    priority: int
    temp_term: str
    humidity_term: str
    time_term: str
    plant_term: str
    action_minutes: float


def triangular(x: float, a: float, b: float, c: float) -> float:
    if a == b and x == a: return 1.0
    if b == c and x == c: return 1.0
    if x <= a or x >= c: return 0.0
    if x == b: return 1.0
    if a < x < b: return (x - a) / (b - a)
    return (c - x) / (c - b)


def trapezoidal(x: float, a: float, b: float, c: float, d: float) -> float:
    if x < a or x > d: return 0.0
    if b <= x <= c: return 1.0
    if a <= x < b:
        return (x - a) / (b - a) if b != a else 1.0
    if c < x <= d:
        return (d - x) / (d - c) if d != c else 1.0
    return 0.0


def clamp(value: float, min_value: float = 0.0, max_value: float = 1.0) -> float:
    return max(min_value, min(value, max_value))


# ==============================================================================
# ФАЗЗИФИКАЦИЯ
# ==============================================================================

def fuzzify_temp(temp: float) -> Dict[str, float]:
    low = trapezoidal(temp, 0.0, 0.0, 15.0, 25.0)
    med = triangular(temp, 20.0, 30.0, 40.0)
    high = trapezoidal(temp, 35.0, 45.0, 45.0, 45.0)
    return {"низкая": clamp(low), "средняя": clamp(med), "высокая": clamp(high)}


def fuzzify_humidity(hum: float) -> Dict[str, float]:
    low = trapezoidal(hum, 0.0, 0.0, 30.0, 50.0)
    med = triangular(hum, 40.0, 60.0, 80.0)
    high = trapezoidal(hum, 70.0, 90.0, 100.0, 100.0)
    return {"низкая": clamp(low), "средняя": clamp(med), "высокая": clamp(high)}


def fuzzify_time(hour: int) -> Dict[str, float]:
    night1 = trapezoidal(hour, 0.0, 0.0, 4.0, 7.0)
    night2 = trapezoidal(hour, 21.0, 23.0, 24.0, 24.0)
    night = max(night1, night2)
    morning = triangular(hour, 6.0, 8.0, 11.0)
    day = triangular(hour, 10.0, 14.0, 18.0)
    evening = triangular(hour, 16.0, 19.0, 22.0)
    return {
        "ночь": clamp(night),
        "утро": clamp(morning),
        "день": clamp(day),
        "вечер": clamp(evening),
    }


def fuzzify_plant(plant_type: str) -> Dict[str, float]:
    plant_lower = plant_type.lower()
    if plant_lower in ["папоротник", "огурец", "салат"]:
        return {"влаголюбивое": 1.0, "умеренное": 0.0, "засухоустойчивое": 0.0}
    elif plant_lower in ["кактус", "алоэ"]:
        return {"влаголюбивое": 0.0, "умеренное": 0.0, "засухоустойчивое": 1.0}
    else:
        return {"влаголюбивое": 0.0, "умеренное": 1.0, "засухоустойчивое": 0.0}


# ==============================================================================
# БАЗА ДАННЫХ
# ==============================================================================

def create_schema(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    # Таблица правил
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS control_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            priority INTEGER NOT NULL,
            temp_term TEXT NOT NULL,
            humidity_term TEXT NOT NULL,
            time_term TEXT NOT NULL,
            plant_term TEXT NOT NULL,
            action_minutes REAL NOT NULL
        )
    """)
    # Таблица истории запросов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS query_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            hour INTEGER NOT NULL,
            plant_type TEXT NOT NULL,
            result_minutes REAL NOT NULL
        )
    """)
    conn.commit()


def seed_knowledge_base(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM control_rules")
    if cursor.fetchone()[0] > 0:
        return

    rules = [
        ("R1_Влаголюб_Жарко_Сухо_День", 10, "высокая", "низкая", "день", "влаголюбивое", 25.0),
        ("R2_Влаголюб_Жарко_Сухо_Вечер", 9, "высокая", "низкая", "вечер", "влаголюбивое", 20.0),
        ("R3_Влаголюб_Норма_Норма_Утро", 8, "средняя", "средняя", "утро", "влаголюбивое", 15.0),
        ("R4_Влаголюб_Холодно_Влажно_Ночь", 3, "низкая", "высокая", "ночь", "влаголюбивое", 0.0),
        ("R5_Умерен_Жарко_Сухо_День", 10, "высокая", "низкая", "день", "умеренное", 20.0),
        ("R6_Умерен_Жарко_Сухо_Вечер", 9, "высокая", "низкая", "вечер", "умеренное", 15.0),
        ("R7_Умерен_Норма_Норма_Утро", 7, "средняя", "средняя", "утро", "умеренное", 10.0),
        ("R8_Умерен_Норма_Влажно_День", 6, "средняя", "высокая", "день", "умеренное", 5.0),
        ("R9_Умерен_Холодно_Влажно_Ночь", 2, "низкая", "высокая", "ночь", "умеренное", 0.0),
        ("R10_Засуха_Жарко_Сухо_День", 8, "высокая", "низкая", "день", "засухоустойчивое", 10.0),
        ("R11_Засуха_Норма_Норма", 5, "средняя", "средняя", "любое", "засухоустойчивое", 5.0),
        ("R12_Засуха_Холодно_Влажно", 2, "низкая", "высокая", "любое", "засухоустойчивое", 0.0),
        ("R13_Ночь_Любое_Влажно", 4, "любое", "высокая", "ночь", "любое", 0.0),
        ("R14_Ночь_Жарко_Сухо", 7, "высокая", "низкая", "ночь", "любое", 8.0),
    ]

    cursor.executemany("""
        INSERT INTO control_rules(name, priority, temp_term, humidity_term, time_term, plant_term, action_minutes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, rules)
    conn.commit()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database() -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='control_rules'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(control_rules)")
            existing_cols = [row[1] for row in cursor.fetchall()]
            if 'time_term' not in existing_cols or 'plant_term' not in existing_cols:
                cursor.execute("DROP TABLE IF EXISTS control_rules")
                cursor.execute("DROP TABLE IF EXISTS query_history")
                conn.commit()

        create_schema(conn)
        seed_knowledge_base(conn)


def save_query(conn: sqlite3.Connection, temp: float, humidity: float, hour: int,
               plant_type: str, result_minutes: float) -> None:
    """Сохраняет запрос в историю"""
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO query_history(timestamp, temperature, humidity, hour, plant_type, result_minutes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (timestamp, temp, humidity, hour, plant_type, result_minutes))
    conn.commit()


def view_history(conn: sqlite3.Connection) -> None:
    """Показывает историю запросов"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, timestamp, temperature, humidity, hour, plant_type, result_minutes
        FROM query_history
        ORDER BY id DESC
        LIMIT 10
    """)
    rows = cursor.fetchall()

    if not rows:
        print("\n История пуста. Еще не было запросов.")
        return

    print("\n" + "=" * 90)
    print(" ИСТОРИЯ ЗАПРОСОВ (последние 10)")
    print("=" * 90)
    print(f"{'ID':<4} {'Дата/Время':<18} {'Temp':>6} {'Hum':>5} {'Hour':>5} {'Plant':<15} {'Result':>8}")
    print("-" * 90)

    for row in rows:
        print(f"{row[0]:<4} {row[1]:<18} {row[2]:>6.1f}°C {row[3]:>5.1f}% {row[4]:>5} {row[5]:<15} {row[6]:>7.2f} мин")

    print("=" * 90)
    print(f"Всего запросов в истории: {cursor.execute('SELECT COUNT(*) FROM query_history').fetchone()[0]}")


def load_rules(conn: sqlite3.Connection) -> List[Rule]:
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, priority, temp_term, humidity_term, time_term, plant_term, action_minutes 
        FROM control_rules 
        ORDER BY priority DESC
    """)
    rows = cursor.fetchall()
    return [
        Rule(row["id"], row["name"], row["priority"], row["temp_term"],
             row["humidity_term"], row["time_term"], row["plant_term"], row["action_minutes"])
        for row in rows
    ]


# ==============================================================================
# ЛОГИЧЕСКИЙ ВЫВОД
# ==============================================================================

def get_membership_value(term: str, memberships: Dict[str, float]) -> float:
    if term in ("любое", "любая"):
        return 1.0
    return memberships.get(term, 0.0)


def evaluate_rules(
        rules: List[Rule],
        temp_membership: Dict[str, float],
        humidity_membership: Dict[str, float],
        time_membership: Dict[str, float],
        plant_membership: Dict[str, float],
) -> List[Dict[str, float]]:
    evaluated: List[Dict[str, float]] = []

    for rule in rules:
        mu_temp = get_membership_value(rule.temp_term, temp_membership)
        mu_hum = get_membership_value(rule.humidity_term, humidity_membership)
        mu_time = get_membership_value(rule.time_term, time_membership)
        mu_plant = get_membership_value(rule.plant_term, plant_membership)

        firing_strength = min(mu_temp, mu_hum, mu_time, mu_plant)
        weighted_strength = firing_strength * rule.priority

        evaluated.append({
            "name": rule.name,
            "mu_temp": mu_temp,
            "mu_hum": mu_hum,
            "mu_time": mu_time,
            "mu_plant": mu_plant,
            "firing_strength": firing_strength,
            "weighted_strength": weighted_strength,
            "action_minutes": rule.action_minutes,
        })

    evaluated.sort(key=lambda item: item["weighted_strength"], reverse=True)
    return evaluated


def defuzzify_duration(evaluated_rules: List[Dict[str, float]]) -> float:
    numerator = 0.0
    denominator = 0.0
    for item in evaluated_rules:
        numerator += item["weighted_strength"] * item["action_minutes"]
        denominator += item["weighted_strength"]
    return (numerator / denominator) if denominator != 0 else 0.0


# ==============================================================================
# ИНТЕРФЕЙС
# ==============================================================================

def print_memberships(title: str, memberships: Dict[str, float]) -> None:
    print(title)
    for term, value in memberships.items():
        print(f"  {term:<18} -> {value:.3f}")


def print_evaluation(evaluated_rules: List[Dict[str, float]]) -> None:
    print("\nТАБЛИЦА СРАБОТАВШИХ ПРАВИЛ")
    print("-" * 115)
    print(
        f"{'Правило':<30} | {'µ_temp':>6} | {'µ_hum':>6} | {'µ_time':>6} | {'µ_plant':>7} | {'min':>6} | {'Вес':>8} | {'Мин.':>6}")
    print("-" * 115)
    for item in evaluated_rules:
        if item["firing_strength"] > 0:
            print(
                f"{item['name']:<30} | "
                f"{item['mu_temp']:>6.3f} | "
                f"{item['mu_hum']:>6.3f} | "
                f"{item['mu_time']:>6.3f} | "
                f"{item['mu_plant']:>7.3f} | "
                f"{item['firing_strength']:>6.3f} | "
                f"{item['weighted_strength']:>8.3f} | "
                f"{item['action_minutes']:>6.1f}"
            )
    print("-" * 115)


def run_inference(conn: sqlite3.Connection, temp: float, humidity: float, hour: int, plant_type: str) -> float:
    rules = load_rules(conn)
    temp_mem = fuzzify_temp(temp)
    hum_mem = fuzzify_humidity(humidity)
    time_mem = fuzzify_time(hour)
    plant_mem = fuzzify_plant(plant_type)

    print("\n1. ФАЗЗИФИКАЦИЯ ВХОДНЫХ ДАННЫХ")
    print_memberships("Степени принадлежности ТЕМПЕРАТУРЫ:", temp_mem)
    print()
    print_memberships("Степени принадлежности ВЛАЖНОСТИ:", hum_mem)
    print()
    print_memberships("Степени принадлежности ВРЕМЕНИ СУТОК:", time_mem)
    print()
    print_memberships("Степени принадлежности ТИПА РАСТЕНИЯ:", plant_mem)

    evaluated = evaluate_rules(rules, temp_mem, hum_mem, time_mem, plant_mem)
    final_duration = max(0.0, min(30.0, defuzzify_duration(evaluated)))

    print_evaluation(evaluated)

    print("\n2. ДЕФАЗЗИФИКАЦИЯ И РЕШЕНИЕ")
    print(f"Итоговое время полива: {final_duration:.2f} минут")
    print("-" * 40)
    if final_duration > 0.5:
        print(f" РЕШЕНИЕ: ВКЛЮЧИТЬ ПОЛИВ на {final_duration:.2f} мин.")
    else:
        print(f" РЕШЕНИЕ: ПОЛИВ НЕ ТРЕБУЕТСЯ.")
    print("-" * 40)

    return final_duration


def main() -> None:
    initialize_database()
    print(f"База знаний загружена. Файл БД: {DB_PATH.resolve()}\n")

    with get_connection() as conn:
        # Показываем историю при запуске
        view_history(conn)

        print("\n" + "=" * 70)
        print("СИСТЕМА УПРАВЛЕНИЯ ПОЛИВОМ ТЕПЛИЦЫ")
        print("=" * 70)
        print("Доступные типы растений:")
        print("  - Влаголюбивые: папоротник, огурцы, салат")
        print("  - Умеренные: томаты, перец, баклажаны")
        print("  - Засухоустойчивые: кактус, алоэ\n")

        try:
            temp = float(input("Введите температуру в теплице (°C, 0-50): "))
            humidity = float(input("Введите влажность почвы (% 0-100): "))
            hour = int(input("Введите время суток (часы 0-23): "))
            plant_type = input("Введите тип растения (томаты/папоротник/кактус): ").strip() or "томаты"

            print("\n" + "=" * 70)
            print(
                f"ВХОДНЫЕ ДАННЫЕ:\n  Температура: {temp}°C\n  Влажность: {humidity}%\n  Время: {hour:02d}:00\n  Растение: {plant_type}")
            print("=" * 70)

            # Выполняем вывод и получаем результат
            result = run_inference(conn, temp, humidity, hour, plant_type)

            # Сохраняем в историю
            save_query(conn, temp, humidity, hour, plant_type, result)
            print(f"\n Запрос сохранен в историю (ID: {cursor.lastrowid if (cursor := conn.cursor()) else 'N/A'})")

            # Спрашиваем, хочет ли пользователь продолжить
            while True:
                cont = input("\n Хотите сделать еще один запрос? (да/нет): ").strip().lower()
                if cont in ("да", "д", "yes", "y"):
                    print("\n" + "=" * 70)
                    temp = float(input("Введите температуру в теплице (°C, 0-50): "))
                    humidity = float(input("Введите влажность почвы (% 0-100): "))
                    hour = int(input("Введите время суток (часы 0-23): "))
                    plant_type = input("Введите тип растения (томаты/папоротник/кактус): ").strip() or "томаты"

                    print("\n" + "=" * 70)
                    print(
                        f"ВХОДНЫЕ ДАННЫЕ:\n  Температура: {temp}°C\n  Влажность: {humidity}%\n  Время: {hour:02d}:00\n  Растение: {plant_type}")
                    print("=" * 70)

                    result = run_inference(conn, temp, humidity, hour, plant_type)
                    save_query(conn, temp, humidity, hour, plant_type, result)
                    print(f"\n Запрос сохранен в историю")
                elif cont in ("нет", "н", "no", "n"):
                    print("\n Финальная история запросов:")
                    view_history(conn)
                    break
                else:
                    print("Пожалуйста, введите 'да' или 'нет'")

        except ValueError:
            print(" Ошибка: введите корректные числа.")


if __name__ == "__main__":
    main()