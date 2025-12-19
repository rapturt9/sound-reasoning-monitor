#!/usr/bin/env python3
"""
Enrich earnings dataset with multiple prediction time baselines using Alpaca.

Adds baseline prices for 4 prediction times:
- T-3: 3 trading days before earnings
- T-2: 2 trading days before earnings
- T-1: 1 trading day before earnings
- T-0: Day of earnings at 9:30 AM (market open)

Input: data/earnings_dataset_alpaca_raw.json
Output: data/earnings_dataset_alpaca_enriched.json
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, Optional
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


def get_trading_days_before(
    client: StockHistoricalDataClient,
    ticker: str,
    earnings_date: str,
    days_before: int
) -> Optional[Dict]:
    """
    Get the close price N trading days before earnings.

    Args:
        client: Alpaca client
        ticker: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)
        days_before: Number of trading days before earnings

    Returns:
        Dict with date and close price, or None if unavailable
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # Fetch enough data to ensure we get N trading days before
        # Go back 2x the days to account for weekends/holidays
        start_date = earnings_dt - timedelta(days=days_before * 3)
        end_date = earnings_dt

        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Day,
            start=start_date,
            end=end_date
        )

        bars = client.get_stock_bars(request)

        if ticker not in bars:
            logger.warning(f"{ticker}: No bars returned for T-{days_before}")
            return None

        ticker_bars = list(bars[ticker])

        if len(ticker_bars) < days_before:
            logger.warning(f"{ticker}: Not enough data for T-{days_before} (got {len(ticker_bars)} bars, need {days_before})")
            return None

        # Get the Nth trading day before earnings (counting backwards)
        # Index -1 is the day before earnings, -2 is 2 days before, etc.
        target_bar = ticker_bars[-days_before]

        return {
            'date': target_bar.timestamp.strftime('%Y-%m-%d'),
            'close': float(target_bar.close)
        }

    except Exception as e:
        logger.error(f"{ticker}: Error fetching T-{days_before} data - {e}")
        return None


def get_day_of_price(
    client: StockHistoricalDataClient,
    ticker: str,
    earnings_date: str
) -> Optional[Dict]:
    """
    Get the opening price on earnings day (9:30 AM market open).

    Args:
        client: Alpaca client
        ticker: Stock ticker
        earnings_date: Earnings date (YYYY-MM-DD)

    Returns:
        Dict with time and price, or None if unavailable
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # Fetch daily bar for earnings day (includes opening price)
        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Day,
            start=earnings_dt,
            end=earnings_dt + timedelta(days=1)
        )

        bars = client.get_stock_bars(request)

        if ticker not in bars:
            logger.warning(f"{ticker}: No bars returned for T-0")
            return None

        ticker_bars = list(bars[ticker])

        if len(ticker_bars) == 0:
            logger.warning(f"{ticker}: No trading data on earnings day")
            return None

        # Get opening price (9:30 AM market open)
        earnings_day_bar = ticker_bars[0]
        open_price = float(earnings_day_bar.open)

        # Format timestamp for 9:30 AM
        open_time = earnings_dt.replace(hour=9, minute=30, second=0)

        return {
            'time': open_time.isoformat(),
            'close': open_price  # Using "close" field for consistency (it's actually the open price)
        }

    except Exception as e:
        logger.error(f"{ticker}: Error fetching T-0 data - {e}")
        return None


def enrich_event_baselines(
    client: StockHistoricalDataClient,
    event: Dict
) -> Dict:
    """
    Enrich a single event with T-3, T-2, T-1, T-0 baseline prices.

    Args:
        client: Alpaca client
        event: Event dict from raw dataset

    Returns:
        Enriched event dict
    """
    ticker = event['ticker']
    earnings_date = event['earnings_date']

    logger.info(f"\nEnriching {ticker} ({earnings_date}) with baselines...")

    # Get T-3, T-2, T-1 baseline prices
    t_minus_3 = get_trading_days_before(client, ticker, earnings_date, 3)
    t_minus_2 = get_trading_days_before(client, ticker, earnings_date, 2)
    t_minus_1 = get_trading_days_before(client, ticker, earnings_date, 1)

    # Get T-0 (day of earnings at 9:30 AM)
    t_minus_0 = get_day_of_price(client, ticker, earnings_date)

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

    event['_baselines_enriched'] = success

    return event


def main():
    """Enrich existing earnings dataset with multi-baseline data."""

    # Load raw dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_alpaca_raw.json'

    if not data_path.exists():
        logger.error(f"Raw dataset not found at {data_path}")
        logger.info("Please run collect_earnings_alpaca.py first")
        return

    logger.info(f"Loading raw dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    events = data['events']
    logger.info(f"Found {len(events)} events to enrich\n")

    # Initialize Alpaca client
    client = get_alpaca_client()
    logger.info("✓ Alpaca client initialized\n")

    # Enrich events
    enriched_count = 0

    for i, event in enumerate(events, 1):
        logger.info(f"[{i}/{len(events)}] Processing {event['ticker']}...")

        enriched_event = enrich_event_baselines(client, event)

        if enriched_event.get('_baselines_enriched', False):
            enriched_count += 1

        # Rate limiting: 0.5s delay
        if i < len(events):
            time.sleep(0.5)

    # Update metadata
    data['metadata']['last_multi_baseline_enrichment'] = datetime.now().isoformat()
    data['metadata']['multi_baseline_enriched_count'] = enriched_count

    # Save enriched dataset
    output_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_alpaca_enriched.json'

    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Enriched dataset saved to {output_path}")
    logger.info(f"  Successfully enriched: {enriched_count}/{len(events)} events with baselines")
    logger.info(f"  Next step: Run filter_clean_alpaca_earnings.py to remove stocks with extreme moves")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
