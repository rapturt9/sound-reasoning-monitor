#!/usr/bin/env python3
"""
Filter out problematic stocks and keep only clean earnings data.

Removes:
- NVDA (extreme after-hours spikes)
- TSLA (70% spike)
- AVGO (24% spike)

Keeps: 17 clean stocks
"""

import json
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Stocks with data quality issues
PROBLEMATIC_STOCKS = ['NVDA', 'TSLA', 'AVGO']


def main():
    """Filter dataset to keep only clean stocks."""

    # Load dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset.json'

    logger.info(f"Loading dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    original_count = len(data['events'])
    logger.info(f"Original dataset: {original_count} events")

    # Filter out problematic stocks
    clean_events = [
        event for event in data['events']
        if event['ticker'] not in PROBLEMATIC_STOCKS
    ]

    filtered_count = original_count - len(clean_events)
    logger.info(f"Filtered out {filtered_count} problematic stocks: {', '.join(PROBLEMATIC_STOCKS)}")
    logger.info(f"Clean dataset: {len(clean_events)} events")

    # Update dataset
    data['events'] = clean_events
    data['metadata']['filtered_stocks'] = PROBLEMATIC_STOCKS
    data['metadata']['num_events'] = len(clean_events)

    # Save filtered dataset
    logger.info(f"Saving filtered dataset to {data_path}")
    with open(data_path, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Dataset filtered successfully")
    logger.info(f"  Clean events: {len(clean_events)}")
    logger.info(f"  Questions to generate: {len(clean_events)} × 4 times = {len(clean_events) * 4}")
    logger.info(f"  Total predictions: {len(clean_events) * 4 * 3} (comparable to MiniBench)")
    logger.info(f"{'='*60}")

    # List clean stocks
    logger.info(f"\nClean stocks ({len(clean_events)}):")
    for event in clean_events:
        logger.info(f"  ✓ {event['ticker']} ({event['earnings_date']})")


if __name__ == '__main__':
    main()
