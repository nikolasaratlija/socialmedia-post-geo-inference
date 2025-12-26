import json
import os
from collections import Counter, defaultdict

# --- CONFIGURATION ---
INPUT_FILE = 'data/arcticshift/posts.json'

def main():
    print(f"--- Loading Reddit Analysis from {INPUT_FILE} ---")
    
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found. Run get_posts.py first.")
        return

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Loaded {len(data)} enriched author records.")

    # Grouping logic: seed_region -> inferred_country -> count
    stats = defaultdict(Counter)
    global_counts = Counter()

    for record in data:
        seed = record.get('seed_region', 'unknown')
        inferred = record.get('inferred_country', 'XX')
        
        stats[seed][inferred] += 1
        global_counts[inferred] += 1

    # --- 1. Global Overview ---
    print("\n" + "="*40)
    print("GLOBAL INFERRED COUNTRY COUNTS")
    print("="*40)
    for country, count in global_counts.most_common():
        print(f"{country:<5} | {count} users")

    # --- 2. Category Breakdown ---
    print("\n" + "="*40)
    print("BREAKDOWN BY SEED REGION")
    print("="*40)

    for seed_region, counts in stats.items():
        total = sum(counts.values())
        print(f"\nTarget Region: {seed_region.upper()} (Total: {total})")
        print("-" * 30)
        
        for country, count in counts.most_common():
            percentage = (count / total) * 100
            # Highlight matching codes (e.g., India seed vs IN inferred)
            match_marker = "[MATCH]" if (seed_region == 'india' and country == 'IN') or \
                                       (seed_region == 'us' and country == 'US') or \
                                       (seed_region == 'uk' and country == 'GB') else ""
            
            print(f"{country:<5} | {count:<4} ({percentage:>5.1f}%) {match_marker}")

if __name__ == "__main__":
    main()