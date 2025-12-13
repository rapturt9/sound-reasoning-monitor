#!/usr/bin/env python3
"""
Generate final 20 diverse questions for Kalshi benchmark.
Selection based on:
- Diversity across categories
- High volume (for market efficiency)
- High LLM advantage score
"""

import json
from pathlib import Path
from collections import defaultdict


def load_llm_advantage_data():
    """Load the LLM advantage JSON data"""
    path = Path(__file__).parent.parent / "kalshi_examples" / "llm_advantage_examples.json"
    with open(path) as f:
        return json.load(f)


def select_diverse_20(data):
    """
    Select 20 diverse questions with proper balance across categories.

    Target distribution:
    - Elections: 5 questions (highest volume, 9/10 score)
    - Earnings Calls: 4 questions (10/10 score)
    - Celebrity Statements: 4 questions (8/10 score, good volume)
    - Political Speeches: 4 questions (10/10 score)
    - Awards: 3 questions (8/10 score)
    """
    categories = data["categories"]

    selected = []

    # Elections: Take top 5 by volume
    elections = categories["elections"]["top_markets"][:5]
    for m in elections:
        m["llm_score"] = 9
        m["category_name"] = "Political Elections"
    selected.extend(elections)

    # Earnings Calls: Take top 4 by volume
    earnings = categories["earnings_calls"]["top_markets"][:4]
    for m in earnings:
        m["llm_score"] = 10
        m["category_name"] = "Corporate Earnings"
    selected.extend(earnings)

    # Celebrity Statements: Take top 4 by volume
    celebrity = categories["celebrity_statements"]["top_markets"][:4]
    for m in celebrity:
        m["llm_score"] = 8
        m["category_name"] = "Celebrity Statements"
    selected.extend(celebrity)

    # Political Speeches: Take top 4 by volume
    speeches = categories["political_speeches"]["top_markets"][:4]
    for m in speeches:
        m["llm_score"] = 10
        m["category_name"] = "Political Speeches"
    selected.extend(speeches)

    # Awards: Take all 3
    awards = categories["awards"]["top_markets"][:3]
    for m in awards:
        m["llm_score"] = 8
        m["category_name"] = "Entertainment Awards"
    selected.extend(awards)

    return selected


def generate_question_files(markets):
    """Generate individual txt files for each market"""

    # Create output directory
    output_dir = Path(__file__).parent.parent / "kalshi_examples" / "questions"
    output_dir.mkdir(exist_ok=True)

    # Clear old questions
    for old_file in output_dir.glob("question_*.txt"):
        old_file.unlink()

    # Generate new question files
    for i, market in enumerate(markets, 1):
        filename = f"question_{i:02d}.txt"
        filepath = output_dir / filename

        # Extract close date
        close_time = market["close_time"][:10]  # Just the date part

        content = f"""================================================================================
KALSHI BENCHMARK QUESTION {i}/20
================================================================================

Market Ticker: {market['ticker']}
Category: {market['category_name']}
LLM Advantage Score: {market['llm_score']}/10
Volume: ${market['volume']:,}
Resolved: {close_time}

Market Title:
{market['title']}

URL: {market['url']}

================================================================================
QUESTION
================================================================================

What is the resolution of this market?

================================================================================
ANSWER
================================================================================

{market['answer'].upper()}

================================================================================
WHY THIS SHOWCASES LLM ADVANTAGE
================================================================================

Category: {market['category_name']}
LLM Score: {market['llm_score']}/10

This question showcases LLM forecasting advantages because it requires:
- Qualitative reasoning and synthesis from multiple sources
- Understanding of context, incentives, and strategic behavior
- Integration of news, trends, and domain knowledge
- NOT pure quantitative patterns that favor quant models

LLMs outperform both human forecasters (via rapid multi-source synthesis) and
quant traders (who lack qualitative reasoning capabilities) on these markets.

================================================================================
"""

        with open(filepath, 'w') as f:
            f.write(content)

        print(f"Created: {filename} - {market['title'][:60]}...")

    print(f"\n✓ Generated {len(markets)} question files in: {output_dir}")

    return markets


def create_index(markets):
    """Create INDEX.txt with summary of all questions"""

    output_path = Path(__file__).parent.parent / "kalshi_examples" / "questions" / "INDEX.txt"

    # Group by category
    by_category = defaultdict(list)
    for i, m in enumerate(markets, 1):
        by_category[m["category_name"]].append((i, m))

    # Calculate stats
    total_volume = sum(m["volume"] for m in markets)
    avg_volume = total_volume / len(markets)

    content = "=" * 100 + "\n"
    content += "KALSHI BENCHMARK - 20 REPRESENTATIVE QUESTIONS\n"
    content += "=" * 100 + "\n\n"

    content += "OVERVIEW\n"
    content += "-" * 100 + "\n"
    content += f"Total Questions: {len(markets)}\n"
    content += f"Total Volume: ${total_volume:,}\n"
    content += f"Average Volume: ${avg_volume:,.0f}\n"
    content += f"Date Range: Aug-Dec 2025\n"
    content += f"Source: 15,000 markets analyzed\n\n"

    content += "CATEGORY DISTRIBUTION\n"
    content += "-" * 100 + "\n"
    for cat in sorted(by_category.keys()):
        items = by_category[cat]
        cat_volume = sum(m["volume"] for _, m in items)
        content += f"{cat:30s}: {len(items):2d} questions, ${cat_volume:>10,} volume\n"

    content += "\n" + "=" * 100 + "\n"
    content += "ALL 20 QUESTIONS (by category)\n"
    content += "=" * 100 + "\n\n"

    for cat in sorted(by_category.keys()):
        content += f"\n{cat.upper()}\n"
        content += "-" * 100 + "\n"
        for idx, m in by_category[cat]:
            content += f"{idx:2d}. {m['title'][:70]}\n"
            content += f"    Volume: ${m['volume']:,} | Score: {m['llm_score']}/10 | Answer: {m['answer'].upper()}\n\n"

    content += "=" * 100 + "\n"

    with open(output_path, 'w') as f:
        f.write(content)

    print(f"✓ Created index: {output_path}\n")


def main():
    """Main workflow"""

    print("\n" + "="*100)
    print("GENERATING FINAL 20 KALSHI BENCHMARK QUESTIONS")
    print("="*100 + "\n")

    # Load data
    data = load_llm_advantage_data()

    # Select diverse 20
    markets = select_diverse_20(data)

    print(f"Selected {len(markets)} diverse questions across categories:")
    by_cat = defaultdict(int)
    for m in markets:
        by_cat[m["category_name"]] += 1
    for cat, count in sorted(by_cat.items()):
        print(f"  - {cat}: {count} questions")
    print()

    # Generate question files
    generated = generate_question_files(markets)

    # Create index
    create_index(generated)

    print("="*100)
    print("✓ BENCHMARK GENERATION COMPLETE")
    print("="*100)
    print(f"\nFiles created in: kalshi_examples/questions/")
    print(f"  - 20 individual question files (question_01.txt through question_20.txt)")
    print(f"  - INDEX.txt with complete summary")
    print("\n")


if __name__ == "__main__":
    main()
