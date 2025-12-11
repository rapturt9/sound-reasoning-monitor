#!/usr/bin/env python3
"""
Enrich existing earnings dataset with transcript URLs.

This script is meant to be run by Claude Code, which has access to WebSearch.
It reads the existing dataset, searches for transcript URLs, and updates the dataset.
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


def load_dataset(dataset_path: str) -> dict:
    """Load the existing dataset."""
    with open(dataset_path, 'r') as f:
        return json.load(f)


def save_dataset(dataset: dict, dataset_path: str):
    """Save the enriched dataset."""
    with open(dataset_path, 'w') as f:
        json.dump(dataset, f, indent=2)


def enrich_event_with_transcripts(event: dict) -> dict:
    """
    Enrich a single event with transcript URLs.

    This function returns search queries that Claude Code can execute.
    """
    ticker = event['ticker']
    date = event['earnings_date']

    # Parse date to determine quarter/year
    dt = datetime.fromisoformat(date)
    year = dt.year
    month = dt.month
    quarter = (month - 1) // 3 + 1

    # Construct search queries
    queries = {
        'marketbeat': f"{ticker} earnings call transcript {date} site:marketbeat.com",
        'seeking_alpha': f"{ticker} earnings call transcript Q{quarter} {year} site:seekingalpha.com",
        'yahoo_finance': f"{ticker} earnings call transcript {date} site:finance.yahoo.com"
    }

    return queries


def main():
    """Main enrichment workflow."""
    dataset_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset.json'

    logger.info("Loading existing dataset...")
    dataset = load_dataset(dataset_path)

    logger.info(f"Found {len(dataset['events'])} events to enrich")

    # For each event, print the search queries that need to be run
    for i, event in enumerate(dataset['events']):
        ticker = event['ticker']
        date = event['earnings_date']

        logger.info(f"\n{'='*60}")
        logger.info(f"Event {i+1}/{len(dataset['events'])}: {ticker} - {date}")
        logger.info(f"{'='*60}")

        queries = enrich_event_with_transcripts(event)

        for source, query in queries.items():
            logger.info(f"{source}: {query}")

        # Note: Actual web searches need to be performed by Claude Code
        # This script just prepares the queries

    logger.info("\n" + "="*60)
    logger.info("NEXT STEPS:")
    logger.info("Run web searches for each event to find transcript URLs")
    logger.info("Then update the dataset with actual URLs")
    logger.info("="*60)


if __name__ == '__main__':
    main()
