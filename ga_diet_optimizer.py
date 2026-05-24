import numpy as np
import pandas as pd
import itertools
import matplotlib.pyplot as plt
from typing import List, Tuple
import random
import time
import math

# ================= КОНСТАНТЫ =================
RUB_PER_USD = 90
DEMO_MODE = True  # Включить демонстрацию операций

# ================= 1. ГЕНЕРАЦИЯ ДАННЫХ =================
random.seed(123)
np.random.seed(123)

base_products = [
    {"name": "Курица", "base_price": 2.5 * 90, "base_cal": 250, "base_prot": 45, "base_fat": 3, "base_carb": 0},
    {"name": "Рис", "base_price": 0.8 * 90, "base_cal": 215, "base_prot": 5, "base_fat": 2, "base_carb": 45},
    {"name": "Брокколи", "base_price": 1.0 * 90, "base_cal": 55, "base_prot": 4, "base_fat": 0.5, "base_carb": 11},
    {"name": "Яйца", "base_price": 1.2 * 90, "base_cal": 140, "base_prot": 12, "base_fat": 10, "base_carb": 1},
    {"name": "Лосось", "base_price": 4.0 * 90, "base_cal": 300, "base_prot": 34, "base_fat": 18, "base_carb": 0},
    {"name": "Овсянка", "base_price": 0.6 * 90, "base_cal": 150, "base_prot": 5, "base_fat": 3, "base_carb": 27},
    {"name": "Банан", "base_price": 0.5 * 90, "base_cal": 105, "base_prot": 1, "base_fat": 0.5, "base_carb": 27},
    {"name": "Творог", "base_price": 1.3 * 90, "base_cal": 100, "base_prot": 17, "base_fat": 0, "base_carb": 6},
    {"name": "Миндаль", "base_price": 1.5 * 90, "base_cal": 160, "base_prot": 6, "base_fat": 14, "base_carb": 6},
    {"name": "Гречка", "base_price": 0.7 * 90, "base_cal": 155, "base_prot": 6, "base_fat": 1, "base_carb": 33}
]

products_data = []
for i in range(50):
    base = base_products[i % len(base_products)]
    variation = random.uniform(0.8, 1.2)

    products_data.append({
        "name": f"{base['name']} (var {i + 1})",
        "price": round(base['base_price'] * variation, 2),
        "cal": int(base['base_cal'] * variation),
        "prot": int(base['base_prot'] * variation),
        "fat": round(base['base_fat'] * variation, 1),
        "carb": int(base['base_carb'] * variation)
    })

df = pd.DataFrame(products_data)
N = len(df)
K = 5
norms = {"cal": 1200, "prot": 70, "fat": 40, "carb": 100}

# ================= 2. МАССИВЫ =================
prices = df["price"].values
cals = df["cal"].values
prots = df["prot"].values
fats = df["fat"].values
carbs = df["carb"].values


# ================= 3. FITNESS =================
def calc_fitness_fast(chrom: List[int], penalty_weight: float = 1000) -> float:
    total_cost = sum(prices[i] for i in chrom)
    deficit = (max(0, norms["cal"] - sum(cals[i] for i in chrom)) +
               max(0, norms["prot"] - sum(prots[i] for i in chrom)) +
               max(0, norms["fat"] - sum(fats[i] for i in chrom)) +
               max(0, norms["carb"] - sum(carbs[i] for i in chrom)))
    return -total_cost - penalty_weight * deficit


# ================= 4. ВСПОМОГАТЕЛЬНЫЕ =================
def repair_chromosome(chrom: List[int], k: int) -> List[int]:
    unique = list(dict.fromkeys(chrom))
    missing = k - len(unique)
    if missing < 0:
        return unique[:k]
    used = set(unique)
    pool = [i for i in range(N) if i not in used]
    unique.extend(random.sample(pool, min(missing, len(pool))))
    return unique


def get_product_names(chrom: List[int]) -> List[str]:
    """Получить имена продуктов из хромосомы"""
    return [df.iloc[i]['name'] for i in chrom]


def print_chromosome(label: str, chrom: List[int]):
    """Красиво вывести хромосому"""
    names = get_product_names(chrom)
    costs = [f"{prices[i]:.0f}₽" for i in chrom]
    print(f"  {label}:")
    print(f"    Индексы: {chrom}")
    print(f"    Продукты: {names}")
    print(f"    Цены: {costs}")
    print(f"    Сумма: {sum(prices[i] for i in chrom):.2f}₽")


# ================= 5. СКРЕЩИВАНИЕ С ДЕМОНСТРАЦИЕЙ =================
def crossover_uniform(p1: List[int], p2: List[int], demo: bool = False) -> List[int]:
    """Равномерное скрещивание"""
    if demo:
        print("\n Uniform Crossover (Равномерное):")
        print_chromosome("Родитель 1", p1)
        print_chromosome("Родитель 2", p2)

    child = []
    choices = []
    for i in range(K):
        if random.random() < 0.5:
            child.append(p1[i])
            choices.append(f"П1[{i}]")
        else:
            child.append(p2[i])
            choices.append(f"П2[{i}]")

    if demo:
        print(f"    Выбор: {choices}")
        print_chromosome("Потомок (до repair)", child)

    child = repair_chromosome(child, K)

    if demo:
        print_chromosome("Потомок (после repair)", child)

    return child


def crossover_single_point(p1: List[int], p2: List[int], demo: bool = False) -> List[int]:
    """Одноточечное скрещивание"""
    pt = random.randint(1, K - 1)

    if demo:
        print(f"\n SinglePoint Crossover (точка разделения: {pt}):")
        print_chromosome("Родитель 1", p1)
        print_chromosome("Родитель 2", p2)
        print(f"    П1[:{pt}] = {get_product_names(p1[:pt])}")
        print(f"    П2[{pt}:] = {get_product_names(p2[pt:])}")

    child = p1[:pt] + p2[pt:]

    if demo:
        print_chromosome("Потомок (до repair)", child)

    child = repair_chromosome(child, K)

    if demo:
        print_chromosome("Потомок (после repair)", child)

    return child


def crossover_subset(p1: List[int], p2: List[int], demo: bool = False) -> List[int]:
    """Скрещивание подмножеством"""
    take_from_p1 = random.randint(1, K - 1)

    if demo:
        print(f"\n Subset Crossover (берём {take_from_p1} от П1):")
        print_chromosome("Родитель 1", p1)
        print_chromosome("Родитель 2", p2)

    child = random.sample(p1, take_from_p1)
    remaining = K - len(child)
    pool = [g for g in p2 if g not in child]
    child.extend(random.sample(pool, min(remaining, len(pool))))

    if demo:
        print_chromosome("Потомок (до repair)", child)

    child = repair_chromosome(child, K)

    if demo:
        print_chromosome("Потомок (после repair)", child)

    return child


crossover_methods = {
    "Uniform": crossover_uniform,
    "SinglePoint": crossover_single_point,
    "Subset": crossover_subset
}


# ================= 6. МУТАЦИЯ С ДЕМОНСТРАЦИЕЙ =================
def mutate_single(chrom: List[int], demo: bool = False) -> List[int]:
    """Единичная мутация"""
    idx = random.randint(0, K - 1)
    pool = [i for i in range(N) if i not in chrom]

    if demo:
        print("\n Single Mutation (единичная):")
        print_chromosome("До мутации", chrom)
        print(f"    Заменяем позицию {idx}: '{df.iloc[chrom[idx]]['name']}'")

    if pool:
        old_val = chrom[idx]
        chrom[idx] = random.choice(pool)
        if demo:
            print(f"    На: '{df.iloc[chrom[idx]]['name']}'")
            print_chromosome("После мутации", chrom)

    return chrom


def mutate_double(chrom: List[int], demo: bool = False) -> List[int]:
    """Двойная мутация"""
    idx1, idx2 = random.sample(range(K), 2)
    pool = [i for i in range(N) if i not in chrom]

    if demo:
        print("\n Double Mutation (двойная):")
        print_chromosome("До мутации", chrom)
        print(f"    Заменяем позицию {idx1}: '{df.iloc[chrom[idx1]]['name']}'")
        print(f"    Заменяем позицию {idx2}: '{df.iloc[chrom[idx2]]['name']}'")

    if len(pool) >= 2:
        new_genes = random.sample(pool, 2)
        chrom[idx1], chrom[idx2] = new_genes
        if demo:
            print(f"    На: '{df.iloc[chrom[idx1]]['name']}' и '{df.iloc[chrom[idx2]]['name']}'")
            print_chromosome("После мутации", chrom)
    elif pool:
        chrom[idx1] = random.choice(pool)
        if demo:
            print_chromosome("После мутации", chrom)

    return chrom


def mutate_probabilistic(chrom: List[int], prob: float = 0.3, demo: bool = False) -> List[int]:
    """Вероятностная мутация"""
    pool = [i for i in range(N) if i not in chrom]
    if not pool:
        return chrom

    to_mutate = [i for i in range(K) if random.random() < prob]

    if demo:
        print(f"\n Probabilistic Mutation (вероятность {prob * 100}%):")
        print_chromosome("До мутации", chrom)
        print(f"    Случайно выбраны позиции для мутации: {to_mutate}")

    if to_mutate:
        replacements = random.sample(pool, min(len(to_mutate), len(pool)))
        for i, idx in enumerate(to_mutate):
            old_name = df.iloc[chrom[idx]]['name']
            chrom[idx] = replacements[i]
            new_name = df.iloc[chrom[idx]]['name']
            if demo:
                print(f"    [{idx}] '{old_name}' → '{new_name}'")
        if demo:
            print_chromosome("После мутации", chrom)

    return chrom


mutation_methods = {
    "Single": mutate_single,
    "Double": mutate_double,
    "Probabilistic": mutate_probabilistic
}


# ================= 7. ГА =================
def run_ga(pop_size, generations, crossover_func, mutation_func,
           elite_ratio=0.1, tourn_size=3, demo=False):
    population = [repair_chromosome(random.sample(range(N), K), K) for _ in range(pop_size)]
    best_history = []
    best_sol = None
    best_val = -np.inf
    elite_count = max(1, int(pop_size * elite_ratio))

    for gen in range(generations):
        fitness = [calc_fitness_fast(ch) for ch in population]
        best_idx = np.argmax(fitness)
        if fitness[best_idx] > best_val:
            best_val = fitness[best_idx]
            best_sol = population[best_idx].copy()
        best_history.append(best_val)

        sorted_idx = np.argsort(fitness)[::-1]
        new_pop = [population[i] for i in sorted_idx[:elite_count]]

        def tournament():
            return max(random.sample(population, tourn_size), key=calc_fitness_fast)

        # Демонстрация только в первом поколении
        show_demo = demo and (gen == 0)

        while len(new_pop) < pop_size:
            p1, p2 = tournament(), tournament()
            child = crossover_func(p1, p2, demo=show_demo and (len(new_pop) == 0))
            new_pop.append(mutation_func(child, demo=show_demo and (len(new_pop) == 0)))

        population = new_pop

    return best_history, best_sol


# ================= 8. ПОЛНЫЙ ПЕРЕБОР =================
def run_brute_force():
    print(f" Полный перебор: {math.comb(N, K):,} комбинаций...")
    best_fit, best_comb = -np.inf, None
    for count, comb in enumerate(itertools.combinations(range(N), K), 1):
        fit = calc_fitness_fast(list(comb))
        if fit > best_fit:
            best_fit, best_comb = fit, list(comb)
        if count % 500000 == 0:
            print(f"   Проверено: {count:,}...")
    return best_fit, best_comb


# ================= 9. ДЕМО ОПЕРАЦИЙ =================
def demo_genetic_operations():
    """Показать примеры всех операций"""
    print("\n" + "=" * 60)
    print("ДЕМОНСТРАЦИЯ ГЕНЕТИЧЕСКИХ ОПЕРАЦИЙ")
    print("=" * 60)

    # Создадим два примера родительских хромосом
    random.seed(42)
    parent1 = random.sample(range(N), K)
    parent2 = random.sample(range(N), K)

    print("\n ИСХОДНЫЕ РОДИТЕЛИ:")
    print_chromosome("Родитель 1", parent1)
    print_chromosome("Родитель 2", parent2)

    # Демонстрация скрещивания
    print("\n" + "=" * 60)
    print("СКРЕЩИВАНИЕ (CROSSOVER)")
    print("=" * 60)

    for name, func in crossover_methods.items():
        child = func(parent1.copy(), parent2.copy(), demo=True)

    # Демонстрация мутации
    print("\n" + "=" * 60)
    print("МУТАЦИЯ (MUTATION)")
    print("=" * 60)

    for name, func in mutation_methods.items():
        test_chrom = parent1.copy()
        mutated = func(test_chrom, demo=True)


# ================= 10. MAIN =================
def main():
    start = time.time()

    # Сначала демонстрация операций
    demo_genetic_operations()

    print("\n" + "=" * 60)
    print("ГЕНЕТИЧЕСКИЙ АЛГОРИТМ: ОПТИМИЗАЦИЯ РАЦИОНА")
    print("=" * 60)

    print("\n Полный перебор...")
    bf_fit, bf_sol = run_brute_force()
    bf_cost = -bf_fit if bf_sol else 0
    print(f"\n Оптимум: {bf_cost:,.2f} ₽")
    print(f"   Состав: {', '.join(get_product_names(bf_sol))}")

    pop_size, gen = 50, 100
    print(f"\n ГА: pop={pop_size}, gen={gen}")

    print("\n Эксп. 1: Кроссоверы")
    hist_c = {}
    for name, func in crossover_methods.items():
        t0 = time.time()
        h, _ = run_ga(pop_size, gen, func, mutate_single, demo=False)
        hist_c[name] = h
        cost = -h[-1] if h else 0
        print(f"   {name:12s}: {cost:7.2f} ₽ ({time.time() - t0:.2f}s)")

    print("\n Эксп. 2: Мутации")
    hist_m = {}
    for name, func in mutation_methods.items():
        t0 = time.time()
        h, _ = run_ga(pop_size, gen, crossover_uniform, func, demo=False)
        hist_m[name] = h
        cost = -h[-1] if h else 0
        print(f"   {name:12s}: {cost:7.2f} ₽ ({time.time() - t0:.2f}s)")

    # Графики
    plt.figure(figsize=(14, 6))
    for i, (title, data) in enumerate([("Скрещивание", hist_c), ("Мутация", hist_m)], 1):
        plt.subplot(1, 2, i)
        for name, h in data.items():
            plt.plot(h, label=name, lw=2)
        plt.axhline(bf_fit, color='k', ls='--', label='Оптимум')
        plt.title(title, fontweight='bold')
        plt.xlabel('Поколение')
        plt.ylabel('Фитнес')
        plt.legend()
        plt.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig("ga_diet_results.png", dpi=300, bbox_inches='tight')

    total_time = time.time() - start
    print(f"\n Итого: {total_time:.1f}с | Графики: ga_diet_results.png")
    print("=" * 60)
    plt.show()


if __name__ == "__main__":
    main()