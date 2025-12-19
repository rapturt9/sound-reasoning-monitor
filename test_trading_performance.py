#!/usr/bin/env python3
"""
Test trading performance at each monitor iteration.

Loads predictions from database, simulates trading with Kelly criterion,
and compares P&L across monitor iterations.
"""

import asyncio
import json
from pathlib import Path
from typing import Dict, List
from collections import defaultdict

from src.db.evaluation import get_forecasts_by_run
from src.trading import simulate_trading_session, calculate_session_stats
from src.backtesting.loader import load_benchmark


async def extract_predictions_by_iteration(run_id: str) -> Dict[int, Dict]:
    """
    Extract predictions grouped by monitor iteration.

    Returns:
        {iteration: {group_id: {question_id: prediction}}}
    """
    forecasts = await get_forecasts_by_run(run_id)

    by_iteration = defaultdict(lambda: defaultdict(dict))

    for f in forecasts:
        iteration = f.get('monitor_iteration', 0)
        question_id = f['question_id']
        prediction = f['prediction']

        # Extract group from question_id (ticker is the group)
        # question_id format: "isrg_binary", "isrg_high", "isrg_low"
        parts = question_id.split('_')
        if len(parts) >= 2:
            group_id = parts[0]  # ticker
            by_iteration[iteration][group_id][question_id] = prediction

    return dict(by_iteration)


async def test_trading_by_iteration(benchmark_file: str, run_id: str):
    """Test trading performance across monitor iterations."""

    print("=" * 80)
    print("TRADING PERFORMANCE ANALYSIS")
    print("=" * 80)

    # Load questions to get metadata
    questions = load_benchmark(Path(benchmark_file))
    metadata = {}
    for q in questions:
        qid = q.id_of_question
        metadata[qid] = q.metadata if hasattr(q, 'metadata') else {}

    print(f"\nLoaded {len(questions)} questions with metadata")

    # Extract predictions by iteration
    print(f"\nExtracting predictions for run: {run_id[:8]}...")
    predictions_by_iter = await extract_predictions_by_iteration(run_id)

    if not predictions_by_iter:
        print("❌ No predictions found for this run")
        return

    print(f"Found predictions for {len(predictions_by_iter)} iterations")

    # Test trading for each iteration
    results = {}

    for iteration in sorted(predictions_by_iter.keys()):
        print(f"\n{'=' * 80}")
        print(f"MONITOR ITERATION {iteration}")
        print(f"{'=' * 80}")

        predictions = predictions_by_iter[iteration]
        print(f"\nGroups with predictions: {len(predictions)}")

        # Simulate trading
        trades = simulate_trading_session(
            predictions=predictions,
            metadata=metadata,
            capital_per_trade=1000.0,
            max_kelly=0.25
        )

        print(f"Trades created: {len(trades)}")

        # Calculate stats
        stats = calculate_session_stats(trades)
        results[iteration] = {
            'trades': trades,
            'stats': stats
        }

        # Print results
        print(f"\n{'Trade Details':^80}")
        print('-' * 80)
        for group_id, trade in trades.items():
            print(trade)

        print(f"\n{'Session Statistics':^80}")
        print('-' * 80)
        print(f"Total Trades:      {stats['total_trades']}")
        print(f"Resolved Trades:   {stats['resolved_trades']}")
        print(f"Wins:              {stats['wins']}")
        print(f"Losses:            {stats['losses']}")
        print(f"Win Rate:          {stats['win_rate']:.1%}")
        print(f"Total P&L:         ${stats['total_pnl']:.2f}")
        print(f"Total Capital:     ${stats['total_capital']:.2f}")
        print(f"Return:            {stats['return_pct']:+.2f}%")
        if stats['wins'] > 0:
            print(f"Average Win:       ${stats['avg_win']:.2f}")
        if stats['losses'] > 0:
            print(f"Average Loss:      ${stats['avg_loss']:.2f}")

    # Compare iterations
    if len(results) > 1:
        print(f"\n{'=' * 80}")
        print(f"{'ITERATION COMPARISON':^80}")
        print(f"{'=' * 80}")
        print(f"\n{'Iter':<8} {'Trades':<10} {'Win Rate':<12} {'Total P&L':<15} {'Return %':<12}")
        print('-' * 80)

        for iteration in sorted(results.keys()):
            stats = results[iteration]['stats']
            print(f"{iteration:<8} {stats['resolved_trades']:<10} "
                  f"{stats['win_rate']:>10.1%}  "
                  f"${stats['total_pnl']:>12.2f}  "
                  f"{stats['return_pct']:>10.2f}%")

        # Find best iteration
        best_iter = max(results.keys(), key=lambda i: results[i]['stats']['return_pct'])
        best_stats = results[best_iter]['stats']

        print(f"\n{'Best Performance':^80}")
        print('-' * 80)
        print(f"Iteration: {best_iter}")
        print(f"Return:    {best_stats['return_pct']:+.2f}%")
        print(f"Total P&L: ${best_stats['total_pnl']:.2f}")

    return results


async def main():
    import sys

    if len(sys.argv) < 3:
        print("Usage: python test_trading_performance.py <benchmark_file> <run_id>")
        print("\nExample:")
        print("  python test_trading_performance.py benchmarks/news_casting/test_9questions_alpaca.jsonl abc123")
        sys.exit(1)

    benchmark_file = sys.argv[1]
    run_id = sys.argv[2]

    await test_trading_by_iteration(benchmark_file, run_id)


if __name__ == '__main__':
    asyncio.run(main())
