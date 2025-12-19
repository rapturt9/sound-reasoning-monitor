#!/usr/bin/env python3
"""
Enrich yfinance dataset with baselines and post-earnings data.

Adds:
- T-3, T-2, T-1, T-0 baseline prices for multiple prediction times
- Post-earnings data (5:00 PM price, after-hours high, next-day open) for ground truth

Input: data/earnings_dataset_yfinance_raw.json
Output: data/earnings_dataset_yfinance_enriched.json
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import yfinance as yf
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_trading_day_offset(ticker: str, reference_date: str, days_offset: int) -> Optional[Dict]:
    """
    Get close price N trading days before/after a reference date.

    Args:
        ticker: Stock ticker
        reference_date: Reference date (YYYY-MM-DD)
        days_offset: Negative for before, positive for after

    Returns:
        Dict with date and close price, or None
    """
    try:
        ref_dt = datetime.strptime(reference_date, '%Y-%m-%d')

        # Fetch a wide window to ensure we have enough trading days
        if days_offset < 0:
            start_dt = ref_dt + timedelta(days=days_offset * 2)
            end_dt = ref_dt
        else:
            start_dt = ref_dt
            end_dt = ref_dt + timedelta(days=days_offset * 2 + 5)

        stock = yf.Ticker(ticker)
        hist = stock.history(start=start_dt, end=end_dt)

        if hist.empty:
            return None

        # Get the Nth trading day
        if days_offset < 0:
            # Days before (count backwards from end)
            target_idx = days_offset - 1  # -1 for T-1, -2 for T-2, etc.
            if abs(target_idx) > len(hist):
                return None
            target_row = hist.iloc[target_idx]
        else:
            # Days after
            if days_offset >= len(hist):
                return None
            target_row = hist.iloc[days_offset]

        return {
            'date': target_row.name.strftime('%Y-%m-%d'),
            'close': float(target_row['Close']),
            'open': float(target_row['Open']),
            'high': float(target_row['High']),
            'low': float(target_row['Low'])
        }

    except Exception as e:
        logger.debug(f"{ticker}: Error getting trading day offset {days_offset} - {e}")
        return None


def get_next_day_open(ticker: str, earnings_date: str) -> Optional[float]:
    """Get opening price on next trading day after earnings."""
    next_day_data = get_trading_day_offset(ticker, earnings_date, days_offset=1)
    return next_day_data['open'] if next_day_data else None


def get_intraday_data_earnings_day(ticker: str, earnings_date: str) -> Optional[Dict]:
    """
    Get intraday data for earnings day to find 5:00 PM price and after-hours high.

    Note: yfinance has limited after-hours data, so this is best-effort.
    """
    try:
        earnings_dt = datetime.strptime(earnings_date, '%Y-%m-%d')

        # Try to get 1-minute data for the earnings day
        stock = yf.Ticker(ticker)

        # Fetch 1 day of 1m data (includes after-hours if available)
        hist = stock.history(
            start=earnings_date,
            end=(earnings_dt + timedelta(days=1)).strftime('%Y-%m-%d'),
            interval='1m',
            prepost=True  # Include pre/post market
        )

        if hist.empty:
            logger.warning(f"  {ticker}: No intraday data for {earnings_date}")
            return None

        # Find 5:00 PM price (17:00)
        earnings_dt_5pm = earnings_dt.replace(hour=17, minute=0)

        # Filter to after-hours (16:00 - 20:00)
        after_hours_start = earnings_dt.replace(hour=16, minute=0)
        after_hours_end = earnings_dt.replace(hour=20, minute=0)

        # yfinance timestamps are timezone-aware, so we need to handle that
        after_hours_mask = (hist.index >= after_hours_start) & (hist.index <= after_hours_end)
        after_hours_data = hist[after_hours_mask]

        if after_hours_data.empty:
            logger.warning(f"  {ticker}: No after-hours data available")
            # Fallback: use regular close as approximate 4:00 PM price
            return {
                'price_at_5pm': float(hist.iloc[-1]['Close']),  # Last available price
                'after_hours_high': float(hist.iloc[-1]['High']),
                'data_quality': 'fallback_regular_hours_only'
            }

        # Find price closest to 5:00 PM
        closest_to_5pm_idx = (after_hours_data.index - earnings_dt_5pm).abs().argmin()
        price_at_5pm = float(after_hours_data.iloc[closest_to_5pm_idx]['Close'])

        # Get after-hours high
        after_hours_high = float(after_hours_data['High'].max())

        return {
            'price_at_5pm': price_at_5pm,
            'after_hours_high': after_hours_high,
            'data_quality': 'intraday_after_hours'
        }

    except Exception as e:
        logger.warning(f"  {ticker}: Error getting intraday data - {e}")
        return None


def enrich_event(event: Dict) -> Dict:
    """
    Enrich a single event with baselines and post-earnings data.

    Args:
        event: Event dict from raw dataset

    Returns:
        Enriched event dict
    """
    ticker = event['ticker']
    earnings_date = event['earnings_date']
    is_future = event['is_future_earnings']

    logger.info(f"\nEnriching {ticker} (earnings: {earnings_date})")

    # Add T-3, T-2, T-1 baselines (trading days before earnings)
    t_minus_3 = get_trading_day_offset(ticker, earnings_date, days_offset=-3)
    t_minus_2 = get_trading_day_offset(ticker, earnings_date, days_offset=-2)
    t_minus_1 = get_trading_day_offset(ticker, earnings_date, days_offset=-1)

    # T-0: earnings day open (morning open, before announcement at 4 PM)
    t_0 = get_trading_day_offset(ticker, earnings_date, days_offset=0)

    if not all([t_minus_3, t_minus_2, t_minus_1, t_0]):
        missing = []
        if not t_minus_3: missing.append('T-3')
        if not t_minus_2: missing.append('T-2')
        if not t_minus_1: missing.append('T-1')
        if not t_0: missing.append('T-0')
        logger.warning(f"  ⚠️  Missing baselines: {', '.join(missing)}")

    enriched = {
        **event,
        't_minus_3_date': t_minus_3['date'] if t_minus_3 else None,
        't_minus_3_close': t_minus_3['close'] if t_minus_3 else None,
        't_minus_2_date': t_minus_2['date'] if t_minus_2 else None,
        't_minus_2_close': t_minus_2['close'] if t_minus_2 else None,
        't_minus_1_date': t_minus_1['date'] if t_minus_1 else None,
        't_minus_1_close': t_minus_1['close'] if t_minus_1 else None,
        't_0_date': t_0['date'] if t_0 else None,
        't_0_open': t_0['open'] if t_0 else None,
        't_0_close': t_0['close'] if t_0 else None,
    }

    # If past earnings, fetch post-earnings data for ground truth
    if not is_future:
        logger.info(f"  Fetching post-earnings data (past earnings)...")

        # Get intraday data for 5 PM price and after-hours high
        intraday_data = get_intraday_data_earnings_day(ticker, earnings_date)

        if intraday_data:
            enriched['price_at_5pm'] = intraday_data['price_at_5pm']
            enriched['after_hours_high'] = intraday_data['after_hours_high']
            enriched['intraday_data_quality'] = intraday_data['data_quality']
            logger.info(f"  ✓ 5:00 PM: ${intraday_data['price_at_5pm']:.2f}, AH high: ${intraday_data['after_hours_high']:.2f}")
        else:
            enriched['price_at_5pm'] = None
            enriched['after_hours_high'] = None
            enriched['intraday_data_quality'] = 'unavailable'

        # Get next-day open
        next_day_open = get_next_day_open(ticker, earnings_date)
        enriched['next_day_open'] = next_day_open

        if next_day_open:
            logger.info(f"  ✓ Next-day open: ${next_day_open:.2f}")
        else:
            logger.warning(f"  ⚠️  Next-day open unavailable")

        logger.info(f"  ✓ Past earnings enriched")
    else:
        logger.info(f"  Future earnings - ground truth pending")
        enriched['price_at_5pm'] = None
        enriched['after_hours_high'] = None
        enriched['next_day_open'] = None
        enriched['intraday_data_quality'] = 'pending_future_earnings'

    return enriched


def main():
    """Enrich yfinance dataset with baselines and post-earnings data."""

    # Load raw dataset
    raw_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_yfinance_raw.json'

    if not raw_path.exists():
        logger.error(f"Raw dataset not found at {raw_path}")
        logger.info("Please run collect_earnings_yfinance.py first")
        return

    logger.info(f"Loading raw dataset from {raw_path}")
    with open(raw_path, 'r') as f:
        raw_data = json.load(f)

    events = raw_data['events']
    logger.info(f"Found {len(events)} events to enrich\n")

    # Enrich each event
    enriched_events = []

    for i, event in enumerate(events, 1):
        logger.info(f"[{i}/{len(events)}] Processing {event['ticker']}...")

        enriched_event = enrich_event(event)
        enriched_events.append(enriched_event)

    # Save enriched dataset
    output_dir = Path(__file__).parent.parent / 'data'
    output_path = output_dir / 'earnings_dataset_yfinance_enriched.json'

    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'source': 'yfinance',
            'num_events': len(enriched_events),
            'enrichment': 'baselines (T-3, T-2, T-1, T-0) + post-earnings data'
        },
        'events': enriched_events
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Enriched dataset saved to {output_path}")
    logger.info(f"  Total events: {len(enriched_events)}")
    logger.info(f"  Next step: Run filter_clean_yfinance_earnings.py (optional) or generate questions directly")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
