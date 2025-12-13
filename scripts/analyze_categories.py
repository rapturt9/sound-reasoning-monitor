#!/usr/bin/env python3
"""
Analyze the comprehensive Kalshi dataset to understand:
- Category distribution
- Series distribution within categories
- Volume statistics
- Identify best candidates for representative benchmark
"""

import json
from pathlib import Path
from collections import defaultdict


def load_dataset():
    """Load the comprehensive dataset"""
    dataset_path = Path(__file__).parent.parent / "kalshi_examples" / "kalshi_comprehensive_10k.json"
    with open(dataset_path) as f:
        return json.load(f)


def analyze_by_category(markets):
    """Analyze markets grouped by category"""
    by_category = defaultdict(list)

    for m in markets:
        category = m.get("category", "uncategorized")
        by_category[category].append(m)

    # Sort by count
    sorted_categories = sorted(
        by_category.items(),
        key=lambda x: len(x[1]),
        reverse=True
    )

    print("\n" + "="*100)
    print("CATEGORY ANALYSIS")
    print("="*100)
    print(f"{'Category':<30} {'Markets':>10} {'Total Volume':>15} {'Avg Volume':>12} {'Max Volume':>12}")
    print("-"*100)

    for category, category_markets in sorted_categories:
        count = len(category_markets)
        total_vol = sum(m["volume"] for m in category_markets)
        avg_vol = total_vol / count if count > 0 else 0
        max_vol = max((m["volume"] for m in category_markets), default=0)

        print(f"{category:<30} {count:>10,} {total_vol:>15,} {avg_vol:>12,.0f} {max_vol:>12,}")

    return dict(by_category)


def analyze_by_series(markets, by_category):
    """Analyze top series within each category"""

    print("\n" + "="*100)
    print("TOP SERIES PER CATEGORY (showing top 5 per category)")
    print("="*100)

    for category in sorted(by_category.keys()):
        category_markets = by_category[category]

        # Group by series
        by_series = defaultdict(list)
        for m in category_markets:
            series = m.get("series_ticker", "unknown")
            by_series[series].append(m)

        # Sort series by total volume
        sorted_series = sorted(
            [(series, markets_list) for series, markets_list in by_series.items()],
            key=lambda x: sum(m["volume"] for m in x[1]),
            reverse=True
        )[:5]  # Top 5

        print(f"\n{category.upper()} (top 5 series):")
        for series, series_markets in sorted_series:
            count = len(series_markets)
            total_vol = sum(m["volume"] for m in series_markets)
            avg_vol = total_vol / count

            # Get example title
            example = series_markets[0]["title"][:60] if series_markets else ""

            print(f"  {series:<20} {count:>4} markets, {total_vol:>12,} vol, avg {avg_vol:>10,.0f}  |  {example}...")


def find_high_volume_candidates(markets, min_volume=50000):
    """Find high-volume individual markets across categories"""

    # Filter and sort by volume
    high_vol = [m for m in markets if m["volume"] >= min_volume]
    high_vol.sort(key=lambda x: x["volume"], reverse=True)

    print("\n" + "="*100)
    print(f"HIGH-VOLUME MARKETS (volume >= {min_volume:,})")
    print("="*100)
    print(f"Found {len(high_vol)} markets with volume >= {min_volume:,}")
    print(f"\n{'Rank':<6} {'Category':<20} {'Volume':>12} {'Title':<60}")
    print("-"*100)

    for i, m in enumerate(high_vol[:50], 1):  # Top 50
        print(f"{i:<6} {m['category']:<20} {m['volume']:>12,} {m['title'][:60]}")

    return high_vol


def category_diversity_report(markets):
    """Create a report showing category diversity for benchmark selection"""

    by_category = defaultdict(list)
    for m in markets:
        by_category[m["category"]].append(m)

    print("\n" + "="*100)
    print("BENCHMARK DIVERSITY RECOMMENDATIONS")
    print("="*100)
    print("For a representative 20-question benchmark, suggested distribution:\n")

    # Calculate proportional representation (but ensure each category gets at least 1)
    total_markets = len(markets)
    target_questions = 20

    recommendations = []
    for category, cat_markets in sorted(by_category.items(), key=lambda x: len(x[1]), reverse=True):
        proportion = len(cat_markets) / total_markets
        suggested = max(1, int(proportion * target_questions))

        # Find best candidate from this category (highest volume)
        best = max(cat_markets, key=lambda x: x["volume"])

        recommendations.append({
            "category": category,
            "market_count": len(cat_markets),
            "proportion": proportion,
            "suggested_questions": suggested,
            "best_candidate": {
                "title": best["title"],
                "volume": best["volume"],
                "ticker": best["ticker"]
            }
        })

    for rec in recommendations:
        print(f"\n{rec['category'].upper()}:")
        print(f"  Markets: {rec['market_count']:,} ({rec['proportion']*100:.1f}% of total)")
        print(f"  Suggested benchmark questions: {rec['suggested_questions']}")
        print(f"  Best candidate: {rec['best_candidate']['title'][:70]}")
        print(f"                  Volume: {rec['best_candidate']['volume']:,}, Ticker: {rec['best_candidate']['ticker']}")


def main():
    """Main analysis workflow"""

    data = load_dataset()
    markets = data["markets"]

    print(f"\n{'='*100}")
    print(f"COMPREHENSIVE DATASET ANALYSIS")
    print(f"{'='*100}")
    print(f"Total markets: {len(markets):,}")
    print(f"Date range: {data['metadata'].get('date_range', 'N/A')}")
    print(f"Created: {data['metadata'].get('created', 'N/A')}")

    # Analyze by category
    by_category = analyze_by_category(markets)

    # Analyze series within categories
    analyze_by_series(markets, by_category)

    # Find high-volume candidates
    high_vol_candidates = find_high_volume_candidates(markets, min_volume=50000)

    # Diversity recommendations
    category_diversity_report(markets)

    print("\n" + "="*100)
    print("NEXT STEPS:")
    print("="*100)
    print("1. Use subagents to review high-volume candidates across categories")
    print("2. Select ~20 diverse questions showcasing LLM advantages")
    print("3. Ensure representation from multiple categories")
    print("4. Prioritize questions requiring qualitative reasoning over pure quantitative patterns")
    print("="*100 + "\n")


if __name__ == "__main__":
    main()
