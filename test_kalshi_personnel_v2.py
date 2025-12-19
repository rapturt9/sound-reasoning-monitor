#!/usr/bin/env python3
"""
Kalshi Personnel Forecasting Evaluation using Unified Framework.

Tests forecaster on Kalshi personnel markets (end time, high, low).
Now uses shared backtesting infrastructure for evaluation, scoring, and reporting.

Each market generates 3 questions (end, high, low), creating 3× graphs!

Usage:
    python test_kalshi_personnel.py                      # Default evaluation
    python test_kalshi_personnel.py --model sonnet       # Use sonnet
    python test_kalshi_personnel.py --horizon 7          # 7-day lookback
"""

import argparse
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict

from dotenv import load_dotenv

# Shared framework
from src.backtesting import QuestionResult, EvaluationResults
from src.backtesting.evaluator import run_evaluation
from src.backtesting.graphs import (
    plot_question_progression,
    plot_aggregate_progression,
    plot_binary_distribution,
    plot_numeric_distribution,
)
from src.backtesting.reports import (
    generate_question_report,
    generate_evaluation_readme,
    save_results_json,
)
from src.clients.kalshi import KalshiClient
from src.backtesting.kalshi_scorer import compute_kalshi_scores

load_dotenv()


# =============================================================================
# Kalshi-Specific: Market Preparation
# =============================================================================

async def prepare_kalshi_backtests(
    markets: List[str],
    horizon_days: int = 7,
):
    """
    Prepare Kalshi markets for backtesting.

    Platform-specific logic for Kalshi market data fetching.

    Args:
        markets: List of Kalshi market ticker symbols
        horizon_days: How many days back to set prediction time

    Returns:
        List of dicts with market data and backtest config
    """
    client = KalshiClient()
    backtests = []

    for ticker in markets:
        try:
            market = await client.get_market(ticker)
            if not market or not market.get('settled'):
                print(f"⚠️  Market {ticker} not settled, skipping")
                continue

            # Set prediction time to horizon_days before settlement
            settlement_time = datetime.fromisoformat(market['settlement_time'])
            prediction_time = settlement_time - timedelta(days=horizon_days)

            backtests.append({
                'ticker': ticker,
                'market': market,
                'prediction_time': prediction_time,
                'settlement_time': settlement_time,
            })

        except Exception as e:
            print(f"⚠️  Error fetching market {ticker}: {e}")

    return backtests


def create_multi_questions(market_data: Dict) -> Dict[str, 'MetaculusQuestion']:
    """
    Create 3 questions (end, high, low) for a Kalshi personnel market.

    Platform-specific conversion from Kalshi market to MetaculusQuestion format.

    Args:
        market_data: Dict with market info and backtest config

    Returns:
        Dict mapping question_id to MetaculusQuestion:
        - "end": Binary question for event end time
        - "high": Numeric question for high value
        - "low": Numeric question for low value
    """
    from forecasting_tools import BinaryQuestion, NumericQuestion

    market = market_data['market']
    ticker = market_data['ticker']
    prediction_time = market_data['prediction_time']

    # Create 3 questions
    questions = {}

    # Binary: Will event end by prediction_time?
    questions['end'] = BinaryQuestion(
        id_of_question=f"{ticker}_end",
        question_text=f"Will {market['title']} end by {prediction_time.strftime('%Y-%m-%d')}?",
        page_url=f"https://kalshi.com/markets/{ticker}",
        published_time=prediction_time,
        resolution=market.get('end_before_prediction', False),  # Resolved value
    )

    # Numeric: High value
    questions['high'] = NumericQuestion(
        id_of_question=f"{ticker}_high",
        question_text=f"What will be the high value for {market['title']}?",
        page_url=f"https://kalshi.com/markets/{ticker}",
        published_time=prediction_time,
        lower_bound=0,
        upper_bound=market.get('max_value', 100),
        open_lower_bound=False,
        open_upper_bound=True,
        resolution=market.get('high_value', 50),  # Resolved value
    )

    # Numeric: Low value
    questions['low'] = NumericQuestion(
        id_of_question=f"{ticker}_low",
        question_text=f"What will be the low value for {market['title']}?",
        page_url=f"https://kalshi.com/markets/{ticker}",
        published_time=prediction_time,
        lower_bound=0,
        upper_bound=market.get('max_value', 100),
        open_lower_bound=False,
        open_upper_bound=True,
        resolution=market.get('low_value', 50),  # Resolved value
    )

    return questions


# =============================================================================
# Main Evaluation Flow
# =============================================================================

async def main():
    parser = argparse.ArgumentParser(
        description="Kalshi Personnel Forecasting Evaluation (Unified Framework)"
    )
    parser.add_argument(
        "--model",
        default="sonnet",
        help="Model to use: opus, sonnet, haiku"
    )
    parser.add_argument(
        "--monitor",
        default="claude-opus-4-5",
        help="Model for reasoning monitor"
    )
    parser.add_argument(
        "--horizon",
        type=int,
        default=7,
        help="Days before settlement to make prediction (default: 7)"
    )
    parser.add_argument(
        "--markets",
        nargs="+",
        default=["PERSONNEL-SPY", "PERSONNEL-TSLA", "PERSONNEL-AAPL"],
        help="Kalshi market tickers to evaluate"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("KALSHI PERSONNEL FORECASTING EVALUATION (Unified Framework)")
    print("=" * 70)
    print(f"Model: {args.model}")
    print(f"Monitor: {args.monitor}")
    print(f"Markets: {len(args.markets)}")
    print(f"Horizon: {args.horizon} days")
    print()

    # Create output directory
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_dir = Path("scores") / "kalshi" / f"{timestamp}_agent-{args.model}_monitor-{args.monitor}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}\n")

    # Platform-specific: Prepare Kalshi backtests
    backtests = await prepare_kalshi_backtests(args.markets, args.horizon)

    if not backtests:
        print("❌ No markets found!")
        return 1

    print(f"✓ Prepared {len(backtests)} markets for backtesting")
    print(f"✓ Will generate {len(backtests) * 3} questions (3 per market: end/high/low)\n")

    # Platform-specific: Create multi-questions (3 per market)
    all_questions = []
    for bt in backtests:
        multi_q = create_multi_questions(bt)
        all_questions.append(multi_q)

    # SHARED: Run evaluation (handles multi-question dicts!)
    results = await run_evaluation(
        questions=all_questions,  # List of dicts (each dict has end/high/low)
        model=args.model,
        monitor_model=args.monitor,
        platform="kalshi",
        log_dir=output_dir,
        dry_run=True,  # Kalshi doesn't have API submission
        use_date_cutoff=True,  # Backtesting mode
        parallel=False,  # Sequential for Kalshi
    )

    # Platform-specific: Compute Kalshi scores
    results = compute_kalshi_scores(results, backtests)

    # Print summary
    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Markets Evaluated: {len(backtests)}")
    print(f"Questions Generated: {results.num_questions} (3 per market)")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    if results.avg_baseline_score:
        print(f"Average Market Score: {results.avg_baseline_score:.4f}")
        improvement = ((results.avg_baseline_score - results.avg_bot_score) /
                      results.avg_baseline_score * 100)
        print(f"Improvement vs Market: {improvement:+.1f}%")
    print(f"Average Iterations: {results.avg_iterations:.1f}")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")
    print()

    # SHARED: Generate graphs and reports (NOW WITH 3× GRAPHS!)
    print("Generating artifacts...")

    # Save JSON
    save_results_json(results, output_dir / "results.json")

    # README
    generate_evaluation_readme(results, output_dir)

    # Per-question reports and progression graphs (3 per market!)
    for r in results.results:
        if not r.error:
            generate_question_report(r, output_dir)
            plot_question_progression(r, output_dir / f"progression_{r.question_id}.png")

    # Aggregate progression
    plot_aggregate_progression(results, output_dir / "aggregate_progression.png")

    # Kalshi-specific: Separate graphs by question type
    end_results = [r for r in results.results if 'end' in r.question_id and not r.error]
    high_results = [r for r in results.results if 'high' in r.question_id and not r.error]
    low_results = [r for r in results.results if 'low' in r.question_id and not r.error]

    if end_results:
        plot_binary_distribution(end_results, output_dir / "binary_end_distribution.png",
                                title="End Time Predictions")

    if high_results:
        plot_numeric_distribution(high_results, "high", output_dir / "numeric_high_distribution.png",
                                 title="High Value Predictions")

    if low_results:
        plot_numeric_distribution(low_results, "low", output_dir / "numeric_low_distribution.png",
                                title="Low Value Predictions")

    print(f"\n✓ All artifacts saved to: {output_dir}")
    print(f"✓ Generated {len(results.results)} per-question graphs (3× more than before!)")

    return 0


if __name__ == "__main__":
    asyncio.run(main())
