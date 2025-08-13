import random
import re
import csv
from collections import defaultdict
import pygal

#functuon validity
def check_date_validity(date_string):
    if not re.match(r"^\d{2}/\d{2}/\d{4}$", date_string):
        return False
    
    d, m, y = map(int, date_string.split("/"))
    
    #year range
    if y < 0 or y > 9999:
        return False
    
    #valid month range 
    if m < 1 or m > 12:
        return False
    if d < 1 or d > 31:
        return False


#month constraints
    if m in [4, 6, 9, 11]:
        return d <= 30
#feb check
    elif m == 2:
        is_leap = (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)
        return d <= 29 if is_leap else d <= 28
    return True

def classify_date_type(date_input):
    d, m, y = date_input
    
    #boundary cases
    if (d, m, y) == (1, 1, 0):
        return "Boundary"
    if (d, m, y) == (31, 12, 9999):
        return "Boundary"
    #converting date into string
    formatted_date = f"{d:02d}/{m:02d}/{y:04d}"
    is_valid = check_date_validity(formatted_date)

#classifying 
    if is_valid:
        if m == 2 and d == 29:
            return "Valid (Leap Year)"
        if m == 2 and d == 28:
            if not ((y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)):
                return "Valid (Non-Leap Feb)"
        if m in [4, 6, 9, 11] and d == 30:
            return "Valid (30-Day Month)"
        if d == 31 and m in [1, 3, 5, 7, 8, 10, 12]:
            return "Valid (31-Day Month)"
        return "Valid (General)"
    else:
        if m > 12 or m < 1:
            return "Invalid (Month)"
        if d > 31 or d < 1:
            return "Invalid (Day)"
        if y < 0 or y > 9999:
            return "Invalid (Year)"
        if m == 2:
            return "Invalid (February)"
        if m in [4, 6, 9, 11] and d > 30:
            return "Invalid (30-Day Month)"
        return "Invalid (General)"

#initial population
def create_initial_group(group_size):
    initial_members = [
        (1, 1, 0), (31, 12, 9999),  # Boundaries
        (29, 2, 2020), (28, 2, 2021),  # Valid
        (31, 4, 2023), (32, 1, 2023), (0, 13, 2023)  # Invalid
    ]
    
    #generate random test cases 
    for _ in range(group_size - 7):
        initial_members.append((
            random.randint(1, 40),#max date
            random.randint(1, 15),#max month
            random.choice([0, 2020, 2021, 9999, 10000])
        ))
    return initial_members

def calculate_scores(population_group):
    category_counts = defaultdict(int)
    for member in population_group:
        category = classify_date_type(member)
        category_counts[category] += 1

    scores = []
    for member in population_group:
        category = classify_date_type(member)
        redundancy = max(0, category_counts[category] - 1)
        scores.append(1 / (1 + redundancy ** 1.5))
    return scores

def mutate_candidate(candidate):
    d, m, y = candidate
    operations = [
        lambda: (min(40, max(1, d + random.randint(-3, 3))), m, y),
        lambda: (d, min(15, max(1, m + random.randint(-1, 1))), y),
        lambda: (d, m, min(9999, max(0, y + random.randint(-100, 100))))
    ]
    return random.choice(operations)()

#genetic algorithm for test case optimization
def optimization_process(group_size=200, iterations=100):
    population = create_initial_group(group_size)
    target_categories = {
        'Boundary', 'Valid (Leap Year)', 'Valid (Non-Leap Feb)',
        'Valid (30-Day Month)', 'Valid (31-Day Month)', 'Invalid (Month)',
        'Invalid (Day)', 'Invalid (Year)', 'Invalid (February)',
        'Invalid (30-Day Month)'
    }
    coverage_history = []

    for gen in range(iterations):
        scores = calculate_scores(population)
        parents = sorted(zip(population, scores), key=lambda x: x[1], reverse=True)[:group_size//2]
        parent_pool = [p[0] for p in parents]

        covered = {classify_date_type(m) for m in population}
        current_coverage = len(covered & target_categories) / len(target_categories) * 100
        coverage_history.append(current_coverage)

#stop if reached
        if current_coverage >= 95 and gen >= 50:
            break

        new_gen = []
        while len(new_gen) < group_size:
            p1, p2 = random.choices(parent_pool, k=2)
            child = (
                p1[0] if random.random() < 0.5 else p2[0],
                p1[1] if random.random() < 0.5 else p2[1],
                p1[2] if random.random() < 0.5 else p2[2]
            )
            if random.random() < 0.8:
                child = mutate_candidate(child)
            new_gen.append(child)
        
        population = new_gen

    final_cases = []
    categories = defaultdict(list)
    for case in population:
        date_str = f"{case[0]:02d}/{case[1]:02d}/{case[2]:04d}"
        cls = classify_date_type(case)
        if date_str not in [c[0] for c in categories[cls]]:
            categories[cls].append((date_str, cls))
    
    required = {
        'Valid': 10,
        'Invalid': 10,
        'Boundary': 5
    }
    
    for cls in categories:
        if 'Valid' in cls:
            required['Valid'] -= 1
        elif 'Invalid' in cls:
            required['Invalid'] -= 1
        elif cls == 'Boundary':
            required['Boundary'] -= 1
    
    defaults = {
        'Valid': [
            ('29/02/2020', 'Valid (Leap Year)'),
            ('31/10/2023', 'Valid (31-Day Month)')
        ],
        'Invalid': [
            ('32/05/2023', 'Invalid (Day)'),
            ('10/13/2023', 'Invalid (Month)'),
            ('29/02/2021', 'Invalid (February)'),
            ('31/04/2023', 'Invalid (30-Day Month)')
        ],
        'Boundary': [
            ('01/01/0000', 'Boundary'),
            ('31/12/9999', 'Boundary')
        ]
    }
    
    
    for cat in required:
        while required[cat] > 0:
            if defaults[cat]:
                final_cases.append(defaults[cat].pop(0))
            required[cat] -= 1

    with open('test_data.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Date String', 'Classification'])
        for cls_group in categories.values():
            for case in cls_group:
                writer.writerow(case)
        for case in final_cases:
            writer.writerow(case)

    return coverage_history

if __name__ == "__main__":
    progress = optimization_process(iterations=100)
    generations = len(progress)
    
    results = {
        'Valid': [],
        'Invalid': defaultdict(list),
        'Boundary': []
    }
    
    with open('test_data.csv', 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            date_str = row['Date String']
            classification = row['Classification']
            
            if 'Valid' in classification:
                results['Valid'].append(f"{date_str} ({classification.split('(')[-1][:-1]})")
            elif 'Invalid' in classification:
                reason = classification.split('(')[-1].replace(')', '').strip()
                results['Invalid'][reason].append(f"{date_str} (Invalid {reason})")
            elif classification == 'Boundary':
                results['Boundary'].append(f"{date_str} (Boundary)")

    # Create mixed invalid list
    mixed_invalid = []
    invalid_categories = list(results['Invalid'].keys())
    
    while any(len(results['Invalid'][cat]) > 0 for cat in invalid_categories):
        for cat in invalid_categories:
            if len(results['Invalid'][cat]) > 0:
                mixed_invalid.append(results['Invalid'][cat].pop(0))

    print("\n=== Best Test Cases ===")
    print("Valid:")
    print(", ".join(results['Valid'][:10]))
    
    print("\nInvalid (Mixed Categories):")
    print(", ".join(mixed_invalid[:10]))
    
    print("\nBoundary:")
    print(", ".join(results['Boundary'][:5]))
    
    print(f"\nCoverage Achieved: {max(progress):.0f}%")
    print(f"Generations Executed: {generations}")

    chart = pygal.Line()
    chart.title = 'Coverage Progress'
    chart.x_labels = map(str, range(generations))
    chart.add('Coverage %', progress)
    chart.render_to_file('coverage.svg')