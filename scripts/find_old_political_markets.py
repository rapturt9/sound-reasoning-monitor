#!/usr/bin/env python3
"""
Search deep in pagination to find older political/economic markets from Aug-Nov 2025.
Recent markets (Dec) are mostly sports, but older ones should have more variety.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

import sys
sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import get_markets, parse_iso_timestamp

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def is_sports_market(title):
    """Detect sports markets"""
    sports_terms = [
        'nba', 'nfl', 'mlb', 'nhl', 'soccer', 'basketball', 'football', 'baseball',
        'touchdown', 'points scored', 'wins by', ' vs ', 'player:', 'quarter',
        'd/st', 'yds', 'td', 'rb:', 'wr:', 'qb:', 'te:',
        'jamal', 'nikola', 'baker', 'kirk', 'bijan', 'bucky', 'mike evans',
        'darnell', 'emeka', 'rachaad', 'derrick', 'kevin durant', 'kawhi', 'jaylen'
    ]
    title_lower = title.lower()
    return any(term in title_lower for term in sports_terms)


def search_older_markets():
    """
    Search through settled markets, skipping recent ones to find older political/economic ones.
    """

    logger.info("Searching for non-sports markets from Aug-Nov 2025...")
    logger.info("(Skipping recent Dec markets which are mostly sports)")

    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    nov_end = datetime(2025, 11, 30, 23, 59, 59, tzinfo=timezone.utc)  # Stop at Nov to avoid Dec sports

    good_markets = []
    cursor = None
    total_scanned = 0
    skipped_dec = 0

    # Scan up to 50k markets
    while len(good_markets) < 30 and total_scanned < 50000:
        response = get_markets(status="settled", limit=100, cursor=cursor)
        batch = response.get("markets", [])

        if not batch:
            break

        total_scanned += len(batch)

        for m in batch:
            # Must have result
            if not m.get("result"):
                continue

            # Check date
            close_time = parse_iso_timestamp(m.get("close_time"))
            if not close_time:
                continue

            # Skip December markets (too recent, mostly sports)
            if close_time.month == 12 and close_time.year == 2025:
                skipped_dec += 1
                continue

            # Only Aug-Nov 2025
            if not (aug_start <= close_time <= nov_end):
                continue

            # Skip sports
            title = m.get("title", "")
            if is_sports_market(title):
                continue

            # Found a good one!
            good_markets.append({
                "ticker": m.get("ticker"),
                "title": title,
                "category": m.get("category", ""),
                "close_time": m.get("close_time"),
                "result": m.get("result"),
                "volume": m.get("volume", 0),
                "notional_value": m.get("notional_value", 0),
                "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                "question": "What is the resolution of this market?",
                "answer": m.get("result"),
            })

            logger.info(f"✓ Found: {title[:80]}")

        cursor = response.get("cursor")
        if not cursor:
            break

        if total_scanned % 2000 == 0:
            logger.info(f"  Scanned {total_scanned:,} markets, skipped {skipped_dec} Dec markets, found {len(good_markets)} good ones...")

    logger.info(f"\nTotal scanned: {total_scanned:,}")
    logger.info(f"Skipped Dec 2025: {skipped_dec}")
    logger.info(f"Found Aug-Nov non-sports: {len(good_markets)}")

    # Sort by volume
    good_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    return good_markets


if __name__ == "__main__":
    markets = search_older_markets()

    if markets:
        output_dir = Path(__file__).parent.parent / "kalshi_examples"
        output_path = output_dir / "kalshi_political_markets.json"

        dataset = {
            "metadata": {
                "created": datetime.now(timezone.utc).isoformat(),
                "date_range": "Aug 1 - Nov 30, 2025 (excluding Dec to avoid sports)",
                "description": "Non-sports markets from Aug-Nov 2025",
                "total_markets": len(markets),
            },
            "markets": markets
        }

        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)

        print(f"\nSaved {len(markets)} markets to: {output_path}")

        # Show sample
        print("\nSample markets:")
        for m in markets[:5]:
            print(f"  - {m['title'][:70]} (vol: {m['volume']:,})")
    else:
        print("\nNo non-sports markets found")
