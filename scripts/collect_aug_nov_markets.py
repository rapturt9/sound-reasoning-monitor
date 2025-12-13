#!/usr/bin/env python3
"""
Collect markets settled in Aug-Nov 2025 using time filters.
This should avoid the sports-heavy December period.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

import sys
sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import sign_request, fetch_with_retry

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_markets_by_settlement_date(
    min_settled_ts: str,
    max_settled_ts: str,
    limit: int = 100,
    cursor: str = None
) -> dict:
    """Fetch markets with settlement date filter"""
    import requests
    from cryptography.hazmat.primitives import serialization

    api_id = os.getenv("KALSHI_API_ID")
    private_key_str = os.getenv("KALSHI_PRIVATE_KEY")

    # Load private key
    private_key = serialization.load_pem_private_key(
        private_key_str.encode(),
        password=None
    )

    # Build query params
    params = {
        "status": "settled",
        "min_settled_ts": min_settled_ts,
        "max_settled_ts": max_settled_ts,
        "limit": limit
    }
    if cursor:
        params["cursor"] = cursor

    # Sign request
    timestamp = str(int(datetime.now(timezone.utc).timestamp() * 1000))
    path = "/trade-api/v2/markets"

    # Build query string
    query_parts = [f"{k}={v}" for k, v in sorted(params.items())]
    path_with_query = f"{path}?{'&'.join(query_parts)}"

    signature = sign_request(private_key, timestamp, "GET", path_with_query)

    # Make request
    headers = {
        "KALSHI-ACCESS-KEY": api_id,
        "KALSHI-ACCESS-SIGNATURE": signature,
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
    }

    url = f"https://api.elections.kalshi.com{path}"
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


def collect_aug_nov_markets(limit=100):
    """Collect markets settled in Aug-Nov 2025"""

    # Time range: Aug 1 - Nov 30, 2025
    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    nov_end = datetime(2025, 11, 30, 23, 59, 59, tzinfo=timezone.utc)

    min_ts = int(aug_start.timestamp())
    max_ts = int(nov_end.timestamp())

    logger.info(f"Fetching markets settled Aug 1 - Nov 30, 2025")
    logger.info(f"Timestamp range: {min_ts} - {max_ts}")

    markets = []
    cursor = None

    while len(markets) < limit:
        try:
            response = get_markets_by_settlement_date(
                min_settled_ts=str(min_ts),
                max_settled_ts=str(max_ts),
                limit=100,
                cursor=cursor
            )
        except Exception as e:
            logger.error(f"API error: {e}")
            break

        batch = response.get("markets", [])
        if not batch:
            break

        for m in batch:
            if not m.get("result"):
                continue

            markets.append({
                "ticker": m.get("ticker"),
                "title": m.get("title"),
                "category": m.get("category", ""),
                "close_time": m.get("close_time"),
                "result": m.get("result"),
                "volume": m.get("volume", 0),
                "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                "question": "What is the resolution of this market?",
                "answer": m.get("result"),
            })

            if len(markets) >= limit:
                break

        cursor = response.get("cursor")
        if not cursor:
            break

        logger.info(f"Collected {len(markets)} markets...")

    logger.info(f"\nFound {len(markets)} markets from Aug-Nov 2025")

    # Sort by volume
    markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    return markets


if __name__ == "__main__":
    markets = collect_aug_nov_markets(limit=100)

    if markets:
        output_dir = Path(__file__).parent.parent / "kalshi_examples"
        output_path = output_dir / "kalshi_aug_nov_markets.json"

        dataset = {
            "metadata": {
                "created": datetime.now(timezone.utc).isoformat(),
                "date_range": "Aug 1 - Nov 30, 2025",
                "description": "Markets settled in Aug-Nov 2025 (before Dec sports surge)",
                "total_markets": len(markets),
            },
            "markets": markets
        }

        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)

        print(f"\nSaved {len(markets)} markets to: {output_path}")

        # Show top 20
        print("\nTop 20 by volume:")
        for i, m in enumerate(markets[:20], 1):
            print(f"{i:2d}. {m['title'][:70]} (vol: {m['volume']:,})")
    else:
        print("\nNo markets found")
