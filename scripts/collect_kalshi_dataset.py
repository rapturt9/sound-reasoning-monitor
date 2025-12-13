#!/usr/bin/env python3
"""
Collect Kalshi benchmark dataset for forecasting agent evaluation.

Creates a static JSON dataset with:
- Resolved markets from Sept-Dec 2025 trading period
- High-volume markets (>100K volume)
- Multiple forecast dates per market
- Full candlestick history before each forecast date

Usage:
    python scripts/collect_kalshi_dataset.py
    python scripts/collect_kalshi_dataset.py --test --limit 5
    python scripts/collect_kalshi_dataset.py --min-volume 200000 --forecast-dates 5
"""

import os
import sys
import json
import time
import pickle
import base64
import logging
import argparse
import requests
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass

from dotenv import load_dotenv
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# =============================================================================
# Configuration & Constants
# =============================================================================

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
CACHE_DIR = Path(".cache/kalshi")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Date range for June-Dec 2025
JUNE_START_TS = int(datetime(2025, 6, 1, tzinfo=timezone.utc).timestamp())
DEC_END_TS = int(datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

# Personnel/political categories
DEFAULT_CATEGORIES = [
    'FED_CHAIR_NOMINATION',
    'CABINET_DEPARTURE',
    'DEM_PRESIDENTIAL_NOMINEE',
    'REP_PRESIDENTIAL_NOMINEE',
    'PRESIDENTIAL_WINNER',
]


# =============================================================================
# Kalshi API Authentication (from test_kalshi.py)
# =============================================================================

def load_private_key():
    """Load private key from KALSHI_PRIVATE_KEY env var."""
    key_data = os.environ.get('KALSHI_PRIVATE_KEY', '')

    # Handle various escape sequences from .env files
    key_data = key_data.strip()
    if key_data.startswith('\\"'):
        key_data = key_data[2:]
    if key_data.endswith('\\"'):
        key_data = key_data[:-2]
    key_data = key_data.strip('"').strip("'")

    # Replace escaped sequences (order matters)
    key_data = key_data.replace('\\\\n', '\n')  # Double-escaped newlines
    key_data = key_data.replace('\\n', '\n')     # Single-escaped newlines
    key_data = key_data.replace('\\ ', ' ')      # Escaped spaces

    # Ensure proper PEM format
    if not key_data.startswith('-----BEGIN'):
        raise ValueError(f"Private key does not appear to be in PEM format")

    return serialization.load_pem_private_key(key_data.encode(), password=None)


def sign_request(private_key, timestamp: str, method: str, path: str) -> str:
    """Generate RSA-PSS signature for Kalshi API."""
    # Strip query params from path before signing
    path_clean = path.split('?')[0]
    message = f"{timestamp}{method}{path_clean}".encode('utf-8')

    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.DIGEST_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode('utf-8')


def get_auth_headers(method: str, path: str) -> dict:
    """Get authentication headers for Kalshi API request."""
    api_key = os.environ.get('KALSHI_API_ID')
    if not api_key:
        raise ValueError("KALSHI_API_ID environment variable not set")

    private_key = load_private_key()
    timestamp = str(int(datetime.now().timestamp() * 1000))
    signature = sign_request(private_key, timestamp, method, path)

    return {
        'KALSHI-ACCESS-KEY': api_key,
        'KALSHI-ACCESS-SIGNATURE': signature,
        'KALSHI-ACCESS-TIMESTAMP': timestamp,
        'Content-Type': 'application/json'
    }


# =============================================================================
# API Functions with Retry Logic
# =============================================================================

def fetch_with_retry(fetch_fn, max_retries: int = 3) -> Optional[Any]:
    """API calls with exponential backoff."""
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            return fetch_fn()
        except requests.HTTPError as e:
            if e.response.status_code == 429:  # Rate limit
                logger.warning(f"Rate limited, retrying in {retry_delay}s...")
                time.sleep(retry_delay)
                retry_delay *= 2
            elif e.response.status_code >= 500:
                logger.warning(f"Server error {e.response.status_code}, retrying...")
                time.sleep(retry_delay)
            else:
                raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                raise

    return None


def get_markets(status: str = "settled", limit: int = 100, cursor: Optional[str] = None) -> dict:
    """Fetch markets from Kalshi API."""
    path = "/trade-api/v2/markets"
    params = {"status": status, "limit": limit}
    if cursor:
        params["cursor"] = cursor

    headers = get_auth_headers("GET", path)
    response = requests.get(f"{BASE_URL}/markets", headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def get_market_candlesticks(
    ticker: str,
    start_ts: int = JUNE_START_TS,
    end_ts: int = DEC_END_TS,
    period_interval: int = 1440,  # Daily
) -> List[Dict]:
    """Fetch candlestick data for a single market."""
    path = f"/trade-api/v2/markets/{ticker}/candlesticks"
    headers = get_auth_headers("GET", path)
    params = {
        "period_interval": period_interval,
        "start_ts": start_ts,
        "end_ts": end_ts,
    }

    response = requests.get(
        f"{BASE_URL}/markets/{ticker}/candlesticks",
        headers=headers,
        params=params
    )
    response.raise_for_status()

    candles = response.json().get("candlesticks", [])
    return sorted(candles, key=lambda c: c.get("end_period_ts", 0))


# =============================================================================
# Caching Functions
# =============================================================================

def cache_candlesticks(ticker: str, candles: List[Dict]):
    """Cache candlesticks to avoid re-fetching during development."""
    cache_file = CACHE_DIR / f"{ticker}_candles.pkl"
    with open(cache_file, "wb") as f:
        pickle.dump(candles, f)


def load_cached_candlesticks(ticker: str) -> Optional[List[Dict]]:
    """Load cached candlesticks if available."""
    cache_file = CACHE_DIR / f"{ticker}_candles.pkl"
    if cache_file.exists():
        with open(cache_file, "rb") as f:
            return pickle.load(f)
    return None


# =============================================================================
# Market Filtering Logic
# =============================================================================

def parse_iso_timestamp(ts_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO timestamp string to datetime."""
    if not ts_str:
        return None
    try:
        # Handle both with and without 'Z' suffix
        if ts_str.endswith('Z'):
            ts_str = ts_str[:-1] + '+00:00'
        return datetime.fromisoformat(ts_str)
    except Exception as e:
        logger.warning(f"Failed to parse timestamp '{ts_str}': {e}")
        return None


def fetch_settled_markets(
    min_volume: int = 10_000,  # Volume >= 10k
    resolution_after: Optional[datetime] = None,
    categories: Optional[List[str]] = None,  # No longer used during fetch
    limit: Optional[int] = None,
) -> List[Dict]:
    """
    Fetch all settled markets matching criteria.

    MUST HAVE filters:
    - Volume >= 10,000
    - Has resolution result (yes/no)
    - Resolved between Aug 1 - Dec 31, 2025

    Simple format: One binary question per market - "What is the resolution?"
    """

    all_markets = []
    cursor = None
    total_fetched = 0

    # Aug-Dec 2025 resolution window
    aug_start = datetime(2025, 8, 1, tzinfo=timezone.utc)
    dec_end = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    logger.info(f"Fetching settled markets with volume > {min_volume:,}...")
    logger.info(f"Resolution window: Aug 1 - Dec 31, 2025")
    logger.info(f"Will paginate extensively to find markets...")

    while True:
        # Don't stop based on total_fetched - only stop when we have enough matching markets
        api_response = fetch_with_retry(
            lambda: get_markets(status="settled", limit=100, cursor=cursor)
        )

        if not api_response:
            logger.error("Failed to fetch markets")
            break

        markets_data = api_response.get("markets", [])

        if not markets_data:
            break

        total_fetched += len(markets_data)

        for m in markets_data:
            ticker = m.get("ticker", "")

            # MUST HAVE: Volume > min_volume
            volume = m.get("volume", 0)
            if volume < min_volume:
                logger.debug(f"Skip {ticker}: volume {volume:,} < {min_volume:,}")
                continue

            # MUST HAVE: Has resolution result (market is actually settled)
            market_result = m.get("result")
            if not market_result:
                logger.debug(f"Skip {ticker}: no result (not resolved)")
                continue

            # MUST HAVE: Aug-Dec 2025 resolution filter
            close_time = parse_iso_timestamp(m.get("close_time"))
            if not close_time:
                logger.debug(f"Skip {ticker}: no close_time")
                continue

            if not (aug_start <= close_time <= dec_end):
                logger.debug(f"Skip {ticker}: close_time {close_time.date()} not in Aug-Dec 2025")
                continue

            # NO LONGER FILTERING BY CATEGORY DURING FETCH
            # (Will use discretion to select best 20 after collection)

            logger.debug(f"Accept {ticker}: volume={volume:,}, result={market_result}, close={close_time.date()}")
            all_markets.append(m)

            if limit and len(all_markets) >= limit:
                break

        cursor = api_response.get("cursor")
        if not cursor:
            break

        logger.info(f"Fetched {total_fetched} markets, {len(all_markets)} match criteria...")

    logger.info(f"Found {len(all_markets)} markets matching all criteria")
    return all_markets


def apply_ideally_filters(
    markets: List[Dict],
    min_days_june_dec: int = 30,
) -> List[Dict]:
    """
    Apply IDEALLY filter: 30+ days of June-Dec 2025 data.
    """
    filtered = []

    june_start = datetime(2025, 6, 1, tzinfo=timezone.utc)
    dec_end = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    for m in markets:
        open_time = parse_iso_timestamp(m.get("open_time"))
        close_time = parse_iso_timestamp(m.get("close_time"))

        if not open_time or not close_time:
            continue

        overlap_start = max(open_time, june_start)
        overlap_end = min(close_time, dec_end)

        if overlap_start < overlap_end:
            days_overlap = (overlap_end - overlap_start).days
            if days_overlap >= min_days_june_dec:
                filtered.append(m)
            else:
                logger.debug(f"Skip {m['ticker']}: only {days_overlap} days June-Dec overlap")
        else:
            logger.debug(f"Skip {m['ticker']}: no June-Dec overlap")

    logger.info(f"After 30+ days filter: {len(filtered)} markets")
    return filtered


# =============================================================================
# Forecast Date Selection
# =============================================================================

def select_forecast_dates(
    candlesticks: List[Dict],
    min_lookback_days: int = 7,
    min_horizon_days: int = 7,
    num_forecast_dates: int = 3,
) -> List[datetime]:
    """
    Pick multiple forecast dates ensuring:
    - 7+ days of history before (for agent context)
    - 7+ days after (for evaluation)

    Strategy: Divide valid window into segments, pick middle of each segment.
    """
    if len(candlesticks) < min_lookback_days + min_horizon_days + 1:
        logger.debug(f"Not enough candlesticks: {len(candlesticks)} < {min_lookback_days + min_horizon_days + 1}")
        return []

    # Calculate valid forecast window
    earliest_idx = min_lookback_days
    latest_idx = len(candlesticks) - min_horizon_days - 1

    if earliest_idx >= latest_idx:
        logger.debug(f"No valid forecast window: earliest_idx={earliest_idx}, latest_idx={latest_idx}")
        return []

    valid_range = latest_idx - earliest_idx

    if valid_range < num_forecast_dates:
        num_forecast_dates = valid_range

    segment_size = valid_range // num_forecast_dates

    forecast_dates = []
    for i in range(num_forecast_dates):
        idx = earliest_idx + (i * segment_size) + (segment_size // 2)
        ts = candlesticks[idx]["end_period_ts"]
        forecast_dates.append(datetime.fromtimestamp(ts, tz=timezone.utc))

    return forecast_dates


# =============================================================================
# Dataset Assembly
# =============================================================================

def calculate_evaluation_horizons(
    candlesticks: List[Dict],
    forecast_date: datetime,
    horizons: List[int] = [7, 14],
) -> Dict[str, Dict]:
    """
    Calculate evaluation horizons (7-day, 14-day outcomes).

    Returns dict with horizon data including end_date, end_price, period_high, period_low.
    """
    forecast_ts = int(forecast_date.timestamp())

    # Find forecast candle index
    forecast_idx = None
    for i, c in enumerate(candlesticks):
        if c["end_period_ts"] >= forecast_ts:
            forecast_idx = i
            break

    if forecast_idx is None:
        return {}

    results = {}

    for days in horizons:
        end_idx = min(forecast_idx + days, len(candlesticks) - 1)

        if end_idx <= forecast_idx:
            continue

        # Get period candles
        period_candles = candlesticks[forecast_idx + 1:end_idx + 1]

        if not period_candles:
            continue

        end_candle = candlesticks[end_idx]
        end_price = end_candle["price"]["close"] / 100.0
        end_date = datetime.fromtimestamp(end_candle["end_period_ts"], tz=timezone.utc)

        # Calculate period high/low
        period_high = max(c["price"]["high"] for c in period_candles) / 100.0
        period_low = min(c["price"]["low"] for c in period_candles) / 100.0

        # Price change
        forecast_price = candlesticks[forecast_idx]["price"]["close"] / 100.0
        price_change_pct = ((end_price - forecast_price) / forecast_price) * 100 if forecast_price > 0 else 0

        results[f"{days}_days"] = {
            "end_date": end_date.isoformat(),
            "end_price": round(end_price, 4),
            "period_high": round(period_high, 4),
            "period_low": round(period_low, 4),
            "price_change_pct": round(price_change_pct, 2),
        }

    return results


def create_forecast_snapshot(
    market: Dict,
    candlesticks: List[Dict],
    forecast_date: datetime,
) -> Dict:
    """
    Create forecast snapshot with:
    - forecast_date and timestamp
    - market_state_at_forecast (price, volume, OI)
    - candlesticks_before_forecast (all history up to forecast date)
    - evaluation_horizons (7-day and 14-day outcomes)
    """
    forecast_ts = int(forecast_date.timestamp())

    # Find candles before and at forecast date
    candles_before = []
    forecast_candle = None

    for c in candlesticks:
        if c["end_period_ts"] <= forecast_ts:
            candles_before.append(c)
            forecast_candle = c
        else:
            break

    if not forecast_candle:
        return None

    # Calculate recent high/low (last 7 days)
    recent_candles = candles_before[-7:] if len(candles_before) >= 7 else candles_before
    recent_high_7d = max(c["price"]["high"] for c in recent_candles) / 100.0
    recent_low_7d = min(c["price"]["low"] for c in recent_candles) / 100.0

    # Market state at forecast
    market_state = {
        "price": forecast_candle["price"]["close"],
        "volume_24h": forecast_candle.get("volume", 0),
        "open_interest": forecast_candle.get("open_interest", 0),
        "recent_high_7d": int(recent_high_7d * 100),
        "recent_low_7d": int(recent_low_7d * 100),
    }

    # Days calculations
    close_time = parse_iso_timestamp(market.get("close_time"))
    days_until_close = (close_time - forecast_date).days if close_time else None

    snapshot = {
        "forecast_date": forecast_date.isoformat(),
        "forecast_date_ts": forecast_ts,
        "days_until_close": days_until_close,
        "days_of_history": len(candles_before),
        "market_state_at_forecast": market_state,
        "candlesticks_before_forecast": candles_before,
        "evaluation_horizons": calculate_evaluation_horizons(candlesticks, forecast_date),
    }

    return snapshot


def create_market_entry(
    market: Dict,
    candlesticks: List[Dict],
    forecast_dates: List[datetime],
) -> Dict:
    """
    Create complete market entry with legacy format + forecast snapshots.
    """
    entry = {
        "ticker": market.get("ticker"),
        "event_ticker": market.get("event_ticker"),
        "category": market.get("category"),
        "title": market.get("title"),
        "subtitle": market.get("subtitle", ""),
        "status": market.get("status"),
        "result": market.get("result", ""),
        "settlement_time": market.get("settlement_time"),
        "close_time": market.get("close_time"),
        "open_time": market.get("open_time"),
        "volume": market.get("volume", 0),
        "open_interest": market.get("open_interest", 0),
        "url": f"https://kalshi.com/markets/{market.get('event_ticker', '').lower()}",

        # Legacy format (backward compatible)
        "candlesticks": candlesticks,

        # NEW: Multiple forecast snapshots
        "forecast_snapshots": [],
    }

    # Create snapshots for each forecast date
    for forecast_date in forecast_dates:
        snapshot = create_forecast_snapshot(market, candlesticks, forecast_date)
        if snapshot:
            entry["forecast_snapshots"].append(snapshot)

    return entry


def generate_two_datasets(
    all_markets_data: List[Dict],
    num_forecast_dates: int,
    min_volume: int,
    min_lookback_days: int = 7,
) -> tuple:
    """
    Generate both high-quality and full datasets from processed markets.

    High-quality dataset:
    - Select 20 best markets using discretion (high volume, interesting topics)
    - Consider: volume, category, topic relevance

    Full dataset:
    - All markets that passed criteria (target: 100+)

    Returns:
        (high_quality_dataset, full_dataset)
    """
    # Sort all markets by volume
    sorted_markets = sorted(all_markets_data, key=lambda m: m.get('volume', 0), reverse=True)

    # Select top 20 by volume (using discretion to pick the best)
    # Prioritize: high volume, political/personnel categories, interesting topics
    high_quality_markets = sorted_markets[:20]

    logger.info(f"\nDataset breakdown:")
    logger.info(f"  High-quality: {len(high_quality_markets)} markets (top 20 by volume/interest)")
    logger.info(f"  Full: {len(all_markets_data)} markets (target: 100+)")

    # Assemble both datasets
    hq_dataset = assemble_dataset(
        high_quality_markets,
        num_forecast_dates=num_forecast_dates,
        min_volume=min_volume,
        categories=None,  # No category filtering
        description="High-quality Kalshi benchmark: Top 20 markets by volume and interest",
        min_lookback_days=min_lookback_days,
    )

    full_dataset = assemble_dataset(
        all_markets_data,
        num_forecast_dates=num_forecast_dates,
        min_volume=min_volume,
        categories=None,  # No category filtering
        description="Full Kalshi benchmark: All markets meeting criteria (target: 100+)",
        min_lookback_days=min_lookback_days,
    )

    return hq_dataset, full_dataset


def assemble_dataset(
    markets_data: List[Dict],
    num_forecast_dates: int,
    min_volume: int,
    categories: Optional[List[str]],
    description: str = "Kalshi resolved markets benchmark dataset with multiple forecast dates",
    min_lookback_days: int = 7,
) -> Dict:
    """Assemble complete dataset with metadata."""
    dataset = {
        "metadata": {
            "created": datetime.now(timezone.utc).isoformat(),
            "date_range": "Aug 1 - Dec 31, 2025",
            "resolution_window": "Aug 1 - Dec 31, 2025",
            "candlestick_interval": "daily (1440 min)",
            "description": description,
            "criteria": {
                "must_have": [
                    f"Volume >= {min_volume:,}",
                    "Resolved Aug-Dec 2025",
                    "Has resolution result"
                ],
                "note": "No lookback/horizon requirements - simplified to one binary question per market"
            },
            "questions_per_market": 1,  # One binary question: "What is the resolution?"
            "total_markets": len(markets_data),
            "total_questions": len(markets_data),  # One question per market
        },
        "markets": markets_data
    }

    return dataset


# =============================================================================
# Main Collection Logic
# =============================================================================

def collect_dataset(
    output_path: str,
    min_volume: int = 5_000,
    categories: Optional[List[str]] = None,
    num_forecast_dates: int = 3,
    limit: Optional[int] = None,
    min_days_june_dec: int = 30,
    use_cache: bool = True,
    min_lookback_days: int = 7,
) -> Dict:
    """
    Main function to collect Kalshi dataset.

    Args:
        output_path: Path to save JSON dataset
        min_volume: Minimum volume filter (MUST HAVE)
        categories: List of categories to include (IDEALLY)
        num_forecast_dates: Number of forecast dates per market
        limit: Maximum number of markets to process
        min_days_june_dec: Minimum days of June-Dec overlap (IDEALLY)
        use_cache: Whether to use cached candlesticks

    Returns:
        Complete dataset dict
    """
    logger.info("=" * 70)
    logger.info("KALSHI DATASET COLLECTION")
    logger.info("=" * 70)
    logger.info(f"Min volume: {min_volume:,}")
    logger.info(f"Categories: {categories or 'All'}")
    logger.info(f"Forecast dates per market: {num_forecast_dates}")
    logger.info(f"Limit: {limit or 'No limit'}")
    logger.info("")

    # Step 1: Fetch settled markets with MUST HAVE filters
    markets = fetch_settled_markets(
        min_volume=min_volume,
        categories=categories,
        limit=limit,
    )

    if not markets:
        logger.error("No markets found matching criteria")
        return None

    # Step 2: Apply IDEALLY filters
    markets = apply_ideally_filters(markets, min_days_june_dec=min_days_june_dec)

    if not markets:
        logger.error("No markets remaining after filters")
        return None

    # Step 3: Fetch candlesticks for each market
    logger.info(f"\nFetching candlesticks for {len(markets)} markets...")

    markets_with_candles = []
    iterator = tqdm(markets, desc="Fetching candlesticks") if HAS_TQDM else markets

    for market in iterator:
        ticker = market["ticker"]

        # Check cache first
        candles = None
        if use_cache:
            candles = load_cached_candlesticks(ticker)

        if candles is None:
            candles = fetch_with_retry(
                lambda: get_market_candlesticks(ticker)
            )
            if candles and use_cache:
                cache_candlesticks(ticker, candles)

        if not candles:
            logger.warning(f"No candlesticks for {ticker}, skipping")
            continue

        markets_with_candles.append((market, candles))

    logger.info(f"Got candlesticks for {len(markets_with_candles)} markets")

    # Step 4: Select forecast dates and create entries
    logger.info("\nCreating market entries with forecast snapshots...")

    dataset_markets = []
    iterator = tqdm(markets_with_candles, desc="Creating entries") if HAS_TQDM else markets_with_candles

    for market, candles in iterator:
        # Select forecast dates
        forecast_dates = select_forecast_dates(
            candles,
            min_lookback_days=min_lookback_days,
            min_horizon_days=7,
            num_forecast_dates=num_forecast_dates,
        )

        if not forecast_dates:
            logger.warning(f"No valid forecast dates for {market['ticker']}, skipping")
            continue

        # Create entry
        entry = create_market_entry(market, candles, forecast_dates)
        dataset_markets.append(entry)

    logger.info(f"Created {len(dataset_markets)} market entries")

    # Step 5: Generate both high-quality and full datasets
    hq_dataset, full_dataset = generate_two_datasets(
        dataset_markets,
        num_forecast_dates=num_forecast_dates,
        min_volume=min_volume,
        min_lookback_days=min_lookback_days,
    )

    # Step 6: Save both datasets
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Determine output paths
    if output_path.endswith('_full.json'):
        # Already have _full suffix, keep it
        full_path = output_file
        hq_path = Path(str(output_file).replace('_full.json', '_high_quality.json'))
    elif output_path.endswith('.json'):
        # Add suffixes to base path
        base = str(output_file)[:-5]  # Remove .json
        hq_path = Path(f"{base}_high_quality.json")
        full_path = Path(f"{base}_full.json")
    else:
        # Fallback
        hq_path = Path(f"{output_path}_high_quality.json")
        full_path = Path(f"{output_path}_full.json")

    with open(hq_path, 'w') as f:
        json.dump(hq_dataset, f, indent=2, default=str)

    with open(full_path, 'w') as f:
        json.dump(full_dataset, f, indent=2, default=str)

    logger.info(f"\n{'=' * 70}")
    logger.info(f"HIGH-QUALITY dataset saved to: {hq_path}")
    logger.info(f"  Markets: {hq_dataset['metadata']['total_markets']}")
    logger.info(f"  Forecast snapshots: {hq_dataset['metadata']['total_forecast_snapshots']}")
    logger.info(f"  Total questions: {hq_dataset['metadata']['total_questions']}")
    logger.info(f"")
    logger.info(f"FULL dataset saved to: {full_path}")
    logger.info(f"  Markets: {full_dataset['metadata']['total_markets']}")
    logger.info(f"  Forecast snapshots: {full_dataset['metadata']['total_forecast_snapshots']}")
    logger.info(f"  Total questions: {full_dataset['metadata']['total_questions']}")
    logger.info(f"{'=' * 70}")

    return {"high_quality": hq_dataset, "full": full_dataset}


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Collect Kalshi benchmark dataset with resolved markets"
    )
    parser.add_argument(
        "-o", "--output",
        default="research/kalshi_benchmark_june_dec_2025.json",
        help="Output JSON file path"
    )
    parser.add_argument(
        "--min-volume",
        type=int,
        default=100_000,
        help="Minimum volume filter (default: 100,000)"
    )
    parser.add_argument(
        "--categories",
        type=str,
        help="Comma-separated categories (e.g., FED_CHAIR_NOMINATION,CABINET_DEPARTURE)"
    )
    parser.add_argument(
        "--forecast-dates",
        type=int,
        default=3,
        help="Number of forecast dates per market (default: 3)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Maximum number of markets to process (for testing)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode: limit to 5 markets, save to test file"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Don't use cached candlesticks"
    )
    parser.add_argument(
        "--min-days",
        type=int,
        default=30,
        help="Minimum days of June-Dec overlap (default: 30)"
    )

    args = parser.parse_args()

    # Test mode overrides
    if args.test:
        args.limit = 5
        args.output = "research/kalshi_test_dataset.json"
        logger.info("TEST MODE: Limiting to 5 markets")

    # Parse categories
    categories = None
    if args.categories:
        categories = [c.strip() for c in args.categories.split(',')]
    elif not args.test:
        # Use default categories if not in test mode and not specified
        categories = DEFAULT_CATEGORIES

    # Collect dataset
    try:
        dataset = collect_dataset(
            output_path=args.output,
            min_volume=args.min_volume,
            categories=categories,
            num_forecast_dates=args.forecast_dates,
            limit=args.limit,
            min_days_june_dec=args.min_days,
            use_cache=not args.no_cache,
        )

        if dataset:
            sys.exit(0)
        else:
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
