#!/usr/bin/env python3
"""
Metaculus Forecaster Evaluation using Unified Framework.

Streamlined evaluation script using shared backtesting infrastructure.
All evaluation, scoring, graphing, and reporting is now platform-agnostic.

Usage:

python test_forecast_v2.py -n 1 --model haiku --graph --max-turns 1 --max-monitor-iterations 1

python test_forecast_v2.py -n 1 --model haiku --graph --max-turns 2 --max-monitor-iterations 1
"""

import argparse
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from forecasting_tools import MetaculusQuestion

# Shared framework
from src.backtesting import QuestionResult, EvaluationResults
from src.backtesting.evaluator import run_evaluation
from src.backtesting.graphs import (
    plot_question_progression,
    plot_aggregate_progression,
    plot_score_comparison_bar,
)
from src.backtesting.reports import (
    generate_question_report,
    generate_evaluation_readme,
    save_results_json,
)
from src.backtesting import compute_score, clamp_prediction
from src.clients.metaculus import MetaculusClient

# Load environment
load_dotenv()


# =============================================================================
# Metaculus-Specific: Question Fetching
# =============================================================================

async def get_evaluation_questions(num_questions: int = 10) -> List[MetaculusQuestion]:
    """
    Fetch resolved questions from Metaculus for evaluation.

    Platform-specific logic for Metaculus question selection.

    Args:
        num_questions: Number of questions to fetch

    Returns:
        List of MetaculusQuestion objects
    """
    from forecasting_tools import MetaculusApi

    # Hardcoded list of resolved questions for reproducibility
    # Same list as test_forecast.py for consistent evaluation
    question_urls = [
        # Numeric questions (continuous - Treasury yields)
        "https://www.metaculus.com/questions/40789",  # Treasury yield (DGS20)
        # Multiple choice questions
        "https://www.metaculus.com/questions/40817",  # Jonathan Joss Google Trends
        # Binary questions (stock price comparisons)
        "https://www.metaculus.com/questions/40825",  # D (Dominion Energy) stock
        "https://www.metaculus.com/questions/40834",  # UBER stock
        "https://www.metaculus.com/questions/40824",  # HIG (Hartford) stock
        "https://www.metaculus.com/questions/40806",  # USB (US Bancorp) stock
        "https://www.metaculus.com/questions/40826",  # DOV (Dover) stock
        "https://www.metaculus.com/questions/40794",  # VRTX stock
        # Numeric question (continuous - Treasury yield)
        "https://www.metaculus.com/questions/40790",  # Treasury yield (DGS7)
        "https://www.metaculus.com/questions/40837",  # Jasmine Crockett Google Trends
    ]

    urls_to_fetch = question_urls[:num_questions]
    print(f"Fetching {len(urls_to_fetch)} hardcoded evaluation questions...")

    questions = []
    for i, url in enumerate(urls_to_fetch, 1):
        try:
            # get_question_by_url is sync, not async
            q = MetaculusApi.get_question_by_url(url)
            questions.append(q)
            qtype = type(q).__name__.replace("Question", "").lower()
            print(f"  [{i}] {qtype}: {q.question_text[:60]}...")
        except Exception as e:
            print(f"  [{i}] ⚠️  Error fetching {url}: {e}")

    print(f"✓ Total fetched: {len(questions)} questions\n")
    return questions


# =============================================================================
# Metaculus-Specific: Score Computation
# =============================================================================

def compute_metaculus_scores(
    results: EvaluationResults,
    questions: List[MetaculusQuestion],
) -> EvaluationResults:
    """
    Compute bot and baseline scores for Metaculus questions.

    Platform-specific scoring logic using shared score functions.

    Args:
        results: EvaluationResults from evaluator
        questions: Original list of MetaculusQuestion objects

    Returns:
        Updated EvaluationResults with scores computed
    """
    from forecasting_tools import BinaryQuestion, NumericQuestion, MultipleChoiceQuestion
    from forecasting_tools.data_models.questions import DiscreteQuestion
    from src.backtesting import (
        binary_baseline_score,
        numeric_baseline_score,
        multiple_choice_baseline_score,
    )

    # Map result indices to questions (question_id is "q0", "q1", etc.)
    question_map = {}
    for idx, q in enumerate(questions):
        question_map[f"q{idx}"] = q

    for result in results.results:
        if result.error:
            continue

        # Get question from map
        question = question_map.get(result.question_id)
        if not question:
            print(f"⚠️  Could not find question for {result.question_id}")
            continue

        # Get resolution - try direct attribute first, then api_json
        resolution = getattr(question, 'resolution', None)
        if resolution is None and hasattr(question, 'api_json'):
            resolution = question.api_json.get('question', {}).get('resolution')

        if resolution is None:
            print(f"⚠️  No resolution for {result.question_id}")
            continue

        result.resolution = resolution

        # Compute bot score
        if result.question_type == "binary":
            # Binary resolutions are strings: "yes" or "no"
            resolved_yes = str(resolution).lower() == "yes"
            result.bot_score = binary_baseline_score(
                clamp_prediction(result.bot_prediction),
                resolved_yes
            )

            # Community baseline
            if hasattr(question, 'community_prediction_at_access_time'):
                result.community_prediction = question.community_prediction_at_access_time
                if result.community_prediction:
                    result.community_score = binary_baseline_score(
                        clamp_prediction(result.community_prediction),
                        resolved_yes
                    )

        elif result.question_type in ["numeric", "discrete"]:
            # Use percentiles to compute score
            if isinstance(result.bot_prediction, dict):
                result.bot_score = numeric_baseline_score(
                    result.bot_prediction,
                    float(resolution),
                    question.lower_bound,
                    question.upper_bound,
                )

        elif result.question_type == "multiple_choice":
            if isinstance(result.bot_prediction, dict) and resolution:
                result.bot_score = multiple_choice_baseline_score(
                    result.bot_prediction,
                    str(resolution)
                )

    # Recompute aggregate stats now that scores are populated
    results.compute_stats()

    return results


# =============================================================================
# Main Evaluation Flow
# =============================================================================

async def main():
    parser = argparse.ArgumentParser(
        description="Evaluate Metaculus Forecaster using unified framework"
    )
    parser.add_argument(
        "-n", "--num-questions",
        type=int,
        default=10,
        help="Number of questions to evaluate (default: 10)"
    )
    parser.add_argument(
        "--model",
        default="opus",
        help="Model to use: opus, sonnet, haiku"
    )
    parser.add_argument(
        "--monitor",
        default="claude-opus-4-5",
        help="Model for reasoning monitor (default: claude-opus-4-5)"
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Generate graphs and reports"
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Run questions in parallel (faster but more expensive)"
    )
    parser.add_argument(
        "--max-parallel",
        type=int,
        default=3,
        help="Maximum parallel tasks when --parallel is used (default: 3)"
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=None,
        help="Maximum conversation turns before forcing submission (optional, for testing)"
    )
    parser.add_argument(
        "--max-monitor-iterations",
        type=int,
        default=None,
        help="Maximum reasoning monitor critique iterations (default: 5)"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("METACULUS FORECASTER EVALUATION (Unified Framework)")
    print("=" * 70)
    print(f"Model: {args.model}")
    print(f"Monitor: {args.monitor}")
    print(f"Questions: {args.num_questions}")
    print()

    # Create output directory if graphing
    output_dir = None
    if args.graph:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        agent_safe = args.model.replace("/", "_")
        monitor_safe = args.monitor.replace("/", "_")
        output_dir = Path("scores") / "forecaster" / f"{timestamp}_agent-{agent_safe}_monitor-{monitor_safe}"
        output_dir.mkdir(parents=True, exist_ok=True)
        print(f"Output directory: {output_dir}\n")

    # Platform-specific: Fetch Metaculus questions
    questions = await get_evaluation_questions(num_questions=args.num_questions)

    if not questions:
        print("❌ No questions found!")
        return 1

    print(f"✓ Fetched {len(questions)} resolved questions\n")

    # SHARED: Run evaluation using unified framework
    # Build agent_kwargs from optional arguments
    agent_kwargs = {}
    if args.max_turns is not None:
        agent_kwargs["max_turns"] = args.max_turns
    if args.max_monitor_iterations is not None:
        agent_kwargs["monitor_max_iterations"] = args.max_monitor_iterations

    results = await run_evaluation(
        questions=questions,
        model=args.model,
        monitor_model=args.monitor,
        platform="metaculus",
        log_dir=output_dir,
        dry_run=False,
        use_date_cutoff=True,  # Backtesting mode
        parallel=args.parallel,
        max_parallel=args.max_parallel,
        **agent_kwargs,
    )

    # Platform-specific: Compute scores (needs resolution data)
    results = compute_metaculus_scores(results, questions)

    # Print summary
    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Questions Evaluated: {results.num_questions}")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    if results.avg_baseline_score:
        print(f"Average Baseline Score: {results.avg_baseline_score:.4f}")
        improvement = ((results.avg_baseline_score - results.avg_bot_score) /
                      results.avg_baseline_score * 100)
        print(f"Improvement: {improvement:+.1f}%")
    print(f"Average Iterations: {results.avg_iterations:.1f}")
    print(f"Total Time: {results.total_time_seconds:.1f}s")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")
    print()

    # SHARED: Generate graphs and reports
    if args.graph and output_dir:
        print("Generating artifacts...")

        # Save JSON results
        save_results_json(results, output_dir / "results.json")

        # Generate README
        generate_evaluation_readme(results, output_dir)

        # Per-question reports and progression graphs
        for r in results.results:
            if not r.error:
                generate_question_report(r, output_dir)
                plot_question_progression(r, output_dir / f"progression_{r.question_id}.png")

        # Aggregate graphs
        plot_aggregate_progression(results, output_dir / "aggregate_progression.png")
        if results.avg_baseline_score:
            plot_score_comparison_bar(results, output_dir / "score_comparison.png")

        print(f"\n✓ All artifacts saved to: {output_dir}")

    return 0


if __name__ == "__main__":
    asyncio.run(main())
