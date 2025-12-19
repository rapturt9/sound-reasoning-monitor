#!/usr/bin/env python3
"""
Extract detailed examples of top LLM advantage markets for testing.
Groups markets by category and provides representative examples.
"""

import json
from collections import defaultdict

def load_and_analyze():
    # Load the dataset
    with open('/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/kalshi_comprehensive_10k.json', 'r') as f:
        data = json.load(f)

    markets = sorted(data['markets'], key=lambda m: m.get('volume', 0), reverse=True)
    top_200 = markets[:200]

    # Categories of interest
    categories = {
        'earnings_calls': [],
        'political_speeches': [],
        'elections': [],
        'awards': [],
        'celebrity_statements': []
    }

    for market in top_200:
        title = market.get('title', '').lower()

        if 'earnings call' in title:
            categories['earnings_calls'].append(market)
        elif 'trump' in title and ('say' in title or 'mention' in title):
            categories['political_speeches'].append(market)
        elif 'election' in title and 'margin' in title:
            categories['elections'].append(market)
        elif 'best' in title and ('game' in title or 'award' in title):
            categories['awards'].append(market)
        elif ('cohen' in title or 'greenfield' in title) and 'say' in title:
            categories['celebrity_statements'].append(market)

    # Print summary
    print("="*80)
    print("TOP LLM ADVANTAGE MARKET EXAMPLES BY CATEGORY")
    print("="*80)

    for category, markets_list in categories.items():
        if not markets_list:
            continue

        print(f"\n{'='*80}")
        print(f"CATEGORY: {category.upper().replace('_', ' ')}")
        print(f"{'='*80}")
        print(f"Total markets found: {len(markets_list)}")
        print(f"Total volume: ${sum(m.get('volume', 0) for m in markets_list):,}")
        print(f"\nTop 3 by volume:")

        for i, market in enumerate(sorted(markets_list, key=lambda m: m.get('volume', 0), reverse=True)[:3], 1):
            print(f"\n{i}. {market.get('title', '')}")
            print(f"   Ticker: {market.get('ticker', '')}")
            print(f"   Volume: ${market.get('volume', 0):,}")
            print(f"   URL: {market.get('url', '')}")
            print(f"   Close: {market.get('close_time', '')}")

    # Save detailed JSON for each category
    output = {
        'metadata': {
            'created': data['metadata']['created'],
            'description': 'Top LLM advantage markets by category from top 200 volume markets'
        },
        'categories': {}
    }

    for category, markets_list in categories.items():
        if markets_list:
            # Sort by volume and take top 5
            top_5 = sorted(markets_list, key=lambda m: m.get('volume', 0), reverse=True)[:5]
            output['categories'][category] = {
                'count': len(markets_list),
                'total_volume': sum(m.get('volume', 0) for m in markets_list),
                'top_markets': top_5
            }

    with open('/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/llm_advantage_examples.json', 'w') as f:
        json.dump(output, f, indent=2)

    print("\n" + "="*80)
    print("Detailed examples saved to: llm_advantage_examples.json")
    print("="*80)

if __name__ == "__main__":
    load_and_analyze()
