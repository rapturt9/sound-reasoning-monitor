#!/usr/bin/env python3
"""
Kalshi Personnel/Political Markets Benchmark

Evaluates the forecaster agent on political personnel decisions where LLMs
have a comparative advantage over quants (news-driven, no historical patterns).

Uses pre-collected dataset with Nov 2025 candlestick data for backtesting.
"""

import os
import sys
import json
import asyncio
import random
import argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional
from dataclasses import dataclass

from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent / '.env')


# =============================================================================
# Data Structures
# =============================================================================

@dataclass
class BacktestConfig:
    """Configuration for a single backtest."""
    market: dict
    prediction_date: datetime
    horizon_days: int
    market_price_at_prediction: float  # 0-1
    market_price_at_horizon: float     # 0-1 (outcome to predict)


# =============================================================================
# Dataset Loading
# =============================================================================

def load_dataset(path: str = "research/kalshi_personnel_markets_nov2025.json") -> dict:
    """Load the pre-collected personnel markets dataset."""
    with open(path) as f:
        return json.load(f)


def filter_by_category(markets: list[dict], categories: list[str]) -> list[dict]:
    """Filter markets by category."""
    if not categories:
        return markets
    return [m for m in markets if m.get('category') in categories]


def get_candlestick_price(candlesticks: list[dict], target_date: datetime) -> Optional[float]:
    """Get the closing price for a specific date from candlesticks."""
    target_ts_start = target_date.replace(hour=0, minute=0, second=0).timestamp()
    target_ts_end = target_date.replace(hour=23, minute=59, second=59).timestamp()

    for c in candlesticks:
        ts = c['end_period_ts']
        if target_ts_start <= ts <= target_ts_end:
            # Price is in cents (0-100), convert to probability (0-1)
            return c['price']['close'] / 100.0
    return None


def prepare_backtests(
    markets: list[dict],
    horizon_days: int = 5,
    prediction_offset_days: int = 10,  # How many days from start to predict
) -> list[BacktestConfig]:
    """
    Prepare backtest configurations from markets with candlestick data.

    For each market:
    1. Pick prediction_date = start + offset days
    2. Pick horizon_date = prediction_date + horizon days
    3. Get market prices at both dates
    """
    backtests = []

    for market in markets:
        candlesticks = market.get('candlesticks', [])
        if len(candlesticks) < prediction_offset_days + horizon_days + 1:
            continue

        # Get date range from candlesticks
        first_ts = candlesticks[0]['end_period_ts']
        last_ts = candlesticks[-1]['end_period_ts']
        first_date = datetime.fromtimestamp(first_ts)
        last_date = datetime.fromtimestamp(last_ts)

        # Prediction date is offset days from start
        prediction_date = first_date + timedelta(days=prediction_offset_days)
        horizon_date = prediction_date + timedelta(days=horizon_days)

        # Ensure horizon date is within our data
        if horizon_date > last_date:
            continue

        # Get prices
        price_at_prediction = get_candlestick_price(candlesticks, prediction_date)
        price_at_horizon = get_candlestick_price(candlesticks, horizon_date)

        if price_at_prediction is None or price_at_horizon is None:
            continue

        backtests.append(BacktestConfig(
            market=market,
            prediction_date=prediction_date,
            horizon_days=horizon_days,
            market_price_at_prediction=price_at_prediction,
            market_price_at_horizon=price_at_horizon,
        ))

    return backtests


# =============================================================================
# Scoring Functions
# =============================================================================

def brier_score(prediction: float, outcome: float) -> float:
    """Calculate Brier score (lower is better, 0 = perfect)."""
    return (prediction - outcome) ** 2


def direction_correct(prediction: float, baseline: float, outcome: float) -> bool:
    """Check if prediction correctly predicted direction of movement."""
    pred_direction = prediction > baseline
    actual_direction = outcome > baseline
    return pred_direction == actual_direction


# =============================================================================
# Main Benchmark
# =============================================================================

async def run_benchmark(
    dataset_path: str = "research/kalshi_personnel_markets_nov2025.json",
    categories: list[str] = None,
    n_questions: int = 10,
    horizon_days: int = 5,
    model: str = "sonnet",
    use_monitor: bool = True,
    dry_run: bool = True,
    seed: int = None,
) -> list[dict]:
    """
    Run benchmark on personnel/political markets.

    For each market:
    1. Set prediction date in Nov 2025 (from candlestick data)
    2. Run forecaster with date cutoff
    3. Compare bot prediction vs market price at prediction time
    4. Score both against actual price at horizon
    """

    # Set random seed for reproducibility
    if seed is not None:
        random.seed(seed)

    # Load dataset
    print(f"\nLoading dataset from {dataset_path}...")
    data = load_dataset(dataset_path)
    markets = data['markets']
    print(f"  Loaded {len(markets)} markets")

    # Filter by category
    if categories:
        markets = filter_by_category(markets, categories)
        print(f"  Filtered to {len(markets)} markets in categories: {categories}")

    # Prepare backtests
    backtests = prepare_backtests(markets, horizon_days=horizon_days)
    print(f"  Prepared {len(backtests)} valid backtests")

    if not backtests:
        print("ERROR: No valid backtests found!")
        return []

    # Sample if needed
    if len(backtests) > n_questions:
        backtests = random.sample(backtests, n_questions)

    print(f"\nSelected {len(backtests)} markets for evaluation:")
    for i, bt in enumerate(backtests, 1):
        m = bt.market
        print(f"  [{i}] {m['ticker']}: {m['title'][:50]}...")
        print(f"      Category: {m['category']} | Market at prediction: {bt.market_price_at_prediction:.0%}")

    # Import forecaster
    from src.agents.forecaster import ForecasterAgent
    from forecasting_tools import BinaryQuestion

    results = []

    print(f"\n{'='*70}")
    print(f"RUNNING FORECASTER (model={model}, monitor={use_monitor})")
    print(f"{'='*70}\n")

    for i, bt in enumerate(backtests, 1):
        market = bt.market
        print(f"\n[{i}/{len(backtests)}] {market['ticker']}")
        print(f"  Question: {market['title']}")
        print(f"  Category: {market['category']}")
        print(f"  Prediction date: {bt.prediction_date.date()}")
        print(f"  Market price at prediction: {bt.market_price_at_prediction:.1%}")
        print(f"  Market price at horizon (+{bt.horizon_days}d): {bt.market_price_at_horizon:.1%}")

        # Create question for forecaster
        question = BinaryQuestion(
            id_of_question=hash(market['ticker']) % 100000,
            question_text=market['title'],
            page_url=market.get('url', f"https://kalshi.com/markets/{market['ticker'].lower()}"),
            api_json={
                "source": "kalshi",
                "ticker": market['ticker'],
                "event_ticker": market.get('event_ticker'),
                "category": market.get('category'),
            }
        )

        # Set backtest date
        question.published_time = bt.prediction_date

        try:
            # Run forecaster
            agent = ForecasterAgent(
                model=model,
                monitor_enabled=use_monitor,
            )
            result = await agent.run(question, use_date_cutoff=True, dry_run=dry_run)

            bot_prediction = result.probability
            market_prediction = bt.market_price_at_prediction
            outcome = bt.market_price_at_horizon

            # Score both predictions against the horizon outcome
            bot_brier = brier_score(bot_prediction, outcome)
            market_brier = brier_score(market_prediction, outcome)

            # Positive delta = bot beat market
            delta = market_brier - bot_brier

            # Direction accuracy
            bot_direction = direction_correct(bot_prediction, market_prediction, outcome)

            print(f"  Bot prediction: {bot_prediction:.1%}")
            print(f"  Bot Brier: {bot_brier:.4f} | Market Brier: {market_brier:.4f}")
            print(f"  Delta: {delta:+.4f} ({'BOT WINS' if delta > 0 else 'MARKET WINS'})")
            print(f"  Direction correct: {bot_direction}")

            results.append({
                "ticker": market['ticker'],
                "title": market['title'],
                "category": market['category'],
                "prediction_date": bt.prediction_date.isoformat(),
                "horizon_days": bt.horizon_days,
                "market_at_prediction": market_prediction,
                "market_at_horizon": outcome,
                "bot_prediction": bot_prediction,
                "bot_brier": bot_brier,
                "market_brier": market_brier,
                "delta": delta,
                "bot_wins": delta > 0,
                "direction_correct": bot_direction,
                "success": True,
            })

        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                "ticker": market['ticker'],
                "title": market['title'],
                "category": market['category'],
                "error": str(e),
                "success": False,
            })

    # Summary
    print(f"\n{'='*70}")
    print("BENCHMARK RESULTS SUMMARY")
    print(f"{'='*70}")

    successful = [r for r in results if r.get("success")]
    if successful:
        avg_bot_brier = sum(r["bot_brier"] for r in successful) / len(successful)
        avg_market_brier = sum(r["market_brier"] for r in successful) / len(successful)
        avg_delta = sum(r["delta"] for r in successful) / len(successful)
        bot_wins = sum(1 for r in successful if r["bot_wins"])
        direction_correct_count = sum(1 for r in successful if r["direction_correct"])

        print(f"\nSuccessful forecasts: {len(successful)}/{len(results)}")
        print(f"\nBrier Scores (lower is better):")
        print(f"  Bot average:    {avg_bot_brier:.4f}")
        print(f"  Market average: {avg_market_brier:.4f}")
        print(f"  Average delta:  {avg_delta:+.4f} ({'BOT EDGE' if avg_delta > 0 else 'NO EDGE'})")
        print(f"\nWin Rate:")
        print(f"  Bot beat market: {bot_wins}/{len(successful)} ({bot_wins/len(successful):.1%})")
        print(f"  Direction correct: {direction_correct_count}/{len(successful)} ({direction_correct_count/len(successful):.1%})")

        # By category
        categories_seen = set(r['category'] for r in successful)
        if len(categories_seen) > 1:
            print(f"\nBy Category:")
            for cat in sorted(categories_seen):
                cat_results = [r for r in successful if r['category'] == cat]
                cat_delta = sum(r['delta'] for r in cat_results) / len(cat_results)
                cat_wins = sum(1 for r in cat_results if r['bot_wins'])
                print(f"  {cat}: delta={cat_delta:+.4f}, wins={cat_wins}/{len(cat_results)}")
    else:
        print("No successful forecasts!")

    # Save results
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_dir = Path("scores") / f"kalshi_personnel_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    results_file = output_dir / "results.json"
    with open(results_file, 'w') as f:
        json.dump({
            "config": {
                "dataset": dataset_path,
                "categories": categories,
                "n_questions": n_questions,
                "horizon_days": horizon_days,
                "model": model,
                "use_monitor": use_monitor,
                "seed": seed,
            },
            "summary": {
                "total": len(results),
                "successful": len(successful),
                "avg_bot_brier": avg_bot_brier if successful else None,
                "avg_market_brier": avg_market_brier if successful else None,
                "avg_delta": avg_delta if successful else None,
                "bot_win_rate": bot_wins / len(successful) if successful else None,
            },
            "results": results,
        }, f, indent=2, default=str)

    print(f"\nResults saved to: {results_file}")

    return results


async def main():
    parser = argparse.ArgumentParser(description="Kalshi Personnel Markets Benchmark")
    parser.add_argument("-n", type=int, default=10, help="Number of markets to evaluate")
    parser.add_argument("--dataset", type=str, default="research/kalshi_personnel_markets_nov2025.json",
                        help="Path to dataset JSON file")
    parser.add_argument("--category", type=str, default=None,
                        help="Filter by category (comma-separated, e.g., FED_CHAIR_NOMINATION,CABINET_DEPARTURE)")
    parser.add_argument("--horizon", type=int, default=5, help="Prediction horizon in days")
    parser.add_argument("--model", type=str, default="sonnet", help="Model to use")
    parser.add_argument("--monitor", action="store_true", default=False, help="Enable reasoning monitor")
    parser.add_argument("--no-monitor", action="store_true", help="Disable reasoning monitor")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Don't submit to API")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    parser.add_argument("--list-categories", action="store_true", help="List available categories and exit")

    args = parser.parse_args()

    # List categories mode
    if args.list_categories:
        data = load_dataset(args.dataset)
        categories = {}
        for m in data['markets']:
            cat = m.get('category', 'OTHER')
            categories[cat] = categories.get(cat, 0) + 1
        print("Available categories:")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            print(f"  {cat}: {count} markets")
        sys.exit(0)

    # Parse categories
    categories = None
    if args.category:
        categories = [c.strip() for c in args.category.split(',')]

    # Determine monitor setting
    use_monitor = args.monitor
    if args.no_monitor:
        use_monitor = False

    # Run benchmark
    results = await run_benchmark(
        dataset_path=args.dataset,
        categories=categories,
        n_questions=args.n,
        horizon_days=args.horizon,
        model=args.model,
        use_monitor=use_monitor,
        dry_run=args.dry_run,
        seed=args.seed,
    )

    # Exit code based on success rate
    success_rate = sum(1 for r in results if r.get("success")) / len(results) if results else 0
    sys.exit(0 if success_rate >= 0.5 else 1)


if __name__ == "__main__":
    asyncio.run(main())
