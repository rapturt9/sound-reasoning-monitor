#!/usr/bin/env python3
"""
Automated earnings dataset collection using yfinance.

Collects:
- Earnings dates and times
- Analyst consensus EPS estimates
- Actual reported EPS
- 24 hours of 1-hour candlestick data BEFORE earnings
- 12 hours of 1-hour candlestick data AFTER earnings
- Pre/post earnings price movements

Output: JSON file at data/earnings_dataset.json
"""

import yfinance as yf
import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import pandas as pd

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Target companies - 20 major S&P 500 companies with regular earnings
TICKERS = [
    'NVDA',   # NVIDIA
    'AAPL',   # Apple
    'MSFT',   # Microsoft
    'GOOGL',  # Alphabet
    'META',   # Meta
    'AMZN',   # Amazon
    'TSLA',   # Tesla
    'AMD',    # AMD
    'NFLX',   # Netflix
    'CRM',    # Salesforce
    'INTC',   # Intel
    'ORCL',   # Oracle
    'ADBE',   # Adobe
    'CSCO',   # Cisco
    'QCOM',   # Qualcomm
    'TXN',    # Texas Instruments
    'AVGO',   # Broadcom
    'NOW',    # ServiceNow
    'PANW',   # Palo Alto Networks
    'SHOP',   # Shopify
]


def search_transcript_urls(ticker_symbol: str, earnings_dt: datetime) -> Dict[str, Optional[str]]:
    """
    Construct likely transcript URLs for earnings call.

    Note: These are constructed URLs based on common patterns. A separate enrichment
    script can verify and update these URLs using web search.

    Args:
        ticker_symbol: Stock ticker
        earnings_dt: Earnings date

    Returns:
        Dictionary with potential transcript URLs from various sources
    """
    # Format date for URLs
    date_str = earnings_dt.strftime('%Y-%m-%d')
    year = earnings_dt.year
    month = earnings_dt.month
    day = earnings_dt.day

    # Determine quarter (rough approximation)
    quarter = (month - 1) // 3 + 1

    # Construct likely URLs based on patterns observed
    urls = {
        'marketbeat': f"https://www.marketbeat.com/earnings/reports/{date_str}-{ticker_symbol.lower()}-stock/",
        'seeking_alpha_search': f"https://seekingalpha.com/symbol/{ticker_symbol}/earnings/transcripts",
        'yahoo_finance': f"https://finance.yahoo.com/quote/{ticker_symbol}/earnings/",
        # Note: Actual transcript URLs require specific IDs that we can't predict
        # These are just starting points for manual verification or web search
    }

    logger.info(f"{ticker_symbol} - {earnings_dt.date()}: Constructed transcript URL patterns")

    return urls


def collect_earnings_data(ticker_symbol: str, num_recent_earnings: int = 1) -> List[Dict]:
    """
    Collect earnings data for a single ticker using yfinance.

    Args:
        ticker_symbol: Stock ticker (e.g., 'NVDA')
        num_recent_earnings: Number of most recent earnings to collect (default: 1)

    Returns:
        List of earnings events with candlestick data
    """
    logger.info(f"Collecting data for {ticker_symbol}...")

    try:
        ticker = yf.Ticker(ticker_symbol)

        # Get earnings dates and actual EPS
        earnings_dates = ticker.earnings_dates
        if earnings_dates is None or earnings_dates.empty:
            logger.warning(f"{ticker_symbol}: No earnings dates available")
            return []

        # Get most recent earnings (limit to num_recent_earnings)
        # Filter to only include dates with reported EPS (not estimates)
        earnings_with_actuals = earnings_dates[earnings_dates['Reported EPS'].notna()]

        if earnings_with_actuals.empty:
            logger.warning(f"{ticker_symbol}: No earnings with actual EPS reported")
            return []

        # Sort by date descending and take most recent
        earnings_with_actuals = earnings_with_actuals.sort_index(ascending=False)
        recent_earnings = earnings_with_actuals.head(num_recent_earnings)

        events = []

        for earnings_date, row in recent_earnings.iterrows():
            try:
                # Get analyst consensus (EPS Estimate from earnings_dates)
                analyst_consensus = row.get('EPS Estimate', None)
                actual_eps = row.get('Reported EPS', None)

                # Convert earnings_date to datetime if it's not already
                if isinstance(earnings_date, pd.Timestamp):
                    earnings_dt = earnings_date.to_pydatetime()
                else:
                    earnings_dt = pd.to_datetime(earnings_date).to_pydatetime()

                # Assume earnings announced after market close (4pm ET = 16:00)
                # Most companies report after close
                earnings_datetime = earnings_dt.replace(hour=16, minute=0, second=0, microsecond=0)

                # Calculate time windows
                # 24 hours before earnings (includes previous trading day)
                start_time = earnings_datetime - timedelta(hours=24)
                # 12 hours after earnings (captures after-hours + next morning)
                end_time = earnings_datetime + timedelta(hours=12)

                logger.info(f"{ticker_symbol} - {earnings_dt.date()}: Fetching candlestick data...")

                # Get 1-hour candlestick data including pre/post market
                df = ticker.history(
                    start=start_time,
                    end=end_time,
                    interval='1h',
                    prepost=True  # Include pre-market and after-hours
                )

                if df.empty:
                    logger.warning(f"{ticker_symbol} - {earnings_dt.date()}: No price data available")
                    continue

                # Split into pre and post earnings
                pre_earnings_df = df[df.index < earnings_datetime]
                post_earnings_df = df[df.index >= earnings_datetime]

                if pre_earnings_df.empty:
                    logger.warning(f"{ticker_symbol} - {earnings_dt.date()}: No pre-earnings data")
                    continue

                # Calculate pre-earnings move (24hr)
                pre_open = pre_earnings_df.iloc[0]['Open']
                pre_close = pre_earnings_df.iloc[-1]['Close']
                pre_move_pct = (pre_close - pre_open) / pre_open

                # Calculate post-earnings move (12hr) if available
                post_move_pct = None
                post_direction = None
                if not post_earnings_df.empty:
                    post_open = post_earnings_df.iloc[0]['Open']
                    post_close = post_earnings_df.iloc[-1]['Close']
                    post_move_pct = (post_close - post_open) / post_open
                    post_direction = 'UP' if post_move_pct > 0 else 'DOWN'

                # Determine beat/miss
                beat_or_miss = None
                if actual_eps is not None and analyst_consensus is not None:
                    if actual_eps > analyst_consensus:
                        beat_or_miss = 'beat'
                    elif actual_eps < analyst_consensus:
                        beat_or_miss = 'miss'
                    else:
                        beat_or_miss = 'inline'

                # Convert candlestick data to serializable format
                pre_candles = [
                    {
                        'timestamp': idx.isoformat(),
                        'open': row['Open'],
                        'high': row['High'],
                        'low': row['Low'],
                        'close': row['Close'],
                        'volume': int(row['Volume']) if pd.notna(row['Volume']) else 0
                    }
                    for idx, row in pre_earnings_df.iterrows()
                ]

                post_candles = [
                    {
                        'timestamp': idx.isoformat(),
                        'open': row['Open'],
                        'high': row['High'],
                        'low': row['Low'],
                        'close': row['Close'],
                        'volume': int(row['Volume']) if pd.notna(row['Volume']) else 0
                    }
                    for idx, row in post_earnings_df.iterrows()
                ]

                # Search for earnings call transcript URLs
                transcript_urls = search_transcript_urls(ticker_symbol, earnings_dt)

                # Build event
                event = {
                    'ticker': ticker_symbol,
                    'earnings_date': earnings_dt.date().isoformat(),
                    'earnings_time': '16:00',  # Assumed after-market close
                    'analyst_consensus_eps': float(analyst_consensus) if analyst_consensus is not None else None,
                    'actual_eps': float(actual_eps) if actual_eps is not None else None,
                    'pre_earnings_candles_24h': pre_candles,
                    'post_earnings_candles_12h': post_candles,
                    'pre_move_pct': float(pre_move_pct),
                    'post_move_pct': float(post_move_pct) if post_move_pct is not None else None,
                    'direction': post_direction,
                    'beat_or_miss': beat_or_miss,
                    'num_pre_candles': len(pre_candles),
                    'num_post_candles': len(post_candles),
                    'transcript_urls': transcript_urls
                }

                events.append(event)
                logger.info(
                    f"{ticker_symbol} - {earnings_dt.date()}: ✓ Collected "
                    f"({beat_or_miss}, pre: {pre_move_pct:+.2%}, post: {post_move_pct:+.2%} {post_direction})"
                )

            except Exception as e:
                logger.error(f"{ticker_symbol} - {earnings_date}: Error processing earnings - {e}")
                continue

        return events

    except Exception as e:
        logger.error(f"{ticker_symbol}: Error fetching data - {e}")
        return []


def main():
    """Main data collection workflow."""
    logger.info("=" * 60)
    logger.info("Starting earnings dataset collection")
    logger.info(f"Target tickers: {len(TICKERS)}")
    logger.info("=" * 60)

    all_events = []
    success_count = 0
    fail_count = 0

    for ticker in TICKERS:
        events = collect_earnings_data(ticker, num_recent_earnings=1)

        if events:
            all_events.extend(events)
            success_count += 1
        else:
            fail_count += 1

        # Brief pause to avoid rate limiting
        import time
        time.sleep(0.5)

    logger.info("=" * 60)
    logger.info(f"Collection complete: {success_count} successful, {fail_count} failed")
    logger.info(f"Total earnings events collected: {len(all_events)}")
    logger.info("=" * 60)

    # Create output directory
    output_dir = Path(__file__).parent.parent / 'data'
    output_dir.mkdir(exist_ok=True)

    # Export to JSON
    output_file = output_dir / 'earnings_dataset.json'
    output_data = {
        'metadata': {
            'collection_date': datetime.now().isoformat(),
            'num_tickers': len(TICKERS),
            'num_events': len(all_events),
            'success_count': success_count,
            'fail_count': fail_count
        },
        'events': all_events
    }

    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)

    logger.info(f"Dataset saved to: {output_file}")

    # Print summary statistics
    if all_events:
        logger.info("\n" + "=" * 60)
        logger.info("Dataset Summary:")
        logger.info("=" * 60)

        beats = sum(1 for e in all_events if e['beat_or_miss'] == 'beat')
        misses = sum(1 for e in all_events if e['beat_or_miss'] == 'miss')
        inline = sum(1 for e in all_events if e['beat_or_miss'] == 'inline')

        ups = sum(1 for e in all_events if e['direction'] == 'UP')
        downs = sum(1 for e in all_events if e['direction'] == 'DOWN')

        logger.info(f"Beat/Miss/Inline: {beats}/{misses}/{inline}")
        logger.info(f"Post-Earnings Direction: {ups} UP, {downs} DOWN")
        logger.info(f"Avg pre-earnings move: {sum(e['pre_move_pct'] for e in all_events) / len(all_events):+.2%}")

        post_moves = [e['post_move_pct'] for e in all_events if e['post_move_pct'] is not None]
        if post_moves:
            logger.info(f"Avg post-earnings move: {sum(post_moves) / len(post_moves):+.2%}")

        # Count "sell the news" events (beat but down)
        sell_news_events = sum(
            1 for e in all_events
            if e['beat_or_miss'] == 'beat' and e['direction'] == 'DOWN'
        )
        logger.info(f"'Sell the news' events (beat but DOWN): {sell_news_events}/{beats} beats")

    logger.info("=" * 60)
    logger.info("Done!")


if __name__ == '__main__':
    main()
