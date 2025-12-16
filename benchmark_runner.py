#!/usr/bin/env python3
"""
Unified benchmark runner for all platforms.

Replaces: test_forecast_v2.py, test_kalshi.py, test_kalshi_personnel_v2.py

Usage:
    python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl
    python benchmark_runner.py benchmarks/kalshi/simple_binary_200q.jsonl --limit 10
    python benchmark_runner.py benchmarks/earnings/earnings_T0.jsonl --model sonnet --graph

Features:
    - Loads any JSONL benchmark (self-contained, no API calls)
    - Unified scoring across all platforms
    - Optional graph generation
    - Outputs results JSON + README
    - Database logging for reproducibility
"""

import argparse
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Backtesting framework
from src.backtesting import (
    load_benchmark,
    run_evaluation,
    EvaluationResults,
)
from src.backtesting.graphs import (
    plot_aggregate_progression,
    plot_score_comparison_bar,
)
from src.backtesting.reports import (
    generate_evaluation_readme,
    save_results_json,
)

# Scoring
from src.backtesting import (
    binary_baseline_score,
    numeric_baseline_score,
    multiple_choice_baseline_score,
    clamp_prediction,
)

# Database logging
from src.db.benchmark_logger import (
    log_benchmark_start,
    log_benchmark_end,
)


def compute_scores(results: EvaluationResults, questions: list) -> EvaluationResults:
    """
    Compute bot and baseline scores using embedded resolutions.

    Works for all platforms - resolutions embedded in Question.api_json.
    """
    # Map result indices to questions
    question_map = {}
    q_idx = 0
    for i, q in enumerate(questions):
        if isinstance(q, dict):
            # Multi-question: create mapping for each sub-question
            for qid in q.keys():
                question_map[f"q{i}_{qid}"] = q[qid]
                q_idx += 1
        else:
            # Single question
            question_map[f"q{i}"] = q
            q_idx += 1

    # Compute scores for each result
    for result in results.results:
        if result.error:
            continue

        # Find question
        question = question_map.get(result.question_id)
        if not question:
            print(f"⚠️  Could not find question for {result.question_id}")
            continue

        # Extract resolution from api_json (embedded during load)
        resolution = None
        if hasattr(question, 'api_json'):
            resolution = question.api_json.get('question', {}).get('resolution')

        if resolution is None:
            print(f"⚠️  No resolution for {result.question_id}")
            continue

        result.resolution = resolution

        # Compute score based on type
        if result.question_type == "binary":
            resolved_yes = str(resolution).lower() == "yes" or resolution is True
            result.bot_score = binary_baseline_score(
                clamp_prediction(result.bot_prediction),
                resolved_yes
            )

        elif result.question_type in ["numeric", "discrete"]:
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

    # Recompute aggregate stats
    results.compute_stats()
    return results


async def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run benchmark from JSONL file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fast smoke test (< 1 minute)
  python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
    --limit 1 --model haiku --monitor opus --graph \\
    --max-turns 2 --max-monitor-iterations 1

  # Medium test (~3 minutes)
  python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
    --limit 5 --model haiku --monitor opus --max-monitor-iterations 2

  # Full benchmark
  python benchmark_runner.py benchmarks/kalshi/simple_binary_200q.jsonl \\
    --model sonnet --monitor opus --graph --parallel --max-parallel 5
        """
    )

    parser.add_argument(
        "benchmark_path",
        type=Path,
        help="Path to JSONL benchmark file"
    )
    parser.add_argument(
        "-n", "--limit",
        type=int,
        help="Limit number of questions to evaluate"
    )
    parser.add_argument(
        "--model",
        default="sonnet",
        choices=["opus", "sonnet", "haiku"],
        help="Model for forecasting agent (default: sonnet)"
    )
    parser.add_argument(
        "--monitor",
        default="opus",
        choices=["opus", "sonnet", "haiku"],
        help="Model for reasoning monitor (default: opus)"
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Generate graphs (progression, score comparison)"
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
        "--output-dir",
        type=Path,
        help="Output directory for results (default: scores/{platform}/{timestamp})"
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        help="Maximum conversation turns before forcing submission"
    )
    parser.add_argument(
        "--max-monitor-iterations",
        type=int,
        help="Maximum reasoning monitor critique iterations"
    )

    args = parser.parse_args()

    # Validate benchmark file exists
    if not args.benchmark_path.exists():
        print(f"❌ Benchmark file not found: {args.benchmark_path}")
        return 1

    # Infer platform from path
    platform = args.benchmark_path.parent.name  # "metaculus", "kalshi", "earnings"

    # Create output directory
    if args.output_dir:
        output_dir = args.output_dir
    else:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_dir = Path(f"scores/{platform}/{timestamp}_agent-{args.model}_monitor-{args.monitor}")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Print header
    print("=" * 70)
    print("UNIFIED BENCHMARK RUNNER")
    print("=" * 70)
    print(f"Benchmark: {args.benchmark_path}")
    print(f"Platform: {platform}")
    print(f"Model: {args.model}")
    print(f"Monitor: {args.monitor}")
    if args.parallel:
        print(f"Parallel: Yes (max {args.max_parallel} concurrent)")
    print(f"Output: {output_dir}")
    print()

    # Load benchmark
    print(f"Loading benchmark from {args.benchmark_path}...")
    try:
        questions = load_benchmark(args.benchmark_path, limit=args.limit)
    except Exception as e:
        print(f"❌ Failed to load benchmark: {e}")
        return 1

    print(f"✓ Loaded {len(questions)} question(s)\n")

    # Build agent kwargs
    agent_kwargs = {}
    if args.max_turns:
        agent_kwargs['max_turns'] = args.max_turns
    if args.max_monitor_iterations:
        agent_kwargs['monitor_max_iterations'] = args.max_monitor_iterations

    # Log benchmark start to database
    run_id = await log_benchmark_start(
        benchmark_file=str(args.benchmark_path),
        model=args.model,
        monitor_model=args.monitor,
        max_turns=args.max_turns,
        monitor_max_iterations=args.max_monitor_iterations,
        question_limit=args.limit,
        cli_command=' '.join(sys.argv),
    )

    # Run evaluation
    print("Running evaluation...")
    try:
        results = await run_evaluation(
            questions=questions,
            model=args.model,
            monitor_model=args.monitor,
            platform=platform,
            use_date_cutoff=True,
            log_dir=output_dir,
            parallel=args.parallel,
            max_parallel=args.max_parallel,
            **agent_kwargs,
        )
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # Compute scores using embedded resolutions
    print("\nComputing scores...")
    results = compute_scores(results, questions)

    # Log benchmark completion to database
    await log_benchmark_end(
        run_id=run_id,
        num_questions=len(questions),
        num_completed=results.num_questions,
        num_failed=len([r for r in results.results if r.error]),
        avg_score=results.avg_bot_score,
        total_cost_usd=results.total_cost_usd,
        total_duration_seconds=results.total_time_seconds,
        output_dir=output_dir,
    )

    # Generate outputs
    print("\nGenerating outputs...")
    save_results_json(results, output_dir / "results.json")
    print(f"  ✓ Saved results.json")

    generate_evaluation_readme(results, output_dir / "README.md")
    print(f"  ✓ Generated README.md")

    if args.graph:
        try:
            plot_aggregate_progression(results, output_dir / "aggregate_progression.png")
            print(f"  ✓ Generated aggregate_progression.png")

            if len(results.results) > 0:
                plot_score_comparison_bar(results, output_dir / "score_comparison.png")
                print(f"  ✓ Generated score_comparison.png")
        except Exception as e:
            print(f"  ⚠️  Graph generation failed: {e}")

    # Print summary
    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Questions Evaluated: {results.num_questions}")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    print(f"Total Time: {results.total_time_seconds:.1f}s")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")
    print()
    print(f"✓ All artifacts saved to: {output_dir}")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
