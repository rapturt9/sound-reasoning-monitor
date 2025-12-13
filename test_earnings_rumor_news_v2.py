#!/usr/bin/env python3
"""
Earnings Rumor/News Forecasting Evaluation using Unified Framework.

Tests forecaster on earnings beat/miss predictions based on news/rumors.
Uses shared backtesting infrastructure.

Usage:
    python test_earnings_rumor_news.py                   # Default evaluation
    python test_earnings_rumor_news.py --model sonnet    # Use sonnet
"""

import argparse
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from forecasting_tools import BinaryQuestion

# Shared framework
from src.backtesting import QuestionResult, EvaluationResults
from src.backtesting.evaluator import run_evaluation
from src.backtesting.graphs import (
    plot_question_progression,
    plot_aggregate_progression,
    plot_binary_distribution,
)
from src.backtesting.reports import (
    generate_question_report,
    generate_evaluation_readme,
    save_results_json,
)
from src.backtesting import binary_baseline_score, clamp_prediction

load_dotenv()


# =============================================================================
# Earnings-Specific: Question Creation
# =============================================================================

async def create_earnings_questions(
    num_questions: int = 10,
) -> List[BinaryQuestion]:
    """
    Create earnings beat/miss questions.

    Platform-specific logic for earnings question generation.

    Args:
        num_questions: Number of earnings events to evaluate

    Returns:
        List of BinaryQuestion objects
    """
    # Example earnings events (would fetch from earnings API)
    earnings_events = [
        {
            'ticker': 'AAPL',
            'date': '2024-Q4',
            'announcement_date': datetime(2024, 10, 31),
            'actual_beat': True,  # Resolution
            'consensus_prob': 0.65,  # Market expectation
        },
        {
            'ticker': 'GOOGL',
            'date': '2024-Q4',
            'announcement_date': datetime(2024, 10, 29),
            'actual_beat': False,
            'consensus_prob': 0.72,
        },
        # Add more events...
    ]

    questions = []
    for event in earnings_events[:num_questions]:
        question = BinaryQuestion(
            id_of_question=f"{event['ticker']}_{event['date']}",
            question_text=f"Will {event['ticker']} beat earnings estimates for {event['date']}?",
            page_url=f"https://finance.yahoo.com/quote/{event['ticker']}/",
            published_time=event['announcement_date'],
            resolution=event['actual_beat'],
        )
        question.community_prediction_at_access_time = event['consensus_prob']
        questions.append(question)

    return questions


# =============================================================================
# Earnings-Specific: Score Computation
# =============================================================================

def compute_earnings_scores(results: EvaluationResults) -> EvaluationResults:
    """
    Compute bot and consensus scores for earnings questions.

    Platform-specific scoring using shared framework.

    Args:
        results: EvaluationResults from evaluator

    Returns:
        Updated EvaluationResults with scores computed
    """
    for result in results.results:
        if result.error or result.resolution is None:
            continue

        # Bot score
        result.bot_score = binary_baseline_score(
            clamp_prediction(result.bot_prediction),
            bool(result.resolution)
        )

        # Consensus baseline (if available)
        if result.community_prediction:
            result.community_score = binary_baseline_score(
                clamp_prediction(result.community_prediction),
                bool(result.resolution)
            )

    # Recompute aggregate stats
    results.compute_stats()
    return results


# =============================================================================
# Main Evaluation Flow
# =============================================================================

async def main():
    parser = argparse.ArgumentParser(
        description="Earnings Forecasting Evaluation (Unified Framework)"
    )
    parser.add_argument(
        "-n", "--num-questions",
        type=int,
        default=10,
        help="Number of earnings events to evaluate (default: 10)"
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

    args = parser.parse_args()

    print("=" * 70)
    print("EARNINGS FORECASTING EVALUATION (Unified Framework)")
    print("=" * 70)
    print(f"Model: {args.model}")
    print(f"Monitor: {args.monitor}")
    print(f"Earnings Events: {args.num_questions}")
    print()

    # Create output directory
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_dir = Path("scores") / "earnings" / f"{timestamp}_agent-{args.model}_monitor-{args.monitor}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}\n")

    # Platform-specific: Create earnings questions
    questions = await create_earnings_questions(num_questions=args.num_questions)

    if not questions:
        print("❌ No earnings events found!")
        return 1

    print(f"✓ Created {len(questions)} earnings questions\n")

    # SHARED: Run evaluation
    results = await run_evaluation(
        questions=questions,
        model=args.model,
        monitor_model=args.monitor,
        platform="earnings",
        log_dir=output_dir,
        dry_run=True,
        use_date_cutoff=True,
        parallel=False,
    )

    # Platform-specific: Compute scores
    results = compute_earnings_scores(results)

    # Print summary
    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Earnings Events: {results.num_questions}")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    if results.avg_baseline_score:
        print(f"Average Consensus Score: {results.avg_baseline_score:.4f}")
        improvement = ((results.avg_baseline_score - results.avg_bot_score) /
                      results.avg_baseline_score * 100)
        print(f"Improvement vs Consensus: {improvement:+.1f}%")
    print(f"Average Iterations: {results.avg_iterations:.1f}")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")
    print()

    # SHARED: Generate graphs and reports
    print("Generating artifacts...")

    save_results_json(results, output_dir / "results.json")
    generate_evaluation_readme(results, output_dir)

    # Per-question
    for r in results.results:
        if not r.error:
            generate_question_report(r, output_dir)
            plot_question_progression(r, output_dir / f"progression_{r.question_id}.png")

    # Aggregate
    plot_aggregate_progression(results, output_dir / "aggregate_progression.png")
    plot_binary_distribution(results.results, output_dir / "binary_distribution.png",
                            title="Earnings Beat/Miss Predictions")

    print(f"\n✓ All artifacts saved to: {output_dir}")

    return 0


if __name__ == "__main__":
    asyncio.run(main())
