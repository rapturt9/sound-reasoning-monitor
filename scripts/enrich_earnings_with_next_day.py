#!/usr/bin/env python3
"""
Enrich earnings dataset with next trading day data.

Adds:
- next_day_open: Opening price on the next trading day
- next_day_high: High price on the next trading day
- next_day_low: Low price on the next trading day
- next_day_close: Closing price on the next trading day

This allows us to ask questions about continuation/reversal.
"""

import yfinance as yf
import json
from datetime import datetime, timedelta
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_next_trading_day(ticker_symbol: str, earnings_date: str) -> dict:
    """
    Fetch next trading day data after earnings.

    Args:
        ticker_symbol: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)

    Returns:
        Dict with next_day_open, high, low, close, or None if unavailable
    """
    try:
        ticker = yf.Ticker(ticker_symbol)

        # Parse earnings date
        earnings_dt = datetime.fromisoformat(earnings_date)

        # Fetch next 5 days (to account for weekends/holidays)
        start_date = earnings_dt + timedelta(days=1)
        end_date = earnings_dt + timedelta(days=5)

        # Get daily data
        df = ticker.history(
            start=start_date,
            end=end_date,
            interval='1d',
            prepost=False  # Just regular market hours
        )

        if df.empty:
            logger.warning(f"{ticker_symbol}: No next-day data available")
            return None

        # Get first trading day after earnings
        first_day = df.iloc[0]

        return {
            'next_day_date': df.index[0].date().isoformat(),
            'next_day_open': float(first_day['Open']),
            'next_day_high': float(first_day['High']),
            'next_day_low': float(first_day['Low']),
            'next_day_close': float(first_day['Close']),
            'next_day_volume': int(first_day['Volume'])
        }

    except Exception as e:
        logger.error(f"{ticker_symbol}: Error fetching next-day data - {e}")
        return None


def main():
    """Enrich existing earnings dataset with next-day data."""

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

        logger.info(f"[{i}/{len(events)}] Fetching next-day data for {ticker} ({earnings_date})")

        next_day_data = get_next_trading_day(ticker, earnings_date)

        if next_day_data:
            event.update(next_day_data)
            enriched_count += 1
            logger.info(f"  ✓ Next day open: ${next_day_data['next_day_open']:.2f}")
        else:
            logger.warning(f"  ✗ Could not fetch next-day data")

        # Brief pause to avoid rate limiting
        import time
        time.sleep(0.3)

    # Update metadata
    data['metadata']['last_next_day_enrichment'] = datetime.now().isoformat()
    data['metadata']['next_day_enriched_count'] = enriched_count

    # Save enriched dataset
    logger.info(f"\nSaving enriched dataset to {data_path}")
    with open(data_path, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"✓ Enriched {enriched_count}/{len(events)} events with next-day data")


if __name__ == '__main__':
    main()
