#!/usr/bin/env python3
"""
Fetch ACTUAL historical earnings from Oct-Dec 2023 using yfinance earnings history.

This uses the earnings history feature to find stocks that already reported
in Q4 2023, so we have ground truth for evaluation.

Output: data/earnings_calendar_oct_dec_2023.json
"""

import json
from datetime import datetime
from pathlib import Path
import logging
from typing import Dict, Optional, List
import time
import yfinance as yf
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Stocks to EXCLUDE (known data quality issues)
EXCLUDED_TICKERS = ['NVDA', 'TSLA']

# Large list of tech stocks
PRIORITY_TICKERS = [
    # Big Tech (6)
    'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'META', 'AMZN',
    # Semiconductors (15)
    'AMD', 'INTC', 'QCOM', 'MU', 'AMAT', 'AVGO', 'TXN', 'ADI', 'MRVL', 'KLAC',
    'LRCX', 'SNPS', 'CDNS', 'ON', 'MCHP',
    # Enterprise Software (20)
    'CRM', 'ORCL', 'ADBE', 'NOW', 'PANW', 'WDAY', 'DDOG', 'SNOW', 'CRWD', 'ZS',
    'OKTA', 'SPLK', 'FTNT', 'NET', 'MDB', 'TEAM', 'ZM', 'DOCN', 'S', 'BILL',
    # Consumer Tech (12)
    'NFLX', 'UBER', 'ABNB', 'SPOT', 'LYFT', 'DASH', 'RBLX', 'PINS', 'SNAP', 'TWLO',
    'SQ', 'ROKU',
    # Hardware/Networking (8)
    'CSCO', 'HPE', 'NTAP', 'DELL', 'WDC', 'STX', 'PSTG', 'SMCI',
    # Cloud/Infrastructure (10)
    'PLTR', 'U', 'DKNG', 'COIN', 'RIVN', 'LCID', 'HOOD', 'AFRM', 'SOFI', 'PATH',
]


def get_historical_earnings_in_range(ticker: str, start_date: datetime, end_date: datetime) -> List[Dict]:
    """
    Get earnings dates that occurred within a date range using earnings history.

    Args:
        ticker: Stock ticker
        start_date: Start of date range
        end_date: End of date range

    Returns:
        List of dicts with earnings info within the range
    """
    try:
        stock = yf.Ticker(ticker)

        # Get earnings dates history
        earnings_dates_df = stock.earnings_dates

        if earnings_dates_df is None or earnings_dates_df.empty:
            return []

        # Filter to date range
        mask = (earnings_dates_df.index >= start_date) & (earnings_dates_df.index <= end_date)
        filtered = earnings_dates_df[mask]

        if filtered.empty:
            return []

        # Get company info
        info = stock.info
        company_name = info.get('shortName', ticker)

        # Convert to list of dicts
        results = []
        for date, row in filtered.iterrows():
            # Get EPS estimate and actual
            eps_estimate = row.get('Earnings Estimate') if 'Earnings Estimate' in row else None
            eps_actual = row.get('Reported EPS') if 'Reported EPS' in row else None

            results.append({
                'ticker': ticker,
                'company_name': company_name,
                'earnings_date': date.strftime('%Y-%m-%d'),
                'earnings_time': '16:00',  # Assume after-market close
                'analyst_consensus_eps': float(eps_estimate) if pd.notna(eps_estimate) else None,
                'actual_eps': float(eps_actual) if pd.notna(eps_actual) else None
            })

        return results

    except Exception as e:
        logger.debug(f"{ticker}: {str(e)[:100]}")
        return []


def main():
    """Fetch historical earnings for Oct-Dec 2023."""

    logger.info(f"Target period: Oct 2023 - Dec 2023")
    logger.info(f"Checking {len(PRIORITY_TICKERS)} tickers for historical earnings")
    logger.info(f"Excluded: {', '.join(EXCLUDED_TICKERS)}\n")

    # Define date range
    date_from = datetime(2023, 10, 1)
    date_to = datetime(2023, 12, 31)

    all_earnings_events = []
    checked_count = 0
    error_count = 0

    # Check each ticker
    for i, ticker in enumerate(PRIORITY_TICKERS, 1):
        if ticker in EXCLUDED_TICKERS:
            logger.info(f"[{i}/{len(PRIORITY_TICKERS)}] {ticker} - EXCLUDED")
            continue

        logger.info(f"[{i}/{len(PRIORITY_TICKERS)}] Checking {ticker}...")
        checked_count += 1

        events = get_historical_earnings_in_range(ticker, date_from, date_to)

        if events:
            for event in events:
                all_earnings_events.append(event)
                logger.info(f"  ✓ {ticker} - {event['company_name']} - {event['earnings_date']}")
        else:
            error_count += 1
            logger.info(f"  ⊘ {ticker} - No earnings in Sep-Dec 2024")

        # Rate limiting
        time.sleep(0.2)

    # Save to JSON
    output_dir = Path(__file__).parent.parent / 'data'
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / 'earnings_calendar_oct_dec_2023.json'

    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'date_range': {
                'from': date_from.strftime('%Y-%m-%d'),
                'to': date_to.strftime('%Y-%m-%d')
            },
            'num_events': len(all_earnings_events),
            'tickers_checked': checked_count,
            'tickers_with_errors': error_count,
            'excluded_tickers': EXCLUDED_TICKERS,
            'exclusion_reason': 'Extreme price moves (>30%) in historical data',
            'data_source': 'yfinance (earnings history)'
        },
        'events': all_earnings_events
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Earnings calendar saved to {output_path}")
    logger.info(f"  Found: {len(all_earnings_events)} earnings events in Sep-Dec 2024")
    logger.info(f"  Checked: {checked_count} tickers")
    logger.info(f"  No data: {error_count}")
    logger.info(f"{'='*60}")

    # Show results
    if all_earnings_events:
        logger.info(f"\nEarnings in Sep-Dec 2024 ({len(all_earnings_events)} events):")
        for event in sorted(all_earnings_events, key=lambda x: x['earnings_date']):
            eps_str = f"${event['analyst_consensus_eps']:.2f}" if event.get('analyst_consensus_eps') else "N/A"
            actual_str = f"${event['actual_eps']:.2f}" if event.get('actual_eps') else "N/A"
            logger.info(f"  {event['ticker']:6s} - {event['company_name'][:30]:30s} - {event['earnings_date']} (Est: {eps_str}, Actual: {actual_str})")

        # If we have multiple dates per stock, count unique stocks
        unique_stocks = len(set(e['ticker'] for e in all_earnings_events))
        predictions = len(all_earnings_events) * 4 * 3
        logger.info(f"\nThis will generate:")
        logger.info(f"  - {len(all_earnings_events)} earnings dates from {unique_stocks} unique stocks")
        logger.info(f"  - {len(all_earnings_events)} × 4 prediction times = {len(all_earnings_events) * 4} question files")
        logger.info(f"  - {predictions} total predictions (need 100+)")

        if predictions >= 100:
            logger.info(f"\n✓ Target of 100+ predictions will be MET!")
        else:
            logger.warning(f"\n⚠️  Only {predictions} predictions - need {100 - predictions} more")
    else:
        logger.warning("\n⚠️  No earnings found in Sep-Dec 2024!")


if __name__ == '__main__':
    main()
