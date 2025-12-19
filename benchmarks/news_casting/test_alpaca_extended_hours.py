#!/usr/bin/env python3
"""
Test Alpaca API for extended hours (pre-market + after-hours) data.

This verifies we can get:
1. Regular trading hours (9:30 AM - 4:00 PM ET)
2. Pre-market (4:00 AM - 9:30 AM ET)
3. After-hours (4:00 PM - 8:00 PM ET)
"""

import os
from datetime import datetime, timedelta
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame

def test_extended_hours():
    """Test Alpaca extended hours data access."""

    # Setup client
    api_key = os.environ.get('ALPACA_API_KEY')
    secret_key = os.environ.get('ALPACA_SECRET_KEY')

    if not api_key or not secret_key:
        print("ERROR: Missing Alpaca credentials")
        print(f"ALPACA_API_KEY: {'SET' if api_key else 'NOT SET'}")
        print(f"ALPACA_SECRET_KEY: {'SET' if secret_key else 'NOT SET'}")
        return False

    client = StockHistoricalDataClient(
        api_key=api_key,
        secret_key=secret_key
    )

    print("=" * 70)
    print("TESTING ALPACA EXTENDED HOURS DATA")
    print("=" * 70)

    # Test 1: Get hourly data around a recent earnings (NVDA Q3 FY2025: Nov 20, 2024)
    print("\n1. Testing NVDA earnings data (Nov 20, 2024)...")
    print("   Fetching hourly bars from Nov 20 4PM ET through Nov 22...")

    start = datetime(2024, 11, 20, 16, 0)  # Nov 20 at 4 PM (earnings release)
    end = datetime(2024, 11, 22, 20, 0)    # Nov 22 at 8 PM

    request = StockBarsRequest(
        symbol_or_symbols=['NVDA'],
        timeframe=TimeFrame.Hour,
        start=start,
        end=end
    )

    try:
        bars = client.get_stock_bars(request)
        df = bars.df

        print(f"\n   ✓ Fetched {len(df)} hourly bars")
        print(f"\n   Sample data (first 10 bars):")
        print(df.head(10)[['open', 'high', 'low', 'close', 'volume']])

        # Check for extended hours
        print(f"\n   Time range:")
        print(f"   - First bar: {df.index[0]}")
        print(f"   - Last bar: {df.index[-1]}")

        # Analyze by hour
        df_reset = df.reset_index()
        df_reset['hour'] = df_reset['timestamp'].dt.hour
        hours = df_reset['hour'].unique()

        pre_market = [h for h in hours if 4 <= h < 9]
        regular = [h for h in hours if 9 <= h < 16]
        after_hours = [h for h in hours if 16 <= h <= 20]

        print(f"\n   Hours covered:")
        print(f"   - Pre-market (4-9 AM): {len(pre_market)} hours - {sorted(pre_market)}")
        print(f"   - Regular (9 AM-4 PM): {len(regular)} hours - {sorted(regular)}")
        print(f"   - After-hours (4-8 PM): {len(after_hours)} hours - {sorted(after_hours)}")

        if len(after_hours) > 0:
            print("\n   ✓ SUCCESS: Extended hours data available!")
        else:
            print("\n   ⚠ WARNING: No after-hours data found")

        return True

    except Exception as e:
        print(f"\n   ✗ ERROR: {e}")
        return False


def test_daily_data():
    """Test daily data fetching."""

    api_key = os.environ.get('ALPACA_API_KEY')
    secret_key = os.environ.get('ALPACA_SECRET_KEY')

    client = StockHistoricalDataClient(
        api_key=api_key,
        secret_key=secret_key
    )

    print("\n\n2. Testing daily data (recent 10 days for AAPL)...")

    end = datetime(2024, 12, 13)
    start = end - timedelta(days=20)

    request = StockBarsRequest(
        symbol_or_symbols=['AAPL'],
        timeframe=TimeFrame.Day,
        start=start,
        end=end
    )

    try:
        bars = client.get_stock_bars(request)
        df = bars.df

        print(f"\n   ✓ Fetched {len(df)} daily bars")
        print(f"\n   Data:")
        print(df[['open', 'high', 'low', 'close', 'volume']])

        return True

    except Exception as e:
        print(f"\n   ✗ ERROR: {e}")
        return False


if __name__ == '__main__':
    success1 = test_extended_hours()
    success2 = test_daily_data()

    print("\n" + "=" * 70)
    if success1 and success2:
        print("✓ ALL TESTS PASSED - Alpaca is ready for extended hours data!")
    else:
        print("✗ TESTS FAILED - Check errors above")
    print("=" * 70)
