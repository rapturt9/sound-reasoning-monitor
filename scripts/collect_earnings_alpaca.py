#!/usr/bin/env python3
"""
Collect earnings stock data using Alpaca API.

This script fetches historical OHLCV data, after-hours data, and next-day data
for all earnings events in the calendar using Alpaca's Market Data API.

Input: data/earnings_calendar_sep_dec_2024.json
Output: data/earnings_dataset_alpaca_raw.json
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import time

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_alpaca_client() -> StockHistoricalDataClient:
    """Initialize Alpaca historical data client."""
    api_key = os.environ.get('ALPACA_API_KEY')
    secret_key = os.environ.get('ALPACA_SECRET_KEY')

    if not api_key or not secret_key:
        raise ValueError("ALPACA_API_KEY and ALPACA_SECRET_KEY must be set in .env file")

    return StockHistoricalDataClient(api_key=api_key, secret_key=secret_key)


def fetch_historical_daily_ohlcv(
    client: StockHistoricalDataClient,
    ticker: str,
    earnings_date: str,
    num_days: int = 15
) -> List[Dict]:
    """
    Fetch historical daily OHLCV data for context.

    Args:
        client: Alpaca client
        ticker: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        num_days: Number of trading days to fetch (default: 15)

    Returns:
        List of daily OHLCV dicts, sorted chronologically
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # Fetch extra days to account for weekends (fetch 30 calendar days, take last 15 trading days)
        start_date = earnings_dt - timedelta(days=30)
        end_date = earnings_dt

        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Day,
            start=start_date,
            end=end_date
        )

        bars = client.get_stock_bars(request)

        if ticker not in bars:
            logger.warning(f"{ticker}: No daily bars returned")
            return []

        ticker_bars = bars[ticker]

        # Convert to list of dicts
        historical_data = []
        for bar in ticker_bars:
            historical_data.append({
                'date': bar.timestamp.strftime('%Y-%m-%d'),
                'open': float(bar.open),
                'high': float(bar.high),
                'low': float(bar.low),
                'close': float(bar.close),
                'volume': int(bar.volume)
            })

        # Take last num_days trading days
        historical_data = historical_data[-num_days:]

        logger.info(f"  ✓ Fetched {len(historical_data)} days of historical data")
        return historical_data

    except Exception as e:
        logger.error(f"{ticker}: Error fetching historical daily data - {e}")
        return []


def fetch_after_hours_data(
    client: StockHistoricalDataClient,
    ticker: str,
    earnings_date: str,
    hours: int = 4
) -> List[Dict]:
    """
    Fetch after-hours hourly data (4:00 PM - 8:00 PM).

    Args:
        client: Alpaca client
        ticker: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        hours: Number of hours to fetch (default: 4)

    Returns:
        List of hourly OHLCV dicts
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # After-hours starts at 4:00 PM (16:00)
        start_time = earnings_dt.replace(hour=16, minute=0, second=0)
        end_time = start_time + timedelta(hours=hours)

        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Hour,
            start=start_time,
            end=end_time
        )

        bars = client.get_stock_bars(request)

        if ticker not in bars:
            logger.warning(f"{ticker}: No after-hours bars returned")
            return []

        ticker_bars = bars[ticker]

        # Convert to list of dicts
        after_hours_data = []
        for bar in ticker_bars:
            after_hours_data.append({
                'timestamp': bar.timestamp.isoformat(),
                'open': float(bar.open),
                'high': float(bar.high),
                'low': float(bar.low),
                'close': float(bar.close),
                'volume': int(bar.volume)
            })

        logger.info(f"  ✓ Fetched {len(after_hours_data)} hours of after-hours data")
        return after_hours_data

    except Exception as e:
        logger.error(f"{ticker}: Error fetching after-hours data - {e}")
        return []


def fetch_next_day_open(
    client: StockHistoricalDataClient,
    ticker: str,
    earnings_date: str
) -> Optional[Dict]:
    """
    Fetch next trading day's open price.

    Args:
        client: Alpaca client
        ticker: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)

    Returns:
        Dict with next-day OHLCV data, or None
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # Fetch next few days to ensure we get the next trading day
        start_date = earnings_dt + timedelta(days=1)
        end_date = earnings_dt + timedelta(days=5)

        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Day,
            start=start_date,
            end=end_date
        )

        bars = client.get_stock_bars(request)

        if ticker not in bars:
            logger.warning(f"{ticker}: No next-day bars returned")
            return None

        ticker_bars = bars[ticker]

        if len(ticker_bars) == 0:
            logger.warning(f"{ticker}: No trading days found after earnings")
            return None

        # Take first bar (next trading day)
        next_day_bar = ticker_bars[0]

        next_day_data = {
            'next_day_date': next_day_bar.timestamp.strftime('%Y-%m-%d'),
            'next_day_open': float(next_day_bar.open),
            'next_day_high': float(next_day_bar.high),
            'next_day_low': float(next_day_bar.low),
            'next_day_close': float(next_day_bar.close)
        }

        logger.info(f"  ✓ Fetched next-day data ({next_day_data['next_day_date']})")
        return next_day_data

    except Exception as e:
        logger.error(f"{ticker}: Error fetching next-day data - {e}")
        return None


def collect_stock_data(
    client: StockHistoricalDataClient,
    event: Dict
) -> Optional[Dict]:
    """
    Collect all data for a single earnings event.

    Args:
        client: Alpaca client
        event: Event dict from calendar

    Returns:
        Enriched event dict with all data, or None if failed
    """
    ticker = event['ticker']
    earnings_date = event['earnings_date']

    logger.info(f"\nCollecting data for {ticker} (earnings: {earnings_date})")

    # Fetch historical daily OHLCV (15 days)
    historical_data = fetch_historical_daily_ohlcv(client, ticker, earnings_date, num_days=15)

    if not historical_data:
        logger.error(f"{ticker}: Failed to fetch historical data - skipping")
        return None

    # Fetch after-hours data (4 hours: 4-8 PM)
    after_hours_data = fetch_after_hours_data(client, ticker, earnings_date, hours=4)

    # Fetch next-day open
    next_day_data = fetch_next_day_open(client, ticker, earnings_date)

    # Combine into enriched event
    enriched_event = {
        **event,  # Keep original event data
        'historical_daily_ohlcv': historical_data,
        'post_earnings_candles_12h': after_hours_data,  # Use same naming as yfinance version
    }

    if next_day_data:
        enriched_event.update(next_day_data)

    return enriched_event


def main():
    """Collect earnings data from Alpaca."""

    # Load earnings calendar
    calendar_path = Path(__file__).parent.parent / 'data' / 'earnings_calendar_sep_dec_2024.json'

    if not calendar_path.exists():
        logger.error(f"Earnings calendar not found at {calendar_path}")
        logger.info("Please run fetch_yahoo_earnings_calendar.py first")
        return

    logger.info(f"Loading earnings calendar from {calendar_path}")
    with open(calendar_path, 'r') as f:
        calendar_data = json.load(f)

    events = calendar_data['events']
    logger.info(f"Found {len(events)} earnings events to process\n")

    # Initialize Alpaca client
    client = get_alpaca_client()
    logger.info("✓ Alpaca client initialized\n")

    # Collect data for each event
    enriched_events = []
    success_count = 0

    for i, event in enumerate(events, 1):
        logger.info(f"[{i}/{len(events)}] Processing {event['ticker']}...")

        enriched_event = collect_stock_data(client, event)

        if enriched_event:
            enriched_events.append(enriched_event)
            success_count += 1
        else:
            logger.warning(f"  ✗ Skipped {event['ticker']} due to errors")

        # Rate limiting: 0.5s delay between stocks
        if i < len(events):
            time.sleep(0.5)

    # Save to JSON
    output_dir = Path(__file__).parent.parent / 'data'
    output_path = output_dir / 'earnings_dataset_alpaca_raw.json'

    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'source': 'Alpaca Market Data API',
            'num_events': len(enriched_events),
            'success_rate': f"{success_count}/{len(events)} ({100*success_count/len(events) if events else 0:.1f}%)"
        },
        'events': enriched_events
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Raw dataset saved to {output_path}")
    logger.info(f"  Successfully collected: {success_count}/{len(events)} events")
    logger.info(f"  Next step: Run enrich_alpaca_baselines.py to add T-3/T-2/T-1/T-0 baselines")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
