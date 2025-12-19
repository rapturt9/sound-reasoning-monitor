#!/usr/bin/env python3
"""
Fetch unforecasted MiniBench questions and save to JSONL.

This script:
1. Fetches all open minibench questions from Metaculus
2. Filters out already forecasted ones
3. Saves unforecasted questions to JSONL file

Usage:
    python scripts/fetch_unforecasted_questions.py
    python scripts/fetch_unforecasted_questions.py --output benchmarks/metaculus/unforecasted.jsonl
    python scripts/fetch_unforecasted_questions.py --max-questions 5
"""

import json
import sys
from pathlib import Path
from typing import List
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.clients.metaculus import MetaculusClient
from forecasting_tools import MetaculusQuestion


def serialize_question(question: MetaculusQuestion) -> dict:
    """
    Serialize a MetaculusQuestion to a dict for JSONL storage.

    Uses the question's built-in serialization from forecasting-tools.
    """
    # Get the question's dict representation
    q_dict = {
        "page_url": question.page_url,
        "question_text": question.question_text,
        "resolution_criteria": getattr(question, "resolution_criteria", ""),
        "fine_print": getattr(question, "fine_print", ""),
        "background_info": getattr(question, "background_info", ""),
        "id_of_post": question.id_of_post,
        "api_json": question.api_json,  # Store full API response for reconstruction
        "already_forecasted": getattr(question, "already_forecasted", False),
    }

    return q_dict


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Fetch unforecasted minibench questions")
    parser.add_argument(
        "--output",
        type=str,
        default="benchmarks/metaculus/unforecasted_minibench.jsonl",
        help="Output JSONL file path"
    )
    parser.add_argument(
        "--max-questions",
        type=int,
        default=None,
        help="Maximum questions to fetch (default: all)"
    )
    parser.add_argument(
        "--include-forecasted",
        action="store_true",
        help="Include already forecasted questions"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("FETCHING UNFORECASTED MINIBENCH QUESTIONS")
    print("=" * 60)
    print(f"Output: {args.output}")
    print(f"Max questions: {args.max_questions or 'all'}")
    print(f"Include forecasted: {args.include_forecasted}")
    print()

    # Initialize client
    client = MetaculusClient()

    # Fetch open questions
    print(f"[{datetime.now()}] Fetching open minibench questions...")
    try:
        questions = client.get_tournament_questions("minibench", open_only=True)
        print(f"Found {len(questions)} open questions")
    except Exception as e:
        print(f"Error fetching questions: {e}")
        sys.exit(1)

    # Filter forecasted questions unless explicitly included
    if not args.include_forecasted:
        initial_count = len(questions)
        questions = [q for q in questions if not getattr(q, 'already_forecasted', False)]
        filtered = initial_count - len(questions)
        if filtered > 0:
            print(f"Filtered out {filtered} already forecasted questions")
        print(f"Remaining unforecasted: {len(questions)}")

    # Limit if requested
    if args.max_questions:
        questions = questions[:args.max_questions]
        print(f"Limited to {len(questions)} questions")

    if not questions:
        print("No questions to save - exiting")
        sys.exit(0)

    # Save to JSONL
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"\nSaving {len(questions)} questions to {output_path}...")
    with open(output_path, 'w') as f:
        for question in questions:
            q_dict = serialize_question(question)
            f.write(json.dumps(q_dict) + '\n')

    print(f"✅ Saved {len(questions)} questions to {output_path}")
    print("\nQuestion types:")
    from collections import Counter
    type_counts = Counter([type(q).__name__ for q in questions])
    for qtype, count in type_counts.most_common():
        print(f"  {qtype}: {count}")


if __name__ == "__main__":
    main()
