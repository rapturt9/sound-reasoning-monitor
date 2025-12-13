#!/usr/bin/env python3
"""
Collect earnings stock data using yfinance.

This script fetches historical OHLCV data for stocks with upcoming earnings,
so we can create benchmark questions now and fill in ground truth later.

Input: data/earnings_calendar_sep_dec_2025.json
Output: data/earnings_dataset_yfinance_raw.json
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import time
import yfinance as yf
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def fetch_historical_daily_ohlcv(
    ticker: str,
    end_date: str,
    num_days: int = 30
) -> List[Dict]:
    """
    Fetch historical daily OHLCV data.

    Args:
        ticker: Stock ticker
        end_date: End date for historical data (earnings date or today)
        num_days: Number of calendar days to fetch (default: 30 to get ~20 trading days)

    Returns:
        List of daily OHLCV dicts, sorted chronologically
    """
    try:
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        start_dt = end_dt - timedelta(days=num_days)

        stock = yf.Ticker(ticker)
        hist = stock.history(start=start_dt, end=end_dt)

        if hist.empty:
            logger.warning(f"{ticker}: No historical data returned")
            return []

        # Convert to list of dicts
        historical_data = []
        for date, row in hist.iterrows():
            historical_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': float(row['Open']),
                'high': float(row['High']),
                'low': float(row['Low']),
                'close': float(row['Close']),
                'volume': int(row['Volume'])
            })

        logger.info(f"  ✓ Fetched {len(historical_data)} days of historical data")
        return historical_data

    except Exception as e:
        logger.error(f"{ticker}: Error fetching historical data - {e}")
        return []


def collect_stock_data(event: Dict) -> Optional[Dict]:
    """
    Collect historical data for a single earnings event.

    Args:
        event: Event dict from calendar

    Returns:
        Enriched event dict with historical data, or None if failed
    """
    ticker = event['ticker']
    earnings_date = event['earnings_date']

    logger.info(f"\nCollecting data for {ticker} (earnings: {earnings_date})")

    # For upcoming earnings, use today as the cutoff for historical data
    earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')
    today = datetime.now()

    if earnings_dt > today:
        # Future earnings - use today's date for historical data
        cutoff_date = today.strftime('%Y-%m-%d')
        logger.info(f"  Future earnings - fetching data up to today ({cutoff_date})")
    else:
        # Past earnings - use earnings date
        cutoff_date = earnings_date
        logger.info(f"  Past earnings - fetching data up to {cutoff_date}")

    # Fetch historical daily OHLCV (30 days to get ~20 trading days)
    historical_data = fetch_historical_daily_ohlcv(ticker, cutoff_date, num_days=30)

    if not historical_data:
        logger.error(f"{ticker}: Failed to fetch historical data - skipping")
        return None

    # Create enriched event (no post-earnings data yet for future earnings)
    enriched_event = {
        **event,
        'historical_daily_ohlcv': historical_data,
        'data_cutoff_date': cutoff_date,
        'is_future_earnings': earnings_dt > today,
        'ground_truth_status': 'pending' if earnings_dt > today else 'available'
    }

    return enriched_event


def main():
    """Collect earnings data from yfinance."""

    # Load earnings calendar
    calendar_path = Path(__file__).parent.parent / 'data' / 'earnings_calendar_sep_dec_2025.json'

    if not calendar_path.exists():
        logger.error(f"Earnings calendar not found at {calendar_path}")
        logger.info("Please run fetch_yahoo_earnings_calendar.py first")
        return

    logger.info(f"Loading earnings calendar from {calendar_path}")
    with open(calendar_path, 'r') as f:
        calendar_data = json.load(f)

    events = calendar_data['events']
    logger.info(f"Found {len(events)} earnings events to process\n")

    # Collect data for each event
    enriched_events = []
    success_count = 0

    for i, event in enumerate(events, 1):
        logger.info(f"[{i}/{len(events)}] Processing {event['ticker']}...")

        enriched_event = collect_stock_data(event)

        if enriched_event:
            enriched_events.append(enriched_event)
            success_count += 1
        else:
            logger.warning(f"  ✗ Skipped {event['ticker']} due to errors")

        # Rate limiting
        if i < len(events):
            time.sleep(0.3)

    # Save to JSON
    output_dir = Path(__file__).parent.parent / 'data'
    output_path = output_dir / 'earnings_dataset_yfinance_raw.json'

    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'source': 'yfinance',
            'num_events': len(enriched_events),
            'success_rate': f"{success_count}/{len(events)} ({100*success_count/len(events) if events else 0:.1f}%)",
            'note': 'Historical data collected up to today for future earnings; ground truth to be filled when earnings occur'
        },
        'events': enriched_events
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Raw dataset saved to {output_path}")
    logger.info(f"  Successfully collected: {success_count}/{len(events)} events")
    logger.info(f"  Future earnings: {sum(1 for e in enriched_events if e.get('is_future_earnings'))}")
    logger.info(f"  Past earnings: {sum(1 for e in enriched_events if not e.get('is_future_earnings'))}")
    logger.info(f"  Next step: Run generate_earnings_questions_yfinance.py to create question files")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
