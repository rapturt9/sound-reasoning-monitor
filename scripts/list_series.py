#!/usr/bin/env python3
"""List available Kalshi series to find political/economic ones"""

import os
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from collect_kalshi_dataset import sign_request

load_dotenv()

def get_series(limit=100, cursor=None):
    """Fetch series list"""
    api_id = os.getenv("KALSHI_API_ID")
    private_key_str = os.getenv("KALSHI_PRIVATE_KEY")

    private_key = serialization.load_pem_private_key(
        private_key_str.encode(),
        password=None
    )

    params = {"limit": limit}
    if cursor:
        params["cursor"] = cursor

    timestamp = str(int(datetime.now(timezone.utc).timestamp() * 1000))
    path = "/trade-api/v2/series"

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


def list_all_series():
    """List all series and identify political/economic ones"""

    political_keywords = [
        'election', 'president', 'congress', 'senate', 'house',
        'cabinet', 'nomination', 'supreme', 'court', 'policy',
        'fed', 'federal', 'inflation', 'gdp', 'economy', 'jobs',
        'china', 'russia', 'ukraine', 'war', 'climate'
    ]

    all_series = []
    cursor = None

    while True:
        try:
            response = get_series(limit=100, cursor=cursor)
        except Exception as e:
            print(f"Error: {e}")
            break

        series_list = response.get("series", [])
        if not series_list:
            break

        all_series.extend(series_list)

        cursor = response.get("cursor")
        if not cursor:
            break

    print(f"\nTotal series found: {len(all_series)}\n")

    # Find political/economic ones
    political_series = []
    for s in all_series:
        ticker = s.get("ticker", "")
        title = (s.get("title") or "").lower()
        category = (s.get("category") or "").lower()

        is_political = any(kw in title or kw in category or kw in ticker.lower()
                          for kw in political_keywords)

        if is_political:
            political_series.append(s)

    print(f"Political/Economic series: {len(political_series)}\n")

    for s in political_series[:30]:  # Show first 30
        print(f"  {s.get('ticker')}: {s.get('title')}")

    return political_series


if __name__ == "__main__":
    political = list_all_series()
