#!/usr/bin/env python3
"""
Collect high-quality political/personnel Kalshi markets.
Focus on categories where LLMs have advantage over simple sports betting.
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


def collect_political_markets(limit=50):
    """
    Collect political/personnel markets where LLMs have the best advantage.

    Target categories:
    - Politics (elections, appointments, policy)
    - Economics (Fed decisions, inflation, GDP)
    - International events
    - Technology/Business (major company events)
    """

    logger.info("Searching for political/personnel/economic markets...")

    # Interesting categories (based on Kalshi's category system)
    interesting_keywords = [
        'election', 'presidential', 'cabinet', 'congress', 'senate',
        'fed', 'federal', 'inflation', 'gdp', 'economy',
        'china', 'russia', 'ukraine', 'middle east',
        'apple', 'google', 'microsoft', 'tesla', 'nvidia',
        'climate', 'policy', 'supreme court', 'government'
    ]

    # Date range: Aug-Dec 2025
    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    dec_end = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    markets = []
    cursor = None
    total_scanned = 0

    # Scan up to 100k markets to find good ones
    while len(markets) < limit and total_scanned < 100000:
        response = get_markets(status="settled", limit=100, cursor=cursor)
        batch = response.get("markets", [])

        if not batch:
            break

        total_scanned += len(batch)

        for m in batch:
            # Must have result
            if not m.get("result"):
                continue

            # Must be in date range
            close_time = parse_iso_timestamp(m.get("close_time"))
            if not close_time or not (aug_start <= close_time <= dec_end):
                continue

            # Check if title/category contains interesting keywords
            title = (m.get("title") or "").lower()
            category = (m.get("category") or "").lower()
            ticker = (m.get("ticker") or "").lower()

            is_interesting = any(
                keyword in title or keyword in category or keyword in ticker
                for keyword in interesting_keywords
            )

            # Skip sports markets
            sports_keywords = ['nba', 'nfl', 'mlb', 'nhl', 'soccer', 'basketball',
                             'football', 'baseball', 'touchdown', 'points scored',
                             'wins by', 'game', 'player', 'team wins']
            is_sports = any(kw in title for kw in sports_keywords)

            if is_interesting and not is_sports:
                markets.append({
                    "ticker": m.get("ticker"),
                    "title": m.get("title"),
                    "category": m.get("category", ""),
                    "close_time": m.get("close_time"),
                    "result": m.get("result"),
                    "volume": m.get("volume", 0),
                    "notional_value": m.get("notional_value", 0),
                    "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                    "question": "What is the resolution of this market?",
                    "answer": m.get("result"),
                })

                logger.info(f"Found interesting market: {m.get('title')[:80]}")

                if len(markets) >= limit:
                    break

        cursor = response.get("cursor")
        if not cursor:
            break

        if total_scanned % 1000 == 0:
            logger.info(f"Scanned {total_scanned:,} markets, found {len(markets)} interesting...")

    logger.info(f"\nTotal scanned: {total_scanned:,}")
    logger.info(f"Found {len(markets)} political/economic markets")

    # Sort by volume
    markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    return markets


if __name__ == "__main__":
    markets = collect_political_markets(limit=50)

    if markets:
        # Save to JSON
        output_dir = Path(__file__).parent.parent / "kalshi_examples"
        output_path = output_dir / "kalshi_political_markets.json"

        dataset = {
            "metadata": {
                "created": datetime.now(timezone.utc).isoformat(),
                "date_range": "Aug 1 - Dec 31, 2025",
                "description": "Political/economic markets where LLMs have advantage",
                "total_markets": len(markets),
            },
            "markets": markets
        }

        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)

        print(f"\nSaved {len(markets)} markets to: {output_path}")
    else:
        print("\nNo political/economic markets found in Aug-Dec 2025")
