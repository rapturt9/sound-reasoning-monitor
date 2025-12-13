#!/usr/bin/env python3
"""Debug script to inspect actual Kalshi market data"""

import sys
import os
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from collect_kalshi_dataset import get_markets

def inspect_markets():
    """Fetch and inspect first 100 settled markets to find high-value ones"""
    print("Fetching first 100 settled markets...")
    result = get_markets(status="settled", limit=100)

    markets = result.get("markets", [])
    print(f"\nFound {len(markets)} markets\n")

    # Find markets with high dollar values
    high_value_markets = []
    for m in markets:
        notional_value_dollars = float(m.get("notional_value_dollars", 0) or 0)
        volume_dollars = float(m.get("volume_dollars", 0) or 0)

        if notional_value_dollars > 1000 or volume_dollars > 1000:
            high_value_markets.append((m, notional_value_dollars, volume_dollars))

    print(f"Found {len(high_value_markets)} markets with value > $1,000\n")

    for m, notional_dollars, vol_dollars in high_value_markets[:10]:
        ticker = m.get("ticker", "")
        volume = m.get("volume", 0)
        notional_value = m.get("notional_value", 0)
        open_interest = m.get("open_interest", 0)
        result_val = m.get("result")
        close_time = m.get("close_time", "")
        category = m.get("category", "")
        title = m.get("title", "")[:60]

        print(f"\n{ticker}")
        print(f"   Title: {title}")
        print(f"   Volume: {volume:,} (${vol_dollars:,.2f})")
        print(f"   Notional value: {notional_value:,} (${notional_dollars:,.2f})")
        print(f"   Open interest: {open_interest:,}")
        print(f"   Result: {result_val}")
        print(f"   Close time: {close_time}")
        print(f"   Category: {category}")

if __name__ == "__main__":
    inspect_markets()
