import matplotlib.pyplot as plt
import numpy as np


def triangular_membership(x: float, a: float, b: float, c: float) -> float:
    """
    Расчёт степени принадлежности по треугольной функции.
    Параметры:
        a - левая граница (μ = 0)
        b - вершина (μ = 1)
        c - правая граница (μ = 0)
    Условие: a < b < c
    """
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    else:  # b < x < c
        return (c - x) / (c - b)


def main():
    print("=== Лабораторная работа №2. Нечёткая логика ===")
    print("Предметная область: Погода (Температура)")
    print("-" * 40)

    # 1. Задание нечётких множеств (название: (a, b, c))
    # Параметры выбраны так, чтобы множества плавно перекрывались
    fuzzy_sets = {
        "Холодно": (-15, -5, 5),
        "Прохладно": (0, 10, 20),
        "Тепло": (15, 25, 35),
        "Жарко": (30, 40, 50)
    }

    try:
        temp = float(input("\nВведите текущую температуру (°C): "))
    except ValueError:
        print(" Ошибка: введите корректное числовое значение.")
        return

    print(f"\n  Температура: {temp}°C")
    print(f"{'Лингв. термин':<12} | {'Параметры (a, b, c)':<18} | {'μ(x) (степень принадл.)':<20}")
    print("=" * 58)

    results = []
    for name, params in fuzzy_sets.items():
        a, b, c = params
        mu = triangular_membership(temp, a, b, c)
        results.append((name, params, mu))
        print(f"{name:<12} | {str(params):<18} | {mu:.4f}")

    # 2. Визуализация
    try:
        plot_membership_functions(fuzzy_sets, temp)
    except Exception as e:
        print(f"\n  Не удалось построить график (возможно, не установлен matplotlib): {e}")


def plot_membership_functions(fuzzy_sets: dict, input_val: float):
    """Строит графики функций принадлежности и вертикальную линию введённого значения."""
    x_range = np.linspace(-20, 55, 500)

    plt.figure(figsize=(9, 5))
    for name, params in fuzzy_sets.items():
        a, b, c = params
        y = [triangular_membership(xi, a, b, c) for xi in x_range]
        plt.plot(x_range, y, linewidth=2, label=name)

    # Вертикальная линия введённой температуры
    plt.axvline(input_val, color='red', linestyle='--', linewidth=1.5,
                label=f'Введено: {input_val}°C')

    plt.title('Треугольные функции принадлежности температуры')
    plt.xlabel('Температура (°C)')
    plt.ylabel('Степень принадлежности μ(x)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.ylim(0, 1.05)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()