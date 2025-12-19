#!/usr/bin/env python3
"""
Read questions from JSONL and submit forecasts to Metaculus.

This script:
1. Reads questions from JSONL file
2. Reconstructs MetaculusQuestion objects
3. Runs forecaster on each question
4. Submits forecasts to Metaculus

Usage:
    python scripts/submit_forecasts_from_jsonl.py benchmarks/metaculus/unforecasted_minibench.jsonl
    python scripts/submit_forecasts_from_jsonl.py unforecasted.jsonl --dry-run
    python scripts/submit_forecasts_from_jsonl.py unforecasted.jsonl --max-questions 3
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.clients.metaculus import (
    MetaculusClient,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion
from src.agents.orchestrator import ForecasterAgent


def deserialize_question(q_dict: dict):
    """
    Reconstruct a MetaculusQuestion from serialized dict.

    Uses the stored api_json to reconstruct the original question object.
    """
    # Use the forecasting-tools method to reconstruct from API JSON
    from forecasting_tools import MetaculusApi

    api_json = q_dict["api_json"]
    question = MetaculusApi.build_question_from_api_json(api_json)

    return question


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
) -> dict:
    """Process a single question: forecast and submit."""
    q_type = get_question_type_name(question)
    q_text = question.question_text[:50] if question.question_text else "Unknown"

    print(f"\n[{question_num}/{total_questions}] Starting [{q_type}] {q_text}...")
    print(f"  URL: {question.page_url}")

    try:
        # Run forecast - uses current information (no date cutoff for live questions)
        result = await agent.run(
            question,
            use_date_cutoff=False,
            metaculus_client=client,
            dry_run=dry_run,
        )

        status = "dry_run" if dry_run else "submitted"
        print(f"  ✅ {status.upper()}: {result.probability}")

        return {
            "url": question.page_url,
            "type": q_type,
            "probability": result.probability,
            "status": status,
        }

    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return {
            "url": question.page_url,
            "type": q_type,
            "probability": None,
            "status": "error",
            "error": str(e),
        }


async def run_forecasts(
    jsonl_path: str,
    model: str = "opus",
    dry_run: bool = False,
    max_questions: Optional[int] = None,
    parallel: bool = True,
    monitor_model: str = "claude-opus-4-5",
    monitor_max_iterations: Optional[int] = None,
    monitor_tolerance: Optional[float] = None,
):
    """Run forecasts on questions from JSONL file."""
    # Load questions from JSONL
    print(f"Loading questions from {jsonl_path}...")
    questions = []
    with open(jsonl_path, 'r') as f:
        for line in f:
            q_dict = json.loads(line)
            question = deserialize_question(q_dict)
            questions.append(question)

    print(f"Loaded {len(questions)} questions")

    if not questions:
        print("No questions to process - exiting")
        return []

    # Limit if requested
    if max_questions:
        questions = questions[:max_questions]
        print(f"Limited to {len(questions)} questions")

    total = len(questions)

    # Initialize Metaculus client
    client = MetaculusClient()

    print(f"\n{'='*60}")
    print(f"PROCESSING {total} QUESTIONS {'IN PARALLEL' if parallel else 'SEQUENTIALLY'}")
    print(f"{'='*60}")

    # Process questions
    if parallel:
        tasks = []
        for i, question in enumerate(questions, 1):
            agent = ForecasterAgent(
                model=model,
                monitor_model=monitor_model,
                monitor_max_iterations=monitor_max_iterations,
                monitor_tolerance=monitor_tolerance,
            )
            task = process_single_question(
                question=question,
                agent=agent,
                client=client,
                dry_run=dry_run,
                question_num=i,
                total_questions=total,
            )
            tasks.append(task)

        # Run all in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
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
        # Sequential
        results = []
        agent = ForecasterAgent(
            model=model,
            monitor_model=monitor_model,
            monitor_max_iterations=monitor_max_iterations,
            monitor_tolerance=monitor_tolerance,
        )
        for i, question in enumerate(questions, 1):
            result = await process_single_question(
                question=question,
                agent=agent,
                client=client,
                dry_run=dry_run,
                question_num=i,
                total_questions=total,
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

        prob_val = r.get('probability')
        q_type = r.get('type', '')
        if prob_val is None:
            prob = "N/A"
        elif q_type in ["Numeric", "Discrete"]:
            prob = f"median={prob_val:.1f}"
        else:
            prob = f"{prob_val:.1%}"
        print(f"  [{icon}] [{q_type}] {prob} - {r['url']}")
        if "error" in r:
            print(f"      Error: {r['error'][:80]}")

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Submit forecasts from JSONL")
    parser.add_argument(
        "jsonl_path",
        type=str,
        help="Path to JSONL file with questions"
    )
    parser.add_argument(
        "--model",
        default="opus",
        help="Agent model (opus, sonnet, haiku, or full model ID)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't submit to Metaculus"
    )
    parser.add_argument(
        "--max-questions",
        type=int,
        default=None,
        help="Maximum questions to process"
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run questions sequentially instead of in parallel"
    )
    parser.add_argument(
        "--monitor-model",
        default="claude-opus-4-5",
        help="Model for reasoning monitor"
    )
    parser.add_argument(
        "--monitor-max-iterations",
        type=int,
        default=None,
        help="Max monitor iterations before auto-pass"
    )
    parser.add_argument(
        "--monitor-tolerance",
        type=float,
        default=None,
        help="Convergence tolerance as decimal (e.g., 0.02 = 2%%)"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("SUBMIT FORECASTS FROM JSONL")
    print("=" * 60)
    print(f"Input: {args.jsonl_path}")
    print(f"Agent model: {args.model}")
    print(f"Monitor model: {args.monitor_model}")
    print(f"Dry run: {args.dry_run}")
    print(f"Max questions: {args.max_questions or 'all'}")
    print(f"Parallel: {not args.sequential}")
    print()

    results = asyncio.run(run_forecasts(
        jsonl_path=args.jsonl_path,
        model=args.model,
        dry_run=args.dry_run,
        max_questions=args.max_questions,
        parallel=not args.sequential,
        monitor_model=args.monitor_model,
        monitor_max_iterations=args.monitor_max_iterations,
        monitor_tolerance=args.monitor_tolerance,
    ))

    # Exit with error code if any failures
    errors = sum(1 for r in results if "error" in r["status"])
    sys.exit(1 if errors > 0 else 0)
