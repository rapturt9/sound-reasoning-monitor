#!/usr/bin/env python3
"""
MiniBench Tournament Runner.

Fetches open questions from minibench, runs forecasts IN PARALLEL, and submits to Metaculus.
Designed to run every 20 minutes via GitHub Actions.

Features:
- Runs all questions in parallel for speed
- Skips already forecasted questions (using `already_forecasted` field)
- Supports Binary, Numeric, Multiple Choice, and Discrete questions
- Posts private comments with reasoning (required for competition)

Usage:
    python run_minibench.py                    # Run on unforecasted minibench questions
    python run_minibench.py --dry-run          # Don't submit to Metaculus
    python run_minibench.py --max-questions 3  # Limit questions per run
    python run_minibench.py --test-only        # Run on all 4 test questions (for testing)
"""

import asyncio
import os
import sys
import traceback
from pathlib import Path
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.metaculus import (
    MetaculusClient,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from src.agents.forecaster import ForecasterAgent
from forecasting_tools.data_models.questions import DiscreteQuestion


# Test questions covering all 4 question types
# Used with --test-only flag to verify all question types work
TEST_QUESTIONS = [
    "https://www.metaculus.com/questions/578/human-extinction-by-2100/",  # Binary - Human Extinction
    "https://www.metaculus.com/questions/14333/age-of-oldest-human-as-of-2100/",  # Numeric - Age of Oldest Human
    "https://www.metaculus.com/questions/22427/number-of-new-leading-ai-labs/",  # Multiple Choice - New Leading AI Labs
    "https://www.metaculus.com/c/diffusion-community/38880/how-many-us-labor-strikes-due-to-ai-in-2029/",  # Discrete - US Labor Strikes Due to AI
]


def get_question_type_name(question) -> str:
    """Get human-readable question type name."""
    if isinstance(question, BinaryQuestion):
        return "Binary"
    elif isinstance(question, DiscreteQuestion):
        return "Discrete"
    elif isinstance(question, NumericQuestion):
        return "Numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        return "MultipleChoice"
    else:
        return type(question).__name__


async def process_single_question(
    question,
    agent: ForecasterAgent,
    client: MetaculusClient,
    dry_run: bool,
    question_num: int,
    total_questions: int,
    use_date_cutoff: bool = False,
) -> dict:
    """
    Process a single question: forecast and submit.

    This function is designed to run in parallel with other questions.

    Args:
        use_date_cutoff: If True, filter searches to question's publish date (for backtesting).
                        If False, use current information (for live tournament questions).
    """
    q_type = get_question_type_name(question)
    q_text = question.question_text[:50] if question.question_text else "Unknown"

    print(f"\n[{question_num}/{total_questions}] Starting [{q_type}] {q_text}...")
    print(f"  URL: {question.page_url}")

    try:
        # Run forecast
        result = await agent.forecast(question, use_date_cutoff=use_date_cutoff)
        submission = result.metadata.get("submission", {})

        print(f"[{question_num}/{total_questions}] Forecast complete: {result.probability:.1%}")

        if dry_run:
            print(f"[{question_num}/{total_questions}] [DRY RUN] Would submit: {result.probability:.1%}")
            return {
                "url": question.page_url,
                "type": q_type,
                "probability": result.probability,
                "status": "dry_run",
                "reasoning": result.reasoning[:200] if result.reasoning else ""
            }

        # Submit based on question type
        try:
            if isinstance(question, BinaryQuestion):
                print(f"[{question_num}/{total_questions}] Submitting binary: {result.probability:.1%}")
                client.submit_binary_prediction(
                    question.id_of_question,
                    result.probability
                )

            elif isinstance(question, (NumericQuestion, DiscreteQuestion)):
                cdf_values = submission.get("cdf_values")
                if cdf_values:
                    print(f"[{question_num}/{total_questions}] Submitting numeric CDF ({len(cdf_values)} points)")
                    client.submit_numeric_prediction(
                        question.id_of_question,
                        cdf_values
                    )
                else:
                    print(f"[{question_num}/{total_questions}] Warning: No CDF values")

            elif isinstance(question, MultipleChoiceQuestion):
                options = submission.get("options")
                if options:
                    print(f"[{question_num}/{total_questions}] Submitting multiple choice")
                    client.submit_multiple_choice_prediction(
                        question.id_of_question,
                        options
                    )
                else:
                    print(f"[{question_num}/{total_questions}] Warning: No options")

            # Post private comment with reasoning
            comment = _build_comment(result, submission, q_type)
            client.post_comment(
                question.id_of_post,
                comment,
                is_private=True,
                included_forecast=True
            )

            print(f"[{question_num}/{total_questions}] Submitted successfully!")
            return {
                "url": question.page_url,
                "type": q_type,
                "probability": result.probability,
                "status": "submitted",
                "reasoning": result.reasoning[:200] if result.reasoning else ""
            }

        except Exception as submit_error:
            print(f"[{question_num}/{total_questions}] Submission error: {submit_error}")
            return {
                "url": question.page_url,
                "type": q_type,
                "probability": result.probability,
                "status": "submit_error",
                "error": str(submit_error)
            }

    except Exception as e:
        print(f"[{question_num}/{total_questions}] Forecast error: {e}")
        traceback.print_exc()
        return {
            "url": question.page_url,
            "type": q_type,
            "probability": None,
            "status": "error",
            "error": str(e)
        }


async def run_minibench(
    model: str = "sonnet",
    dry_run: bool = False,
    max_questions: int = 10,
    test_only: bool = False,
    parallel: bool = True,
) -> list[dict]:
    """
    Run forecasts on open minibench questions and submit to Metaculus.

    Questions are processed IN PARALLEL for speed.

    Args:
        model: Model to use ("sonnet", "opus", "haiku")
        dry_run: If True, don't submit to Metaculus
        max_questions: Maximum questions to process per run (default: 10)
        test_only: If True, run on all 4 test questions (ignores already_forecasted)
        parallel: Run questions in parallel (default True)

    Returns:
        List of results with question URL, prediction, and status
    """
    client = MetaculusClient()

    questions = []

    if test_only:
        # Test mode: run ALL test questions regardless of already_forecasted
        print("Running in TEST MODE - processing all 4 test questions")
        print("(Binary, Numeric, Multiple Choice, Discrete)")
        print()

        for url in TEST_QUESTIONS:
            try:
                q = client.get_question_by_url(url)
                q_type = get_question_type_name(q)
                print(f"  Fetched [{q_type}]: {url}")
                questions.append(q)
            except Exception as e:
                print(f"  Error fetching {url}: {e}")

        print(f"\nTest questions loaded: {len(questions)}")

    else:
        # Normal mode: fetch open minibench tournament questions
        print(f"[{datetime.now()}] Fetching open minibench questions...")
        try:
            questions = client.get_tournament_questions("minibench", open_only=True)
            print(f"Found {len(questions)} open questions")

            # Filter out already forecasted questions
            initial_count = len(questions)
            questions = [q for q in questions if not getattr(q, 'already_forecasted', False)]
            filtered = initial_count - len(questions)
            if filtered > 0:
                print(f"Filtered out {filtered} already forecasted questions")
            print(f"Remaining unforecasted: {len(questions)} questions")

        except Exception as e:
            print(f"Error fetching tournament questions: {e}")
            questions = []

    if not questions:
        print("No questions to process - exiting")
        return []

    # Limit questions per run (to stay within time limits)
    questions = questions[:max_questions]
    total = len(questions)

    print(f"\n{'='*60}")
    print(f"PROCESSING {total} QUESTIONS {'IN PARALLEL' if parallel else 'SEQUENTIALLY'}")
    print(f"{'='*60}")

    # Determine date cutoff mode:
    # - test_only=True -> use_date_cutoff=True (for backtesting with historical data)
    # - test_only=False -> use_date_cutoff=False (tournament needs current info)
    use_date_cutoff = test_only
    if use_date_cutoff:
        print("Date cutoff: ENABLED (backtesting mode - searches filtered to question publish date)")
    else:
        print("Date cutoff: DISABLED (tournament mode - using current information)")

    # Create tasks for parallel execution
    # Each question gets its own ForecasterAgent instance for isolation
    if parallel:
        tasks = []
        for i, question in enumerate(questions, 1):
            agent = ForecasterAgent(model=model)
            task = process_single_question(
                question=question,
                agent=agent,
                client=client,
                dry_run=dry_run,
                question_num=i,
                total_questions=total,
                use_date_cutoff=use_date_cutoff,
            )
            tasks.append(task)

        # Run all tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle any exceptions that were returned
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                q = questions[i]
                processed_results.append({
                    "url": q.page_url,
                    "type": get_question_type_name(q),
                    "probability": None,
                    "status": "error",
                    "error": str(result)
                })
            else:
                processed_results.append(result)
        results = processed_results
    else:
        # Sequential execution (for debugging)
        results = []
        agent = ForecasterAgent(model=model)
        for i, question in enumerate(questions, 1):
            result = await process_single_question(
                question=question,
                agent=agent,
                client=client,
                dry_run=dry_run,
                question_num=i,
                total_questions=total,
                use_date_cutoff=use_date_cutoff,
            )
            results.append(result)

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    submitted = sum(1 for r in results if r["status"] == "submitted")
    dry = sum(1 for r in results if r["status"] == "dry_run")
    errors = sum(1 for r in results if "error" in r["status"])
    print(f"Submitted: {submitted}, Dry Run: {dry}, Errors: {errors}, Total: {len(results)}")

    for r in results:
        if r["status"] == "submitted":
            icon = "OK"
        elif r["status"] == "dry_run":
            icon = "DRY"
        else:
            icon = "ERR"

        # Format probability based on question type
        prob_val = r.get('probability')
        q_type = r.get('type', '')
        if prob_val is None:
            prob = "N/A"
        elif q_type in ["Numeric", "Discrete"]:
            # For numeric/discrete, probability is actually the median value, not a percentage
            prob = f"median={prob_val:.1f}"
        else:
            prob = f"{prob_val:.1%}"
        print(f"  [{icon}] [{q_type}] {prob} - {r['url']}")
        if "error" in r:
            print(f"      Error: {r['error'][:80]}")

    return results


def _build_comment(result, submission: dict, q_type: str) -> str:
    """Build a private comment with forecast reasoning."""
    lines = []

    # Header with type-specific display
    if q_type == "Binary":
        lines.append(f"**Prediction**: {result.probability:.1%}")
    elif q_type in ["Numeric", "Discrete"]:
        percentiles = submission.get("percentiles", {})
        lines.append(f"**Median (50th percentile)**: {percentiles.get('50', 'N/A')}")
        lines.append(f"**10th-90th range**: [{percentiles.get('10', 'N/A')}, {percentiles.get('90', 'N/A')}]")
    elif q_type == "MultipleChoice":
        options = submission.get("options", {})
        most_likely = submission.get("most_likely_option", "N/A")
        lines.append(f"**Most likely**: {most_likely} ({submission.get('probability', 0):.1%})")
        lines.append(f"**All options**: {options}")

    lines.append(f"\n**Type**: {q_type}")
    lines.append(f"**Confidence**: {submission.get('confidence', 'medium')}")
    lines.append(f"\n**Summary**: {result.reasoning}")

    # Add detailed reasoning if available
    detailed = result.metadata.get("detailed_reasoning", "")
    if detailed and len(detailed) > len(result.reasoning) + 100:
        # Truncate detailed reasoning to fit Metaculus comment limits
        max_detail = 8000  # Metaculus has ~10k char limit
        if len(detailed) > max_detail:
            detailed = detailed[:max_detail] + "\n\n... [truncated]"
        lines.append(f"\n---\n\n## Detailed Analysis\n\n{detailed}")

    lines.append(f"\n---\n*Generated by sound-reasoning-monitor forecaster at {datetime.now().isoformat()}*")

    return "\n".join(lines)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run MiniBench forecaster")
    parser.add_argument(
        "--model",
        default="sonnet",
        choices=["sonnet", "opus", "haiku"],
        help="Model to use (default: sonnet)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't submit to Metaculus"
    )
    parser.add_argument(
        "--max-questions",
        type=int,
        default=10,
        help="Maximum questions to process per run (default: 10)"
    )
    parser.add_argument(
        "--test-only",
        action="store_true",
        help="Run on all 4 test questions (Binary, Numeric, MC, Discrete) regardless of already_forecasted"
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run questions sequentially instead of in parallel"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("MINIBENCH FORECASTER")
    print("=" * 60)
    print(f"Model: {args.model}")
    print(f"Dry run: {args.dry_run}")
    print(f"Max questions: {args.max_questions}")
    print(f"Test only: {args.test_only}")
    print(f"Parallel: {not args.sequential}")
    print()

    results = asyncio.run(run_minibench(
        model=args.model,
        dry_run=args.dry_run,
        max_questions=args.max_questions,
        test_only=args.test_only,
        parallel=not args.sequential,
    ))

    # Exit with error code if any failures
    errors = sum(1 for r in results if "error" in r["status"])
    sys.exit(1 if errors > 0 else 0)
