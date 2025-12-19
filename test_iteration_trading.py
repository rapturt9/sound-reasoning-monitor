#!/usr/bin/env python3
"""
Test trading performance across monitor iterations.

Queries session_checkpoints table to extract predictions at each iteration (0, 1, 2),
then runs Kelly criterion trading simulation to compare which iteration produces
the best trading results.
"""

import asyncio
import json
from pathlib import Path
from typing import Dict, Any, List
import sys

from src.db.neon import get_db_pool
from src.backtesting.loader import load_benchmark
from src.trading import (
    simulate_trading_session,
    calculate_session_stats,
)


async def get_benchmark_questions(benchmark_path: Path) -> Dict[str, Dict[str, Any]]:
    """Load benchmark questions and index by question_id."""
    questions = load_benchmark(benchmark_path)

    # Index by question ID
    by_id = {}
    for q in questions:
        # Handle both BenchmarkTask objects and dicts
        if hasattr(q, 'question_id'):
            qid = q.question_id
            metadata = q.metadata or {}
        else:
            qid = q['question_id']
            metadata = q.get('metadata', {})

        by_id[qid] = metadata

    return by_id


async def get_predictions_by_iteration(
    run_id: str,
    iteration: int
) -> Dict[str, Dict[str, float]]:
    """
    Query session_checkpoints for predictions at specific iteration.

    Returns:
        Dict of {connection_group: {question_id: prediction}}
    """
    pool = await get_db_pool()
    if not pool:
        print("Error: Could not connect to database")
        return {}

    async with pool.acquire() as conn:
        # Query session checkpoints for this iteration
        rows = await conn.fetch("""
            SELECT
                sc.session_id,
                sc.iteration,
                sc.forecast,
                f.question_id,
                q.metadata
            FROM session_checkpoints_dev sc
            JOIN forecasts_dev f ON sc.session_id = f.session_id
            JOIN benchmark_questions_dev q ON f.question_id = q.question_id
            WHERE f.benchmark_run_id = $1 AND sc.iteration = $2
            ORDER BY sc.session_id
        """, run_id, iteration)

        # Group by connection_group
        by_group = {}
        for row in rows:
            metadata = row['metadata'] or {}
            group_id = metadata.get('connection_group')

            if not group_id:
                continue

            question_id = row['question_id']
            forecast = row['forecast']

            # Extract prediction from forecast JSONB
            # Format varies by question type
            if isinstance(forecast, dict):
                prediction = forecast.get('prediction') or forecast.get('probability')
            else:
                prediction = forecast

            if group_id not in by_group:
                by_group[group_id] = {}

            by_group[group_id][question_id] = prediction

        return by_group


async def compare_iterations(run_id: str, benchmark_path: Path):
    """Compare trading performance across all monitor iterations."""

    print("=" * 70)
    print("TRADING PERFORMANCE BY MONITOR ITERATION")
    print("=" * 70)
    print(f"\nBenchmark Run ID: {run_id}")
    print(f"Benchmark: {benchmark_path}\n")

    # Load benchmark metadata
    print("Loading benchmark metadata...")
    metadata = await get_benchmark_questions(benchmark_path)
    print(f"  ✓ Loaded {len(metadata)} questions\n")

    # Test each iteration
    results = {}
    for iteration in [0, 1, 2]:
        print(f"\n{'=' * 70}")
        print(f"ITERATION {iteration}")
        print(f"{'=' * 70}\n")

        # Get predictions for this iteration
        print(f"Querying predictions for iteration {iteration}...")
        predictions = await get_predictions_by_iteration(run_id, iteration)

        if not predictions:
            print(f"  ⚠️  No predictions found for iteration {iteration}")
            continue

        print(f"  ✓ Found {len(predictions)} connection groups\n")

        # Run trading simulation
        print("Running trading simulation...")
        trades = simulate_trading_session(
            predictions=predictions,
            metadata=metadata,
            capital_per_trade=1000.0,
            max_kelly=0.25
        )

        if not trades:
            print(f"  ⚠️  No trades generated")
            continue

        # Calculate statistics
        stats = calculate_session_stats(trades)
        results[iteration] = stats

        # Print results
        print(f"\n  Trading Results:")
        print(f"    Total Trades: {stats['total_trades']}")
        print(f"    Resolved Trades: {stats['resolved_trades']}")
        print(f"    Wins: {stats['wins']}")
        print(f"    Losses: {stats['losses']}")
        print(f"    Win Rate: {stats['win_rate']:.1%}")
        print(f"    Total P&L: ${stats['total_pnl']:+,.2f}")
        print(f"    Return: {stats['return_pct']:+.2f}%")
        print(f"    Avg Win: ${stats['avg_win']:,.2f}")
        print(f"    Avg Loss: ${stats['avg_loss']:,.2f}")

        # Show individual trades
        print(f"\n  Trade Details:")
        for group_id, trade in trades.items():
            print(f"    {trade}")

    # Summary comparison
    print(f"\n{'=' * 70}")
    print("SUMMARY COMPARISON")
    print(f"{'=' * 70}\n")

    if not results:
        print("No results to compare")
        return

    print(f"{'Iteration':<12} {'Trades':<8} {'Win Rate':<12} {'P&L':<15} {'Return':<10}")
    print(f"{'-'*12} {'-'*8} {'-'*12} {'-'*15} {'-'*10}")

    for iteration in sorted(results.keys()):
        stats = results[iteration]
        print(f"{iteration:<12} {stats['resolved_trades']:<8} "
              f"{stats['win_rate']:>10.1%}  "
              f"${stats['total_pnl']:>+12,.2f}  "
              f"{stats['return_pct']:>+8.2f}%")

    # Find best iteration
    if results:
        best_iter = max(results.keys(), key=lambda i: results[i]['return_pct'])
        print(f"\n✓ Best iteration: {best_iter} (Return: {results[best_iter]['return_pct']:+.2f}%)")


async def main():
    import argparse

    parser = argparse.ArgumentParser(description='Test trading performance by monitor iteration')
    parser.add_argument('run_id', help='Benchmark run ID (e.g., deda5c4a...)')
    parser.add_argument('--benchmark',
                       default='benchmarks/news_casting/test_9questions_alpaca.jsonl',
                       help='Path to benchmark file')

    args = parser.parse_args()

    benchmark_path = Path(args.benchmark)
    if not benchmark_path.exists():
        print(f"Error: Benchmark file not found: {benchmark_path}")
        sys.exit(1)

    await compare_iterations(args.run_id, benchmark_path)


if __name__ == '__main__':
    asyncio.run(main())
