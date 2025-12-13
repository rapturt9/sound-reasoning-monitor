#!/usr/bin/env python3
"""
Better approach: Start with series list, filter by category, then get markets.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import requests
from cryptography.hazmat.primitives import serialization

import sys
sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import sign_request

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def make_api_request(path, params=None):
    """Make authenticated API request"""
    api_id = os.getenv("KALSHI_API_ID")
    private_key_str = os.getenv("KALSHI_PRIVATE_KEY")

    private_key = serialization.load_pem_private_key(
        private_key_str.encode(),
        password=None
    )

    params = params or {}
    timestamp = str(int(datetime.now(timezone.utc).timestamp() * 1000))

    # Build query string
    if params:
        query_parts = [f"{k}={v}" for k, v in sorted(params.items())]
        path_with_query = f"{path}?{'&'.join(query_parts)}"
    else:
        path_with_query = path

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


def get_series_by_category(category_keyword):
    """Get all series matching a category keyword"""
    logger.info(f"Fetching series with category: {category_keyword}...")

    all_series = []
    cursor = None

    while True:
        params = {"limit": 200}
        if cursor:
            params["cursor"] = cursor

        try:
            response = make_api_request("/trade-api/v2/series", params)
        except Exception as e:
            logger.error(f"Error fetching series: {e}")
            break

        series_list = response.get("series", [])
        if not series_list:
            break

        # Filter by category
        for s in series_list:
            cat = (s.get("category") or "").lower()
            title = (s.get("title") or "").lower()
            ticker = (s.get("ticker") or "").lower()

            if category_keyword.lower() in cat or category_keyword.lower() in title or category_keyword.lower() in ticker:
                all_series.append(s)

        cursor = response.get("cursor")
        if not cursor:
            break

    logger.info(f"Found {len(all_series)} series matching '{category_keyword}'")
    return all_series


def get_markets_from_series(series_ticker, limit=200):
    """Get settled markets from a series"""
    params = {
        "series_ticker": series_ticker,
        "status": "settled",
        "limit": limit
    }

    try:
        response = make_api_request("/trade-api/v2/markets", params)
        return response.get("markets", [])
    except Exception as e:
        logger.warning(f"Error fetching markets for {series_ticker}: {e}")
        return []


def collect_markets_by_categories(categories, max_series_per_category=10, max_markets=100):
    """
    Collect markets by starting with series categories.

    Args:
        categories: List of category keywords (e.g., ['politics', 'economics'])
        max_series_per_category: Max series to fetch from each category
        max_markets: Maximum total markets to collect
    """
    logger.info(f"\nCollecting markets from categories: {categories}")
    logger.info(f"Max series per category: {max_series_per_category}")
    logger.info(f"Max total markets: {max_markets}\n")

    all_markets = []
    series_used = []

    for category in categories:
        # Get series in this category
        series_list = get_series_by_category(category)

        if not series_list:
            logger.info(f"No series found for category: {category}")
            continue

        # Limit series per category
        series_list = series_list[:max_series_per_category]

        # Get markets from each series
        for series in series_list:
            if len(all_markets) >= max_markets:
                break

            ticker = series.get("ticker")
            title = series.get("title", "")

            logger.info(f"  Fetching markets from: {ticker} - {title[:50]}...")

            markets = get_markets_from_series(ticker)

            # Add markets with result
            for m in markets:
                if not m.get("result"):
                    continue

                all_markets.append({
                    "ticker": m.get("ticker"),
                    "series": ticker,
                    "series_title": title,
                    "title": m.get("title"),
                    "category": category,
                    "close_time": m.get("close_time"),
                    "result": m.get("result"),
                    "volume": m.get("volume", 0),
                    "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                    "question": "What is the resolution of this market?",
                    "answer": m.get("result"),
                })

            if markets:
                logger.info(f"    Found {len([m for m in markets if m.get('result')])} settled markets")
                series_used.append(ticker)

            if len(all_markets) >= max_markets:
                break

    logger.info(f"\n✓ Collected {len(all_markets)} markets from {len(series_used)} series")

    # Sort by volume
    all_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)

    return all_markets


if __name__ == "__main__":
    # Categories to search for
    categories = [
        'politics',
        'election',
        'economics',
        'climate',
        'international',
    ]

    markets = collect_markets_by_categories(
        categories=categories,
        max_series_per_category=15,
        max_markets=100
    )

    if markets:
        output_dir = Path(__file__).parent.parent / "kalshi_examples"
        output_path = output_dir / "kalshi_political_markets.json"

        dataset = {
            "metadata": {
                "created": datetime.now(timezone.utc).isoformat(),
                "description": "Political/economic markets collected by series category",
                "categories": categories,
                "total_markets": len(markets),
            },
            "markets": markets
        }

        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)

        print(f"\n{'='*80}")
        print(f"✓ Saved {len(markets)} markets to: {output_path}")
        print(f"{'='*80}\n")

        # Show top 20
        print("Top 20 by volume:\n")
        for i, m in enumerate(markets[:20], 1):
            print(f"{i:2d}. [{m['category']:12s}] {m['title'][:55]} (vol: {m['volume']:,})")
    else:
        print("\nNo markets found")
