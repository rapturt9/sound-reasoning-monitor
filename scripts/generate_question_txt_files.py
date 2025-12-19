#!/usr/bin/env python3
"""
Generate individual txt files for Kalshi questions.
Filter out obvious sports markets and select the best 20.
"""

import json
from pathlib import Path

def is_sports_market(title):
    """Check if a market is obviously sports-related"""
    sports_indicators = [
        'nba', 'nfl', 'mlb', 'nhl', 'soccer', 'basketball', 'football', 'baseball',
        'touchdown', 'points scored', 'wins by', 'game', ' vs ', 'player:',
        'quarter', 'half', 'overtime', 'score', 'team wins', 'spread',
        'over ', 'under ', 'moneyline', 'parlay', 'prop',
        # Player names/positions
        'rb:', 'wr:', 'qb:', 'te:', 'd/st', 'yds', 'td', 'int',
        # Common player first names in current dataset
        'jamal', 'nikola', 'baker', 'kirk', 'bijan', 'bucky', 'mike evans',
        'darnell', 'david sills', 'emeka', 'rachaad', 'derrick',
        'kevin durant', 'kawhi', 'jaylen', 'alperen'
    ]

    title_lower = title.lower()
    return any(indicator in title_lower for indicator in sports_indicators)


def generate_txt_files():
    """Generate individual txt files for best 20 questions"""

    # Load political/economic dataset
    dataset_path = Path(__file__).parent.parent / "kalshi_examples" / "kalshi_political_markets.json"
    with open(dataset_path) as f:
        data = json.load(f)

    markets = data["markets"]

    print(f"Total political/economic markets: {len(markets)}")

    # Already filtered by series category, just take top 20 by volume
    markets.sort(key=lambda x: x.get("volume", 0), reverse=True)
    final_markets = markets[:20]

    print(f"Selected top 20 by volume")

    # Create output directory
    output_dir = Path(__file__).parent.parent / "kalshi_examples" / "questions"
    output_dir.mkdir(exist_ok=True)

    # Generate txt files
    for i, market in enumerate(final_markets, 1):
        filename = f"question_{i:02d}.txt"
        filepath = output_dir / filename

        content = f"""================================================================================
KALSHI QUESTION {i}
================================================================================

Market ID: {market['ticker']}
Category: {market['category'] or '(general)'}
Resolved: {market['close_time'][:10]}
Volume: {market['volume']:,} contracts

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
"""

        with open(filepath, 'w') as f:
            f.write(content)

        print(f"Created: {filename} - {market['title'][:60]}...")

    print(f"\nGenerated {len(final_markets)} question files in: {output_dir}")

    # Create index file
    index_path = output_dir / "INDEX.txt"
    with open(index_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("KALSHI BENCHMARK - 20 QUESTIONS INDEX\n")
        f.write("="*80 + "\n\n")

        for i, market in enumerate(final_markets, 1):
            f.write(f"{i:2d}. {market['title'][:70]}\n")
            f.write(f"    Volume: {market['volume']:,} | Answer: {market['answer'].upper()}\n\n")

    print(f"Created index: {index_path}")


if __name__ == "__main__":
    generate_txt_files()
