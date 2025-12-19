#!/usr/bin/env python3
"""Quick smoke test for Alpaca earnings collector."""

import sys
sys.path.insert(0, '/Users/ram/Github/sound-reasoning-monitor/benchmarks/news_casting')

from collect_earnings_alpaca import collect_stock_data
import json

print("=" * 70)
print("SMOKE TEST: Alpaca Earnings Collector")
print("=" * 70)

# Test with NVDA (known to have recent earnings)
print("\nTesting with NVDA...")
data = collect_stock_data('NVDA')

if data:
    print("\n✓ Data collected successfully!")
    print(f"\nSummary:")
    print(f"  - Ticker: {data['ticker']}")
    print(f"  - Company: {data['company']}")
    print(f"  - Earnings date: {data['earnings_date']}")
    print(f"  - Question publish date: {data['question_publish_date']}")
    print(f"  - Current price: ${data['current_price']}")
    print(f"  - Actual EPS: ${data['actual_eps']}")
    print(f"  - Consensus EPS: ${data['consensus_eps']}")
    print(f"  - Beat/Miss: {data['beat_or_miss']}")

    print(f"\nData quality:")
    print(f"  - Recent prices: {len(data['recent_prices'])} days")
    print(f"  - Past earnings: {len(data['past_earnings'])} events")
    print(f"  - Prediction window: {len(data['prediction_window_candles'])} days")
    print(f"  - Hourly candles: {len(data['hourly_trading_candles'])} hours")

    # Check extended hours
    if data['hourly_trading_candles']:
        extended = sum(1 for c in data['hourly_trading_candles']
                      if int(c['datetime'].split('T')[1].split(':')[0]) >= 16)
        print(f"  - Extended hours candles: {extended} ({100*extended/len(data['hourly_trading_candles']):.1f}%)")

        print(f"\nSample hourly data (first 5):")
        for c in data['hourly_trading_candles'][:5]:
            hour = c['datetime'].split('T')[1][:5]
            print(f"    {c['datetime'][:10]} {hour}: ${c['close']:.2f}")

    print(f"\nResolutions:")
    print(f"  - Binary: {data['resolutions']['binary']}")
    print(f"  - High: ${data['resolutions']['high']:.2f}")
    print(f"  - Low: ${data['resolutions']['low']:.2f}")
    print(f"  - Pre-earnings close: ${data['resolutions']['pre_earnings_close']:.2f}")
    print(f"  - Next-day close: ${data['resolutions']['next_day_close']:.2f}")

    print("\n" + "=" * 70)
    print("✓ SMOKE TEST PASSED!")
    print("=" * 70)

else:
    print("\n✗ SMOKE TEST FAILED: No data collected")
    sys.exit(1)
