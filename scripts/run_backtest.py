#!/usr/bin/env python3
"""
Run backtesting on a Metaculus tournament.

Usage:
    python scripts/run_backtest.py --tournament minibench-2025-10-27 --num-questions 5

This will:
1. Fetch resolved questions from the tournament
2. Run ForecasterAgent on each question
3. Compute actual scores using real resolution outcomes
4. Print results and save to JSON
"""

import sys
import json
import asyncio
import logging
import argparse
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.backtesting import Backtester
from src.agents.orchestrator import ForecasterAgent


def setup_logging(verbose: bool = False):
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


async def main():
    parser = argparse.ArgumentParser(description="Run backtesting on a Metaculus tournament")
    parser.add_argument(
        "--tournament",
        type=str,
        default="minibench-2025-10-27",
        help="Tournament ID or slug (default: minibench-2025-10-27)",
    )
    parser.add_argument(
        "--num-questions",
        type=int,
        default=None,
        help="Number of questions to backtest (default: all)",
    )
    parser.add_argument(
        "--question-types",
        type=str,
        nargs="+",
        default=["binary"],
        help="Question types to include (default: binary)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="sonnet",
        choices=["sonnet", "opus", "haiku"],
        help="Model to use for forecasting (default: sonnet)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output JSON file path (default: results/backtest_<timestamp>.json)",
    )
    parser.add_argument(
        "--no-random",
        action="store_true",
        help="Don't randomly sample questions (use first N)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()
    setup_logging(args.verbose)

    logger = logging.getLogger(__name__)

    # Create output directory
    results_dir = project_root / "results"
    results_dir.mkdir(exist_ok=True)

    # Default output path
    if args.output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = str(results_dir / f"backtest_{timestamp}.json")

    logger.info(f"Starting backtest on tournament: {args.tournament}")
    logger.info(f"Model: {args.model}")
    logger.info(f"Question types: {args.question_types}")
    logger.info(f"Num questions: {args.num_questions or 'all'}")

    # Create forecaster agent
    agent = ForecasterAgent(model=args.model, save_artifacts=True)

    # Create backtester
    backtester = Backtester(forecaster=agent.forecast)

    # Run backtest
    try:
        results = await backtester.run(
            tournament_id=args.tournament,
            num_questions=args.num_questions,
            question_types=args.question_types,
            random_sample=not args.no_random,
        )
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        raise

    # Print summary
    print("\n" + "=" * 60)
    print(results.summary())
    print("=" * 60)

    # Save results
    with open(args.output, "w") as f:
        json.dump(results.to_dict(), f, indent=2)
    logger.info(f"Results saved to: {args.output}")

    # Print individual question results
    print("\nIndividual Question Results:")
    print("-" * 60)
    for r in results.question_results:
        status = "✓" if r.score and r.score > 0 else "✗" if r.score else "?"
        score_str = f"{r.score:.1f}" if r.score is not None else "ERROR"
        print(f"{status} [{score_str:>7}] {r.question_text[:50]}...")
        if r.error:
            print(f"    Error: {r.error}")

    return results


if __name__ == "__main__":
    asyncio.run(main())
