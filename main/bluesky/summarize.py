import json
import os
from collections import Counter

# --- CONFIGURATION ---
INPUT_FILE = 'data/bluesky/brahmin-10-2025.json'

def main():
    print(f"--- Loading Bluesky Analysis from {INPUT_FILE} ---")
    
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found. Run get_posts.py first.")
        return

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if not data:
        print("No records found in the file.")
        return

    # Extract info
    search_query = data[0].get('matched_keywords', ['unknown'])[0]
    countries = [r.get('inferred_country', 'XX') for r in data]
    country_counts = Counter(countries)
    total = len(countries)

    print(f"Summary for Query: '{search_query}'")
    print(f"Total Unique Authors analyzed: {total}")

    # --- Print Table ---
    print("\n" + "-"*35)
    print(f"{'Country':<15} | {'Count':<6} | {'Percentage'}")
    print("-" * 35)

    for country, count in country_counts.most_common():
        # Only show countries with more than 1 appearance to reduce noise
        if count >= 1:
            percentage = (count / total) * 100
            display_name = country if country != "XX" else "Unknown/Unclear"
            print(f"{display_name:<15} | {count:<6} | {percentage:>5.1f}%")

    print("-" * 35)


if __name__ == "__main__":
    main()