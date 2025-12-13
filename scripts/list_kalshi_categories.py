#!/usr/bin/env python3
"""List all unique categories in Kalshi settled markets to see what's available"""

import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import get_markets

def list_categories():
    print("Fetching settled markets to find categories...")

    categories = Counter()
    cursor = None
    total = 0

    for _ in range(100):  # Check 10,000 markets
        response = get_markets(status="settled", limit=100, cursor=cursor)
        markets = response.get("markets", [])

        if not markets:
            break

        for m in markets:
            cat = m.get("category", "")
            if cat:
                categories[cat] += 1
            total += 1

        cursor = response.get("cursor")
        if not cursor:
            break

    print(f"\nScanned {total} markets")
    print(f"\nFound {len(categories)} unique categories:\n")

    for cat, count in categories.most_common():
        print(f"  {cat}: {count} markets")

if __name__ == "__main__":
    list_categories()
