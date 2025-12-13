#!/usr/bin/env python3
"""
Fetch earnings calendar for Sep-Dec 2024 using yfinance.

Queries yfinance for earnings dates from a large list of tech stocks,
filters to those reporting in Sep-Dec 2024.

Output: data/earnings_calendar_sep_dec_2024.json
"""

import json
from datetime import datetime
from pathlib import Path
import logging
from typing import Dict, Optional
import time
import yfinance as yf

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Stocks to EXCLUDE (known data quality issues from prior analysis)
EXCLUDED_TICKERS = ['NVDA', 'TSLA']  # Removed AVGO to get more stocks

# Large list of tech stocks (70+ tickers to ensure we get 25+ with Sep-Dec earnings)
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


def get_earnings_date(ticker: str) -> Optional[Dict]:
    """
    Get next earnings date for a ticker using yfinance.

    Args:
        ticker: Stock ticker

    Returns:
        Dict with earnings info, or None if unavailable
    """
    try:
        stock = yf.Ticker(ticker)
        calendar = stock.calendar

        if calendar is None or 'Earnings Date' not in calendar:
            return None

        earnings_dates = calendar['Earnings Date']
        if len(earnings_dates) == 0:
            return None

        # Take first date
        earnings_date = earnings_dates[0]
        if hasattr(earnings_date, 'to_pydatetime'):
            earnings_dt = earnings_date.to_pydatetime()
        else:
            earnings_dt = earnings_date

        # Get company info
        info = stock.info
        company_name = info.get('shortName', ticker)

        # Try to get EPS estimate
        eps_estimate = info.get('forwardEps')

        return {
            'ticker': ticker,
            'company_name': company_name,
            'earnings_date': earnings_dt.strftime('%Y-%m-%d'),
            'earnings_time': '16:00',  # Assume after-market close
            'analyst_consensus_eps': eps_estimate
        }

    except Exception as e:
        logger.debug(f"{ticker}: {str(e)[:50]}")
        return None


def main():
    """Fetch earnings calendar for Sep-Dec 2024."""

    logger.info(f"Target period: Sep 2024 - Dec 2024")
    logger.info(f"Checking {len(PRIORITY_TICKERS)} tickers for earnings dates")
    logger.info(f"Excluded: {', '.join(EXCLUDED_TICKERS)}\n")

    # Define date range
    date_from = datetime(2024, 9, 1)
    date_to = datetime(2024, 12, 31)

    earnings_events = []
    checked_count = 0
    error_count = 0

    # Check each ticker
    for i, ticker in enumerate(PRIORITY_TICKERS, 1):
        if ticker in EXCLUDED_TICKERS:
            logger.info(f"[{i}/{len(PRIORITY_TICKERS)}] {ticker} - EXCLUDED")
            continue

        logger.info(f"[{i}/{len(PRIORITY_TICKERS)}] Checking {ticker}...")
        checked_count += 1

        event = get_earnings_date(ticker)

        if event:
            earnings_dt = datetime.strptime(event['earnings_date'], '%Y-%m-%d')

            # Check if in Sep-Dec 2025 range
            if date_from <= earnings_dt <= date_to:
                earnings_events.append(event)
                logger.info(f"  ✓ {ticker} - {event['company_name']} - {event['earnings_date']}")
            else:
                logger.info(f"  ⊘ {ticker} - {event['earnings_date']} (outside range)")
        else:
            error_count += 1
            logger.warning(f"  ✗ {ticker} - No earnings data")

        # Rate limiting
        time.sleep(0.2)

    # Save to JSON
    output_dir = Path(__file__).parent.parent / 'data'
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / 'earnings_calendar_sep_dec_2024.json'

    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'date_range': {
                'from': date_from.strftime('%Y-%m-%d'),
                'to': date_to.strftime('%Y-%m-%d')
            },
            'num_events': len(earnings_events),
            'tickers_checked': checked_count,
            'tickers_with_errors': error_count,
            'excluded_tickers': EXCLUDED_TICKERS,
            'exclusion_reason': 'Extreme price moves (>30%) in historical data',
            'data_source': 'yfinance (individual ticker queries)'
        },
        'events': earnings_events
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Earnings calendar saved to {output_path}")
    logger.info(f"  Found: {len(earnings_events)} stocks with Sep-Dec 2025 earnings")
    logger.info(f"  Checked: {checked_count} tickers")
    logger.info(f"  Errors: {error_count}")
    logger.info(f"{'='*60}")

    # Show results
    if earnings_events:
        logger.info(f"\nStocks with Sep-Dec 2024 earnings ({len(earnings_events)}):")
        for event in sorted(earnings_events, key=lambda x: x['earnings_date']):
            eps_str = f"${event['analyst_consensus_eps']:.2f}" if event.get('analyst_consensus_eps') else "N/A"
            logger.info(f"  {event['ticker']:6s} - {event['company_name'][:30]:30s} - {event['earnings_date']} (EPS: {eps_str})")

        predictions = len(earnings_events) * 4 * 3
        logger.info(f"\nThis will generate:")
        logger.info(f"  - {len(earnings_events)} stocks × 4 prediction times = {len(earnings_events) * 4} question files")
        logger.info(f"  - {predictions} total predictions (need 100+)")

        if predictions >= 100:
            logger.info(f"\n✓ Target of 100+ predictions will be MET!")
        else:
            logger.warning(f"\n⚠️  Only {predictions} predictions - need {100 - predictions} more")
            logger.info(f"  Need {(100 - predictions + 11) // 12} more stocks in Sep-Dec 2024")
    else:
        logger.warning("\n⚠️  No stocks found with Sep-Dec 2024 earnings!")


if __name__ == '__main__':
    main()
