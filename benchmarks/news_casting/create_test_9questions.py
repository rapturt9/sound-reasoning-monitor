#!/usr/bin/env python3
"""
Create 9-question test subset from Alpaca data.

Selects 3 stocks from different sectors for testing:
- 3 stocks × 3 questions each = 9 total questions
"""

import json
import random
from pathlib import Path

# Define sectors with their tickers
SECTORS = {
    'Healthcare': ['ABT', 'BMY', 'SYK', 'LLY', 'VRTX', 'REGN', 'ISRG'],
    'Industrials': ['CAT', 'HON', 'BA', 'UNP', 'GE', 'LMT', 'DE'],
    'Financial': ['C', 'USB', 'PGR', 'CB', 'CME', 'ICE', 'BLK'],
    'Technology': ['NVDA', 'AAPL', 'MSFT', 'GOOGL', 'META', 'INTC', 'AMD'],
    'Consumer': ['WMT', 'COST', 'MCD', 'SBUX', 'NKE', 'TJX'],
}


def main():
    print("=" * 70)
    print("CREATING 9-QUESTION TEST SUBSET")
    print("=" * 70)

    # Load full dataset
    input_file = Path(__file__).parent / 'resolved_v3_alpaca.jsonl'
    print(f"\n1. Loading questions from: {input_file}")

    questions = []
    with open(input_file) as f:
        for line in f:
            questions.append(json.loads(line))

    print(f"   Loaded {len(questions)} questions")

    # Group by ticker
    by_ticker = {}
    for q in questions:
        ticker = q['metadata']['ticker']
        if ticker not in by_ticker:
            by_ticker[ticker] = []
        by_ticker[ticker].append(q)

    print(f"   Found {len(by_ticker)} unique stocks")

    # Select 3 stocks from different sectors
    print(f"\n2. Selecting 3 representative stocks from different sectors...")

    random.seed(42)  # For reproducibility
    selected_stocks = []
    selected_sectors = []

    for sector, tickers in list(SECTORS.items())[:3]:
        # Find available tickers from this sector
        available = [t for t in tickers if t in by_ticker]

        if available:
            # Randomly select one
            chosen = random.choice(available)
            selected_stocks.append(chosen)
            selected_sectors.append(sector)
            print(f"   - {sector:15s}: {chosen}")
        else:
            print(f"   - {sector:15s}: No stocks available")

    if len(selected_stocks) < 3:
        print(f"\n⚠ WARNING: Only found {len(selected_stocks)} stocks")
        # Fill with any available stocks
        remaining = [t for t in by_ticker.keys() if t not in selected_stocks]
        random.shuffle(remaining)
        while len(selected_stocks) < 3 and remaining:
            selected_stocks.append(remaining.pop())

    # Extract questions for selected stocks
    print(f"\n3. Extracting questions for selected stocks...")
    test_questions = []

    for ticker in selected_stocks:
        ticker_qs = by_ticker[ticker]
        test_questions.extend(ticker_qs)
        print(f"   - {ticker}: {len(ticker_qs)} questions")

    print(f"\n   Total: {len(test_questions)} questions")

    # Save test subset
    output_file = Path(__file__).parent / 'test_9questions_alpaca.jsonl'
    print(f"\n4. Saving to: {output_file}")

    with open(output_file, 'w') as f:
        for q in test_questions:
            f.write(json.dumps(q) + '\n')

    print(f"\n✓ Created test subset with {len(test_questions)} questions")
    print(f"\nBreakdown:")
    print(f"  - Binary questions: {sum(1 for q in test_questions if q['question_type'] == 'binary')}")
    print(f"  - Numeric questions: {sum(1 for q in test_questions if q['question_type'] == 'numeric')}")

    print(f"\nSelected stocks:")
    for i, ticker in enumerate(selected_stocks, 1):
        sector = selected_sectors[i-1] if i-1 < len(selected_sectors) else "Other"
        print(f"  {i}. {ticker} ({sector})")


if __name__ == '__main__':
    main()
