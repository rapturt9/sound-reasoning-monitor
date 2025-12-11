#!/usr/bin/env python3
"""
Add transcript URLs to existing earnings dataset.

This script enriches the dataset with verified transcript URLs from:
- Seeking Alpha
- MarketBeat
- Yahoo Finance
"""

import json
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Verified transcript URLs found via WebSearch
VERIFIED_TRANSCRIPTS = {
    'NVDA_2025-05-28': {
        'seeking_alpha': 'https://seekingalpha.com/article/4790673-nvidia-corporation-nvda-q1-2026-earnings-call-transcript',
        'marketbeat': 'https://www.marketbeat.com/earnings/reports/2025-5-28-nvidia-co-stock/',
    },
    'AAPL_2025-05-01': {
        'seeking_alpha': 'https://seekingalpha.com/article/4780879-apple-inc-aapl-q2-2025-earnings-call-transcript',
    },
}


def get_transcript_urls(ticker: str, date: str) -> dict:
    """
    Get transcript URLs for a ticker and date.

    Returns verified URLs if available, otherwise constructs likely URLs.
    """
    key = f"{ticker}_{date}"

    # Check if we have verified URLs
    if key in VERIFIED_TRANSCRIPTS:
        logger.info(f"  ✓ Using verified transcript URLs for {ticker} on {date}")
        return VERIFIED_TRANSCRIPTS[key]

    # Otherwise construct likely URLs based on patterns
    dt = datetime.fromisoformat(date)
    date_str = dt.strftime('%Y-%m-%d')

    urls = {
        'seeking_alpha_search': f"https://seekingalpha.com/symbol/{ticker}/earnings/transcripts",
        'marketbeat': f"https://www.marketbeat.com/earnings/reports/{date_str}-{ticker.lower()}-stock/",
        'yahoo_finance': f"https://finance.yahoo.com/quote/{ticker}/earnings/",
    }

    logger.info(f"  → Constructed URL patterns for {ticker} on {date}")
    return urls


def main():
    """Update dataset with transcript URLs."""

    # Load dataset
    dataset_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset.json'
    logger.info(f"Loading dataset from: {dataset_path}")

    with open(dataset_path, 'r') as f:
        dataset = json.load(f)

    logger.info(f"Found {len(dataset['events'])} events to enrich")

    # Add transcript URLs to each event
    for event in dataset['events']:
        ticker = event['ticker']
        date = event['earnings_date']

        # Add transcript URLs
        event['transcript_urls'] = get_transcript_urls(ticker, date)

    # Update metadata
    dataset['metadata']['last_enrichment'] = datetime.now().isoformat()
    dataset['metadata']['transcript_urls_added'] = True

    # Save updated dataset
    backup_path = dataset_path.parent / f"earnings_dataset_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    logger.info(f"Creating backup at: {backup_path}")
    with open(backup_path, 'w') as f:
        json.dump(dataset, f, indent=2)

    logger.info(f"Saving enriched dataset to: {dataset_path}")
    with open(dataset_path, 'w') as f:
        json.dump(dataset, f, indent=2)

    logger.info("=" * 60)
    logger.info("Dataset enrichment complete!")
    logger.info(f"Total events: {len(dataset['events'])}")

    # Count verified vs constructed URLs
    verified_count = sum(1 for e in dataset['events']
                        if f"{e['ticker']}_{e['earnings_date']}" in VERIFIED_TRANSCRIPTS)
    logger.info(f"Verified transcript URLs: {verified_count}")
    logger.info(f"Constructed URL patterns: {len(dataset['events']) - verified_count}")
    logger.info("=" * 60)


if __name__ == '__main__':
    main()
