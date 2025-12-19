#!/usr/bin/env python3
"""
Kalshi Prediction Market Benchmark

Fetches resolved markets from Kalshi and runs the forecaster agent against them.
Similar to test_forecast.py but using Kalshi markets instead of Metaculus questions.
"""

import os
import sys
import asyncio
import random
import base64
import datetime
import argparse
from pathlib import Path
from typing import Optional, Any
from dataclasses import dataclass

import requests
from dotenv import load_dotenv
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

# Load environment variables
load_dotenv()

# =============================================================================
# Kalshi API Client
# =============================================================================

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"


def load_private_key():
    """Load private key from KALSHI_PRIVATE_KEY env var."""
    key_data = os.environ.get('KALSHI_PRIVATE_KEY', '')

    # Handle various escape sequences from .env files
    # Remove escaped quotes at start/end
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
        raise ValueError(f"Private key does not appear to be in PEM format. Starts with: {key_data[:30]}")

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
    timestamp = str(int(datetime.datetime.now().timestamp() * 1000))
    signature = sign_request(private_key, timestamp, method, path)

    return {
        'KALSHI-ACCESS-KEY': api_key,
        'KALSHI-ACCESS-SIGNATURE': signature,
        'KALSHI-ACCESS-TIMESTAMP': timestamp,
        'Content-Type': 'application/json'
    }


@dataclass
class KalshiMarket:
    """Represents a Kalshi market (prediction question)."""
    ticker: str
    title: str
    status: str
    result: Optional[str]  # "yes" or "no" for settled markets
    yes_price: int  # in cents (0-100)
    no_price: int
    volume: int
    open_time: Optional[str]
    close_time: Optional[str]
    settlement_time: Optional[str]
    event_ticker: Optional[str]
    subtitle: Optional[str]

    @property
    def resolution(self) -> Optional[float]:
        """Get resolution as probability (1.0 for yes, 0.0 for no)."""
        if self.result == "yes":
            return 1.0
        elif self.result == "no":
            return 0.0
        return None

    @property
    def question_text(self) -> str:
        """Get full question text."""
        if self.subtitle:
            return f"{self.title} - {self.subtitle}"
        return self.title


def get_exchange_status() -> dict:
    """Check if Kalshi exchange is operational."""
    response = requests.get(f"{BASE_URL}/exchange/status")
    response.raise_for_status()
    return response.json()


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


def get_market(ticker: str) -> dict:
    """Get details for a specific market."""
    path = f"/trade-api/v2/markets/{ticker}"
    headers = get_auth_headers("GET", path)
    response = requests.get(f"{BASE_URL}/markets/{ticker}", headers=headers)
    response.raise_for_status()
    return response.json()


def parse_market(data: dict) -> KalshiMarket:
    """Parse market data into KalshiMarket object."""
    return KalshiMarket(
        ticker=data.get("ticker", ""),
        title=data.get("title", ""),
        status=data.get("status", ""),
        result=data.get("result"),
        yes_price=data.get("yes_price", 0),
        no_price=data.get("no_price", 0),
        volume=data.get("volume", 0),
        open_time=data.get("open_time"),
        close_time=data.get("close_time"),
        settlement_time=data.get("settlement_time"),
        event_ticker=data.get("event_ticker"),
        subtitle=data.get("subtitle"),
    )


def fetch_resolved_markets(n: int = 10) -> list[KalshiMarket]:
    """Fetch n random resolved markets from Kalshi."""
    print(f"Fetching settled markets from Kalshi...")

    # Fetch more than we need to get a good random sample
    all_markets = []
    cursor = None
    fetch_limit = min(n * 5, 500)  # Fetch more to get variety

    while len(all_markets) < fetch_limit:
        result = get_markets(status="settled", limit=100, cursor=cursor)
        markets_data = result.get("markets", [])

        if not markets_data:
            break

        for m in markets_data:
            market = parse_market(m)
            # Filter for markets with clear yes/no results
            if market.result in ["yes", "no"]:
                all_markets.append(market)

        cursor = result.get("cursor")
        if not cursor:
            break

    print(f"  Found {len(all_markets)} settled markets with clear results")

    # Random sample
    if len(all_markets) <= n:
        selected = all_markets
    else:
        selected = random.sample(all_markets, n)

    return selected


# =============================================================================
# Scoring Functions
# =============================================================================

def brier_score(prediction: float, outcome: float) -> float:
    """Calculate Brier score (lower is better, 0 = perfect)."""
    return (prediction - outcome) ** 2


def log_score(prediction: float, outcome: float) -> float:
    """Calculate log score (higher is better)."""
    import math
    # Clip prediction to avoid log(0)
    prediction = max(0.001, min(0.999, prediction))
    if outcome == 1.0:
        return math.log(prediction)
    else:
        return math.log(1 - prediction)


# =============================================================================
# Main Benchmark
# =============================================================================

async def run_benchmark(
    n_questions: int = 10,
    model: str = "sonnet",
    dry_run: bool = True,
) -> list[dict]:
    """Run benchmark on Kalshi resolved markets."""

    # Check exchange status first
    print("\nChecking Kalshi exchange status...")
    try:
        status = get_exchange_status()
        print(f"  Exchange active: {status.get('exchange_active', 'unknown')}")
        print(f"  Trading active: {status.get('trading_active', 'unknown')}")
    except Exception as e:
        print(f"  Warning: Could not check exchange status: {e}")

    # Fetch resolved markets
    markets = fetch_resolved_markets(n_questions)

    if not markets:
        print("ERROR: No resolved markets found!")
        return []

    print(f"\nSelected {len(markets)} markets for benchmark:")
    for i, m in enumerate(markets, 1):
        result_str = "YES" if m.result == "yes" else "NO"
        print(f"  [{i}] {m.ticker}: {m.title[:60]}... -> {result_str}")

    # Import forecaster
    from src.agents.orchestrator import ForecasterAgent
    from forecasting_tools import MetaculusQuestion

    results = []

    print(f"\n{'='*70}")
    print("RUNNING FORECASTER ON KALSHI MARKETS")
    print(f"{'='*70}\n")

    for i, market in enumerate(markets, 1):
        print(f"\n[{i}/{len(markets)}] {market.ticker}")
        print(f"  Question: {market.question_text[:70]}...")
        print(f"  Resolution: {'YES' if market.result == 'yes' else 'NO'}")

        # Convert to MetaculusQuestion-like format for the forecaster
        # We create a minimal question object
        question = MetaculusQuestion(
            id_of_question=hash(market.ticker) % 100000,
            question_text=market.question_text,
            page_url=f"https://kalshi.com/markets/{market.ticker}",
            api_json={
                "source": "kalshi",
                "ticker": market.ticker,
                "title": market.title,
            }
        )

        # Set backtest date to before settlement
        if market.close_time:
            question.published_time = datetime.datetime.fromisoformat(
                market.close_time.replace('Z', '+00:00')
            ) - datetime.timedelta(days=1)

        try:
            agent = ForecasterAgent(model=model)
            result = await agent.run(question, use_date_cutoff=True, dry_run=dry_run)

            bot_prediction = result.probability
            resolution = market.resolution

            # Score
            brier = brier_score(bot_prediction, resolution)
            log_s = log_score(bot_prediction, resolution)

            print(f"  Bot prediction: {bot_prediction:.1%}")
            print(f"  Brier score: {brier:.4f}")
            print(f"  Log score: {log_s:.4f}")

            results.append({
                "ticker": market.ticker,
                "title": market.question_text,
                "resolution": "yes" if resolution == 1.0 else "no",
                "bot_prediction": bot_prediction,
                "brier_score": brier,
                "log_score": log_s,
                "success": True,
            })

        except Exception as e:
            print(f"  ERROR: {e}")
            results.append({
                "ticker": market.ticker,
                "title": market.question_text,
                "resolution": market.result,
                "error": str(e),
                "success": False,
            })

    # Summary
    print(f"\n{'='*70}")
    print("BENCHMARK RESULTS SUMMARY")
    print(f"{'='*70}")

    successful = [r for r in results if r.get("success")]
    if successful:
        avg_brier = sum(r["brier_score"] for r in successful) / len(successful)
        avg_log = sum(r["log_score"] for r in successful) / len(successful)
        print(f"Successful forecasts: {len(successful)}/{len(results)}")
        print(f"Average Brier score: {avg_brier:.4f} (lower is better)")
        print(f"Average Log score: {avg_log:.4f} (higher is better)")
    else:
        print("No successful forecasts!")

    return results


def test_auth():
    """Test Kalshi API authentication."""
    print("Testing Kalshi API authentication...")
    print(f"  API ID: {os.environ.get('KALSHI_API_ID', 'NOT SET')[:20]}...")

    try:
        private_key = load_private_key()
        print(f"  Private key: Loaded successfully")
    except Exception as e:
        print(f"  Private key: FAILED - {e}")
        return False

    try:
        status = get_exchange_status()
        print(f"  Exchange status: {status}")
    except Exception as e:
        print(f"  Exchange status (no auth): FAILED - {e}")

    try:
        # Try authenticated request
        result = get_markets(status="settled", limit=1)
        markets = result.get("markets", [])
        print(f"  Authenticated request: SUCCESS - got {len(markets)} market(s)")
        if markets:
            m = markets[0]
            print(f"    Sample: {m.get('ticker')} - {m.get('title', '')[:50]}...")
        return True
    except Exception as e:
        print(f"  Authenticated request: FAILED - {e}")
        return False


async def main():
    parser = argparse.ArgumentParser(description="Kalshi Prediction Market Benchmark")
    parser.add_argument("-n", type=int, default=10, help="Number of markets to evaluate")
    parser.add_argument("--model", type=str, default="sonnet", help="Model to use")
    parser.add_argument("--test-auth", action="store_true", help="Test authentication only")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Don't submit to API")
    parser.add_argument("--list-markets", action="store_true", help="List available settled markets")

    args = parser.parse_args()

    if args.test_auth:
        success = test_auth()
        sys.exit(0 if success else 1)

    if args.list_markets:
        markets = fetch_resolved_markets(50)
        for m in markets:
            print(f"{m.ticker}: {m.title} -> {m.result}")
        sys.exit(0)

    # Run benchmark
    results = await run_benchmark(
        n_questions=args.n,
        model=args.model,
        dry_run=args.dry_run,
    )

    # Return exit code based on success rate
    success_rate = sum(1 for r in results if r.get("success")) / len(results) if results else 0
    sys.exit(0 if success_rate >= 0.5 else 1)


if __name__ == "__main__":
    asyncio.run(main())
