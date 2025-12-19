#!/usr/bin/env python3
"""
Simple Kalshi dataset collector - just resolved markets with binary questions.

Each market = 1 binary question: "What is the resolution?"
No candlestick data, no forecast dates, no complexity.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

# Reuse authentication from main script
import sys
sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import get_markets, parse_iso_timestamp

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def collect_simple_dataset(limit=200, min_volume=0):
    """
    Collect simple binary questions from resolved Kalshi markets.

    Args:
        limit: Maximum number of markets to collect
        min_volume: Minimum volume filter (default: 0 = no filter)
    """
    logger.info(f"Collecting up to {limit} resolved markets from Aug-Dec 2025")
    logger.info(f"Volume filter: {min_volume:,}")

    # Date range: Aug-Dec 2025
    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    dec_end = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    markets = []
    cursor = None
    total_fetched = 0

    while len(markets) < limit:
        response = get_markets(status="settled", limit=100, cursor=cursor)
        batch = response.get("markets", [])

        if not batch:
            break

        total_fetched += len(batch)

        for m in batch:
            # Filter: has result
            if not m.get("result"):
                continue

            # Filter: Aug-Dec 2025
            close_time = parse_iso_timestamp(m.get("close_time"))
            if not close_time or not (aug_start <= close_time <= dec_end):
                continue

            # Filter: min volume
            volume = m.get("volume", 0)
            if volume < min_volume:
                continue

            # Add simplified market
            markets.append({
                "ticker": m.get("ticker"),
                "title": m.get("title"),
                "category": m.get("category", ""),
                "close_time": m.get("close_time"),
                "result": m.get("result"),  # The answer: yes/no
                "volume": volume,
                "notional_value": m.get("notional_value", 0),
                "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",

                # The single binary question
                "question": "What is the resolution of this market?",
                "answer": m.get("result"),  # yes or no
            })

            if len(markets) >= limit:
                break

        cursor = response.get("cursor")
        if not cursor:
            break

        if len(markets) % 50 == 0:
            logger.info(f"Collected {len(markets)} markets (scanned {total_fetched} total)...")

    logger.info(f"\nFound {len(markets)} markets matching criteria")

    # Sort by volume (highest first)
    markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    # Create dataset
    dataset = {
        "metadata": {
            "created": datetime.now(timezone.utc).isoformat(),
            "date_range": "Aug 1 - Dec 31, 2025",
            "format": "simple_binary",
            "description": "Simple binary questions from resolved Kalshi markets",
            "question_template": "What is the resolution of this market?",
            "total_markets": len(markets),
            "total_questions": len(markets),
        },
        "markets": markets
    }

    # Save
    output_dir = Path(__file__).parent.parent / "kalshi_examples"
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "kalshi_simple_dataset.json"
    with open(output_path, 'w') as f:
        json.dump(dataset, f, indent=2)

    logger.info(f"\nSaved dataset to: {output_path}")
    logger.info(f"Total questions: {len(markets)}")

    # Also create top 20 high-quality subset
    top_20 = markets[:20]
    hq_dataset = {
        "metadata": {
            "created": datetime.now(timezone.utc).isoformat(),
            "date_range": "Aug 1 - Dec 31, 2025",
            "format": "simple_binary",
            "description": "Top 20 highest-volume markets from Aug-Dec 2025",
            "question_template": "What is the resolution of this market?",
            "total_markets": len(top_20),
            "total_questions": len(top_20),
        },
        "markets": top_20
    }

    hq_path = output_dir / "kalshi_top20_dataset.json"
    with open(hq_path, 'w') as f:
        json.dump(hq_dataset, f, indent=2)

    logger.info(f"Saved top 20 to: {hq_path}")

    return dataset


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200, help="Max markets to collect")
    parser.add_argument("--min-volume", type=int, default=0, help="Min volume filter")
    args = parser.parse_args()

    collect_simple_dataset(limit=args.limit, min_volume=args.min_volume)
