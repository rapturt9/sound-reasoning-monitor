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
from typing import Optional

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
    save_results_csv,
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

# Git utilities
from src.utils.git import get_commit_hash

# Betting integration
from src.backtesting.betting_integration import (
    run_betting_analysis,
    append_betting_to_readme,
)


async def compute_scores(
    results: EvaluationResults,
    questions: list,
    run_id: Optional[str] = None,
) -> EvaluationResults:
    """
    Compute bot and baseline scores using embedded resolutions.

    Works for all platforms - resolutions embedded in Question.api_json.
    Updates database if run_id provided.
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
        question_task_id = None
        if hasattr(question, 'api_json'):
            resolution = question.api_json.get('question', {}).get('resolution')
            question_task_id = question.api_json.get('question', {}).get('question_id')

        if resolution is None:
            print(f"⚠️  No resolution for {result.question_id}")
            continue

        result.resolution = resolution

        # Compute score based on type
        scoring_method = None
        if result.question_type == "binary":
            resolved_yes = str(resolution).lower() == "yes" or resolution is True
            result.bot_score = binary_baseline_score(
                clamp_prediction(result.bot_prediction),
                resolved_yes
            )
            scoring_method = "brier"

        elif result.question_type in ["numeric", "discrete"]:
            if isinstance(result.bot_prediction, dict):
                result.bot_score = numeric_baseline_score(
                    result.bot_prediction,
                    float(resolution),
                    question.lower_bound,
                    question.upper_bound,
                )
                scoring_method = "continuous_log"

        elif result.question_type == "multiple_choice":
            if isinstance(result.bot_prediction, dict) and resolution:
                result.bot_score = multiple_choice_baseline_score(
                    result.bot_prediction,
                    str(resolution)
                )
                scoring_method = "categorical_log"

        # Update database if run_id provided
        if run_id and question_task_id and scoring_method:
            try:
                from src.db.evaluation import get_forecast_by_question_task_id, update_forecast_score

                forecast = await get_forecast_by_question_task_id(
                    question_task_id=question_task_id,
                    benchmark_run_id=run_id,
                )
                if forecast:
                    await update_forecast_score(
                        forecast_id=forecast['forecast_id'],
                        score=result.bot_score,
                        scoring_method=scoring_method,
                    )
            except Exception as e:
                print(f"[DB] Warning: Failed to update forecast score: {e}")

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
        help="Generate graphs (progression, score comparison)",
        default=True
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

    # Betting configuration
    parser.add_argument(
        "--betting-bankroll",
        type=float,
        default=10000.0,
        help="Initial betting bankroll in USD (default: 10000)"
    )
    parser.add_argument(
        "--betting-kelly-fraction",
        type=float,
        default=0.25,
        help="Kelly criterion fraction, 0.25 = quarter Kelly (default: 0.25)"
    )
    parser.add_argument(
        "--betting-min-edge",
        type=float,
        default=0.05,
        help="Minimum edge required to place bet, 0.05 = 5%% (default: 0.05)"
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

        # Note: grouping happens in evaluator.run_evaluation()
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

    # Get current git commit hash
    commit_hash = get_commit_hash()
    if commit_hash:
        print(f"Git commit: {commit_hash}")

    # Build config dict for database logging
    config_dict = {
        "platform": platform,
        "parallel": args.parallel,
        "max_parallel": args.max_parallel,
        "use_date_cutoff": True,
        "agent_kwargs": agent_kwargs,
    }

    # Log benchmark start to database
    run_id = await log_benchmark_start(
        benchmark_file=str(args.benchmark_path),
        model=args.model,
        monitor_model=args.monitor,
        max_turns=args.max_turns,
        monitor_max_iterations=args.max_monitor_iterations,
        question_limit=args.limit,
        cli_command=' '.join(sys.argv),
        commit_hash=commit_hash,
        config_dict=config_dict,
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
            commit_hash=commit_hash,
            benchmark_run_id=run_id,
            **agent_kwargs,
        )
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Evaluation failed: {error_msg}")
        import traceback
        traceback.print_exc()

        # Log failure to database
        if run_id:
            await log_benchmark_end(
                run_id=run_id,
                num_questions=len(questions),
                num_completed=0,
                num_failed=len(questions),
                avg_score=0.0,
                total_cost_usd=0.0,
                total_duration_seconds=0.0,
                output_dir=output_dir,
                status='failed',
                error_message=error_msg,
            )

        return 1

    # Compute scores using embedded resolutions
    print("\nComputing scores...")
    results = await compute_scores(results, questions, run_id=run_id)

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

    save_results_csv(results, output_dir / "results.csv")
    print(f"  ✓ Saved results.csv")

    # Run betting simulation (Kalshi/News Casting only)
    betting_metrics = None
    print(f"\nChecking if betting simulation should run for platform: {platform}")
    try:
        betting_metrics = run_betting_analysis(
            results_json_path=output_dir / "results.json",
            output_dir=output_dir,
            platform=platform,
            initial_bankroll=args.betting_bankroll,
            kelly_fraction=args.betting_kelly_fraction,
            min_edge=args.betting_min_edge,
        )

        if betting_metrics:
            print(f"  ✓ Betting simulation completed")
            print(f"     Total Bets: {betting_metrics['num_bets']}")
            print(f"     Win Rate: {betting_metrics['win_rate']:.1f}%")
            print(f"     P&L: ${betting_metrics['total_profit']:+,.2f}")
        else:
            print(f"  → Betting skipped (platform: {platform})")
    except Exception as e:
        print(f"  ⚠️  Betting error: {e}")
        import traceback
        traceback.print_exc()

    # Generate README (after betting so it can be appended)
    generate_evaluation_readme(results, output_dir / "README.md")
    print(f"  ✓ Generated README.md")

    # Append betting section to README if available
    if betting_metrics:
        append_betting_to_readme(output_dir, betting_metrics)
        print(f"  ✓ Appended betting section to README.md")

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
    print(f"Platform: {results.platform}")
    print(f"Questions Evaluated: {results.num_questions}")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    print(f"Total Time: {results.total_time_seconds:.1f}s")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")

    if betting_metrics:
        print("\nBETTING PERFORMANCE:")
        print(f"  Total Bets: {betting_metrics['num_bets']}")
        print(f"  Win Rate: {betting_metrics['win_rate']:.1f}%")
        print(f"  Portfolio P&L: ${betting_metrics['total_profit']:+,.2f}")
        print(f"  ROI: {betting_metrics['roi_pct']:+.1f}%")

    print()
    print(f"✓ All results saved to: {output_dir}")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
