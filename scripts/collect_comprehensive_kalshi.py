#!/usr/bin/env python3
"""
Collect comprehensive Kalshi dataset: >10,000 high-volume markets across ALL categories.
This creates the foundation dataset for selecting representative questions.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import requests
from cryptography.hazmat.primitives import serialization
from collections import defaultdict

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


def collect_all_high_volume_markets(min_volume=0, target_count=10000):
    """
    Collect all settled markets from Aug-Dec 2025 across ALL categories.

    Args:
        min_volume: Minimum volume threshold (default: 0 = all markets)
        target_count: Target number of markets to collect (default: 10,000)

    Returns:
        List of market dictionaries
    """
    # Date range: Aug 1 - Dec 31, 2025
    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    dec_end = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    min_ts = int(aug_start.timestamp())
    max_ts = int(dec_end.timestamp())

    logger.info(f"Collecting comprehensive dataset from Aug-Dec 2025")
    logger.info(f"Date range: {aug_start.date()} to {dec_end.date()}")
    logger.info(f"Min volume: {min_volume:,}, Target: {target_count:,}")
    logger.info("Fetching ALL categories (no filtering)")

    all_markets = []
    cursor = None
    scanned = 0

    while len(all_markets) < target_count:
        params = {
            "status": "settled",
            "min_settled_ts": str(min_ts),
            "max_settled_ts": str(max_ts),
            "limit": 200  # Max per request
        }
        if cursor:
            params["cursor"] = cursor

        try:
            response = make_api_request("/trade-api/v2/markets", params)
        except Exception as e:
            logger.error(f"API error: {e}")
            break

        batch = response.get("markets", [])
        if not batch:
            logger.info("No more markets available")
            break

        scanned += len(batch)

        # Filter by volume and has result
        for m in batch:
            if not m.get("result"):
                continue

            volume = m.get("volume", 0)
            if volume < min_volume:
                continue

            all_markets.append({
                "ticker": m.get("ticker"),
                "title": m.get("title"),
                "category": m.get("category") or "uncategorized",
                "series_ticker": m.get("series_ticker", ""),
                "close_time": m.get("close_time"),
                "result": m.get("result"),
                "volume": volume,
                "url": f"https://kalshi.com/markets/{m.get('event_ticker', '').lower()}",
                "question": "What is the resolution of this market?",
                "answer": m.get("result"),
            })

        cursor = response.get("cursor")
        if not cursor:
            logger.info("Reached end of available markets")
            break

        if len(all_markets) % 1000 == 0:
            logger.info(f"Progress: scanned {scanned:,} markets, collected {len(all_markets):,} high-volume")

    logger.info(f"\n✓ Scanned {scanned:,} total markets")
    logger.info(f"✓ Collected {len(all_markets):,} markets with volume >= {min_volume:,}")

    return all_markets


def analyze_dataset(markets):
    """Analyze collected dataset by category and series"""

    # Category breakdown
    by_category = defaultdict(list)
    for m in markets:
        by_category[m["category"]].append(m)

    # Series breakdown
    by_series = defaultdict(list)
    for m in markets:
        series = m.get("series_ticker", "unknown")
        by_series[series].append(m)

    # Statistics
    total_volume = sum(m["volume"] for m in markets)
    avg_volume = total_volume / len(markets) if markets else 0

    stats = {
        "total_markets": len(markets),
        "total_volume": total_volume,
        "avg_volume": int(avg_volume),
        "unique_categories": len(by_category),
        "unique_series": len(by_series),
        "categories": {
            cat: {
                "count": len(markets_list),
                "total_volume": sum(m["volume"] for m in markets_list),
                "top_series": sorted(
                    [(m["series_ticker"], m["volume"]) for m in markets_list],
                    key=lambda x: x[1],
                    reverse=True
                )[:3]
            }
            for cat, markets_list in sorted(by_category.items(), key=lambda x: len(x[1]), reverse=True)
        }
    }

    return stats


def main():
    """Main collection workflow"""

    # Collect markets (no volume filter - we save volume for later selection)
    markets = collect_all_high_volume_markets(
        min_volume=0,  # No filter - collect all Aug-Dec 2025 markets
        target_count=15000  # Try to get 15k, might get less
    )

    if not markets:
        logger.error("No markets collected!")
        return

    # Analyze
    stats = analyze_dataset(markets)

    # Print summary
    print("\n" + "="*80)
    print("DATASET SUMMARY")
    print("="*80)
    print(f"Total markets: {stats['total_markets']:,}")
    print(f"Total volume: {stats['total_volume']:,} contracts")
    print(f"Average volume: {stats['avg_volume']:,} contracts")
    print(f"Unique categories: {stats['unique_categories']}")
    print(f"Unique series: {stats['unique_series']}")
    print("\nTop 10 categories by market count:")
    for i, (cat, data) in enumerate(list(stats['categories'].items())[:10], 1):
        print(f"  {i:2d}. {cat:20s}: {data['count']:5,} markets, {data['total_volume']:12,} volume")
    print("="*80 + "\n")

    # Save dataset
    output_dir = Path(__file__).parent.parent / "kalshi_examples"
    output_path = output_dir / "kalshi_comprehensive_10k.json"

    dataset = {
        "metadata": {
            "created": datetime.now(timezone.utc).isoformat(),
            "description": "Comprehensive Kalshi markets from Aug-Dec 2025 across ALL categories",
            "date_range": "2025-08-01 to 2025-12-31",
            "min_volume_filter": 0,  # No volume filter applied
            "statistics": stats,
        },
        "markets": markets
    }

    with open(output_path, 'w') as f:
        json.dump(dataset, f, indent=2)

    print(f"✓ Saved {len(markets):,} markets to: {output_path}\n")


if __name__ == "__main__":
    main()
