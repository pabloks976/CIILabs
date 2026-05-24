import sqlite3
from pathlib import Path

DB_PATH = Path("greenhouse.db")

print(f"Проверка файла: {DB_PATH.resolve()}\n")

try:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Проверяем, есть ли таблица истории
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='query_history'")
    if not cursor.fetchone():
        print(" Таблица query_history не найдена в базе.")
    else:
        cursor.execute("SELECT * FROM query_history ORDER BY id DESC")
        rows = cursor.fetchall()

        print(f"{'ID':<4} {'Дата':<20} {'Temp':>6} {'Plant':<12} {'Result':>8}")
        print("-" * 55)
        for row in rows:
            # row: (id, timestamp, temp, humidity, hour, plant, result)
            print(f"{row[0]:<4} {row[1]:<20} {row[2]:>6.1f}°C {row[5]:<12} {row[6]:>7.2f} мин")

    conn.close()
except Exception as e:
    print(f"Ошибка: {e}")