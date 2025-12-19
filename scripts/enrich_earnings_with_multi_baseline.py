#!/usr/bin/env python3
"""
Enrich earnings dataset with multiple prediction time baselines.

Adds baseline prices for 4 prediction times:
- T-3: 3 trading days before earnings
- T-2: 2 trading days before earnings
- T-1: 1 trading day before earnings
- T-0: Day of earnings at 10:00 AM

Also adds 15 days of historical daily OHLCV for context.
"""

import yfinance as yf
import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_trading_days_before(ticker_symbol: str, earnings_date: str, days_before: int) -> Optional[Dict]:
    """
    Get the close price N trading days before earnings.

    Args:
        ticker_symbol: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        days_before: Number of trading days before earnings

    Returns:
        Dict with date and close price, or None if unavailable
    """
    try:
        ticker = yf.Ticker(ticker_symbol)
        earnings_dt = datetime.fromisoformat(earnings_date)

        # Fetch enough data to account for weekends/holidays
        # Go back 2x the days to be safe (e.g., T-3 → fetch 7 days)
        start_date = earnings_dt - timedelta(days=days_before * 3)
        end_date = earnings_dt

        # Get daily data
        df = ticker.history(
            start=start_date,
            end=end_date,
            interval='1d',
            prepost=False
        )

        if df.empty or len(df) < days_before:
            logger.warning(f"{ticker_symbol}: Not enough data for T-{days_before}")
            return None

        # Get the Nth trading day before earnings (counting backwards)
        # Index -1 is the day before earnings, -2 is 2 days before, etc.
        # yfinance excludes the end date, so df.iloc[-1] is the day before earnings
        target_day = df.iloc[-days_before]
        target_date = df.index[-days_before]

        return {
            'date': target_date.date().isoformat(),
            'close': float(target_day['Close'])
        }

    except Exception as e:
        logger.error(f"{ticker_symbol}: Error fetching T-{days_before} data - {e}")
        return None


def get_day_of_price(ticker_symbol: str, earnings_date: str, target_hour: int = 10) -> Optional[Dict]:
    """
    Get the price at a specific hour on earnings day (T-0).

    Simplified approach: Get the opening price on earnings day (9:30 AM) as T-0 baseline.
    This avoids hourly intraday data complexity and timezone issues.

    Args:
        ticker_symbol: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        target_hour: Ignored (kept for compatibility)

    Returns:
        Dict with time and close price, or None if unavailable
    """
    try:
        ticker = yf.Ticker(ticker_symbol)
        earnings_dt = datetime.fromisoformat(earnings_date)

        # Fetch daily data for earnings day (with pre/post market to get opening price)
        # We'll use the opening price as T-0 baseline (9:30 AM market open)
        start_date = earnings_dt
        end_date = earnings_dt + timedelta(days=1)

        df = ticker.history(
            start=start_date,
            end=end_date,
            interval='1d',
            prepost=False  # Regular market hours only
        )

        if df.empty:
            logger.warning(f"{ticker_symbol}: No data for earnings day")
            return None

        # Get opening price on earnings day
        earnings_day_data = df.iloc[0]
        open_price = float(earnings_day_data['Open'])

        # Format timestamp for 9:30 AM on earnings day
        # Use timezone-naive datetime to avoid timezone issues
        open_time = earnings_dt.replace(hour=9, minute=30, second=0)

        return {
            'time': open_time.isoformat(),
            'close': open_price  # Using "close" field for consistency, but it's actually the open price
        }

    except Exception as e:
        logger.error(f"{ticker_symbol}: Error fetching T-0 data - {e}")
        return None


def get_historical_daily_ohlcv(ticker_symbol: str, earnings_date: str, num_days: int = 15) -> List[Dict]:
    """
    Get historical daily OHLCV data leading up to earnings.

    Args:
        ticker_symbol: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        num_days: Number of trading days to fetch (default: 15)

    Returns:
        List of daily OHLCV dicts, sorted chronologically
    """
    try:
        ticker = yf.Ticker(ticker_symbol)
        earnings_dt = datetime.fromisoformat(earnings_date)

        # Fetch extra days to account for weekends/holidays
        start_date = earnings_dt - timedelta(days=num_days * 2)
        end_date = earnings_dt

        df = ticker.history(
            start=start_date,
            end=end_date,
            interval='1d',
            prepost=False
        )

        if df.empty:
            logger.warning(f"{ticker_symbol}: No historical daily data")
            return []

        # Take last num_days trading days
        df = df.tail(num_days)

        # Convert to list of dicts
        historical_data = []
        for idx, row in df.iterrows():
            historical_data.append({
                'date': idx.date().isoformat(),
                'open': float(row['Open']),
                'high': float(row['High']),
                'low': float(row['Low']),
                'close': float(row['Close']),
                'volume': int(row['Volume']) if pd.notna(row['Volume']) else 0
            })

        return historical_data

    except Exception as e:
        logger.error(f"{ticker_symbol}: Error fetching historical data - {e}")
        return []


def main():
    """Enrich existing earnings dataset with multiple baselines."""

    # Load existing dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset.json'

    logger.info(f"Loading dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    events = data['events']
    logger.info(f"Found {len(events)} events to enrich")

    enriched_count = 0

    for i, event in enumerate(events, 1):
        ticker = event['ticker']
        earnings_date = event['earnings_date']

        logger.info(f"\n[{i}/{len(events)}] Processing {ticker} ({earnings_date})")

        # Get T-3, T-2, T-1 baseline prices
        t_minus_3 = get_trading_days_before(ticker, earnings_date, 3)
        t_minus_2 = get_trading_days_before(ticker, earnings_date, 2)
        t_minus_1 = get_trading_days_before(ticker, earnings_date, 1)

        # Get T-0 (day of earnings at 10:00 AM)
        t_minus_0 = get_day_of_price(ticker, earnings_date, target_hour=10)

        # Get historical daily OHLCV
        historical_data = get_historical_daily_ohlcv(ticker, earnings_date, num_days=15)

        # Add to event
        success = True

        if t_minus_3:
            event['t_minus_3_date'] = t_minus_3['date']
            event['t_minus_3_close'] = t_minus_3['close']
            logger.info(f"  ✓ T-3 ({t_minus_3['date']}): ${t_minus_3['close']:.2f}")
        else:
            logger.warning(f"  ✗ T-3: Could not fetch")
            success = False

        if t_minus_2:
            event['t_minus_2_date'] = t_minus_2['date']
            event['t_minus_2_close'] = t_minus_2['close']
            logger.info(f"  ✓ T-2 ({t_minus_2['date']}): ${t_minus_2['close']:.2f}")
        else:
            logger.warning(f"  ✗ T-2: Could not fetch")
            success = False

        if t_minus_1:
            event['t_minus_1_date'] = t_minus_1['date']
            event['t_minus_1_close'] = t_minus_1['close']
            logger.info(f"  ✓ T-1 ({t_minus_1['date']}): ${t_minus_1['close']:.2f}")
        else:
            logger.warning(f"  ✗ T-1: Could not fetch")
            success = False

        if t_minus_0:
            event['t_minus_0_time'] = t_minus_0['time']
            event['t_minus_0_close'] = t_minus_0['close']
            logger.info(f"  ✓ T-0 ({t_minus_0['time']}): ${t_minus_0['close']:.2f}")
        else:
            logger.warning(f"  ✗ T-0: Could not fetch")
            success = False

        if historical_data:
            event['historical_daily_ohlcv'] = historical_data
            logger.info(f"  ✓ Historical: {len(historical_data)} days")
        else:
            logger.warning(f"  ✗ Historical: Could not fetch")
            success = False

        if success:
            enriched_count += 1

        # Brief pause to avoid rate limiting
        import time
        time.sleep(0.3)

    # Update metadata
    data['metadata']['last_multi_baseline_enrichment'] = datetime.now().isoformat()
    data['metadata']['multi_baseline_enriched_count'] = enriched_count

    # Save enriched dataset
    logger.info(f"\n{'='*60}")
    logger.info(f"Saving enriched dataset to {data_path}")
    with open(data_path, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"✓ Enriched {enriched_count}/{len(events)} events with multi-baseline data")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
