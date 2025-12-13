#!/usr/bin/env python3
"""
Collect settled markets from political/economic series.
Uses series_ticker filter to get specific series.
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


# High-value political series (from the ones we saw)
POLITICAL_SERIES = [
    'CHINAUSGDP',          # China overtakes US GDP
    'KXTRUMPOUT',          # Trump Out As President
    'KXNEXTSPEAKER',       # Next House speaker
    'KXCABCHANGE',         # Trump Cabinet leaving
    'KXLEAVEPOWELLGOV',    # Jerome Powell leave as Fed governor
    'KXAPRPOTUS',          # President RCP approval rating
    'KXWICOURT',           # WI Supreme Court
    'KXFRENCHPRES',        # French presidential election
    'HMONTHRANGE',         # Monthly Temperature (climate)
    'SENATETN',            # Tennessee Senate race
    'HOUSEMI4',            # House MI 4
]


def get_markets_for_series(series_ticker, status="settled"):
    """Get all markets for a specific series"""
    import requests
    from cryptography.hazmat.primitives import serialization

    api_id = os.getenv("KALSHI_API_ID")
    private_key_str = os.getenv("KALSHI_PRIVATE_KEY")

    private_key = serialization.load_pem_private_key(
        private_key_str.encode(),
        password=None
    )

    from collect_kalshi_dataset import sign_request

    params = {
        "series_ticker": series_ticker,
        "status": status,
        "limit": 200
    }

    timestamp = str(int(datetime.now(timezone.utc).timestamp() * 1000))
    path = "/trade-api/v2/markets"

    query_parts = [f"{k}={v}" for k, v in sorted(params.items())]
    path_with_query = f"{path}?{'&'.join(query_parts)}"

    signature = sign_request(private_key, timestamp, "GET", path_with_query)

    headers = {
        "KALSHI-ACCESS-KEY": api_id,
        "KALSHI-ACCESS-SIGNATURE": signature,
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
    }

    url = f"https://api.elections.kalshi.com{path}"
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


def collect_political_markets():
    """Collect markets from political series"""

    logger.info(f"Collecting markets from {len(POLITICAL_SERIES)} political series...")

    all_markets = []

    for series_ticker in POLITICAL_SERIES:
        try:
            logger.info(f"Fetching: {series_ticker}...")
            response = get_markets_for_series(series_ticker)

            markets = response.get("markets", [])

            for m in markets:
                if not m.get("result"):
                    continue

                all_markets.append({
                    "ticker": m.get("ticker"),
                    "series": series_ticker,
                    "title": m.get("title"),
                    "category": m.get("category", ""),
                    "close_time": m.get("close_time"),
                    "result": m.get("result"),
                    "volume": m.get("volume", 0),
                    "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                    "question": "What is the resolution of this market?",
                    "answer": m.get("result"),
                })

            logger.info(f"  Found {len(markets)} markets ({len([m for m in markets if m.get('result')])} settled)")

        except Exception as e:
            logger.warning(f"  Error fetching {series_ticker}: {e}")

    logger.info(f"\nTotal political markets collected: {len(all_markets)}")

    # Sort by volume
    all_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    return all_markets


if __name__ == "__main__":
    markets = collect_political_markets()

    if markets:
        output_dir = Path(__file__).parent.parent / "kalshi_examples"
        output_path = output_dir / "kalshi_political_markets.json"

        dataset = {
            "metadata": {
                "created": datetime.now(timezone.utc).isoformat(),
                "description": "Settled markets from political/economic series",
                "total_markets": len(markets),
                "series_count": len(POLITICAL_SERIES),
            },
            "markets": markets
        }

        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)

        print(f"\nSaved {len(markets)} markets to: {output_path}")

        # Show top 20
        print("\nTop 20 by volume:")
        for i, m in enumerate(markets[:20], 1):
            print(f"{i:2d}. [{m['series']:15s}] {m['title'][:50]} (vol: {m['volume']:,})")
    else:
        print("\nNo political markets found")
