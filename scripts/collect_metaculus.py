#!/usr/bin/env python3
"""
Collect Metaculus questions and create JSONL benchmark.

Uses MetaculusApi to fetch questions + resolutions from Metaculus API.
Creates self-contained JSONL file (no API calls needed during evaluation).

Usage:
    python scripts/collect_metaculus.py
    python scripts/collect_metaculus.py --output benchmarks/metaculus/custom.jsonl
"""

import argparse
import json
from pathlib import Path
from typing import List
from datetime import datetime

from forecasting_tools import MetaculusApi
from forecasting_tools import BinaryQuestion, NumericQuestion, MultipleChoiceQuestion

# Hardcoded URLs from test_forecast_v2.py (known resolved questions)
DEFAULT_URLS = [
    "https://www.metaculus.com/questions/40789",  # Numeric: DGS20 (20-year Treasury)
    "https://www.metaculus.com/questions/40790",  # Numeric: DGS7 (7-year Treasury)
    "https://www.metaculus.com/questions/40825",  # Binary: D stock
    "https://www.metaculus.com/questions/40834",  # Binary: UBER stock
    "https://www.metaculus.com/questions/40824",  # Binary: HIG stock
    "https://www.metaculus.com/questions/40817",  # Multiple choice: Jonathan Joss
    "https://www.metaculus.com/questions/40837",  # Multiple choice: Jasmine Crockett
    "https://www.metaculus.com/questions/40806",  # Binary: USB stock
    "https://www.metaculus.com/questions/40826",  # Binary: DOV stock
    "https://www.metaculus.com/questions/40794",  # Binary: VRTX stock
]


def get_question_type(question) -> str:
    """Get question type string."""
    if isinstance(question, BinaryQuestion):
        return "binary"
    elif isinstance(question, NumericQuestion):
        return "numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        return "multiple_choice"
    else:
        return "unknown"


def main():
    parser = argparse.ArgumentParser(description="Collect Metaculus questions to JSONL")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("benchmarks/metaculus/minibench_2025_11_24.jsonl"),
        help="Output JSONL path"
    )
    parser.add_argument(
        "--urls",
        nargs="+",
        help="Custom question URLs (default: hardcoded list)"
    )

    args = parser.parse_args()

    # Use custom URLs or default
    urls = args.urls if args.urls else DEFAULT_URLS

    # Create output directory
    args.output.parent.mkdir(parents=True, exist_ok=True)

    print(f"Collecting {len(urls)} Metaculus questions...")
    print(f"Output: {args.output}\n")

    collected = 0
    with open(args.output, 'w') as f:
        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] Fetching {url}...")

            try:
                # Fetch question from API
                q = MetaculusApi.get_question_by_url(url)

                # Extract resolution
                resolution = None
                if hasattr(q, 'api_json'):
                    resolution = q.api_json.get('question', {}).get('resolution')

                if resolution is None:
                    print(f"  ⚠️  Skipping - no resolution found")
                    continue

                # Build task dict
                task = {
                    "task_id": f"metaculus_{q.id_of_question}",
                    "task_type": "metaculus",
                    "question_type": get_question_type(q),
                    "question_text": q.question_text,
                    "resolution": resolution,
                    "url": url,
                }

                # Add published_time if available
                if hasattr(q, 'published_time') and q.published_time:
                    task["published_time"] = q.published_time.isoformat()

                # Add type-specific fields
                if hasattr(q, 'lower_bound'):
                    task["lower_bound"] = q.lower_bound
                    task["upper_bound"] = q.upper_bound
                    task["open_lower_bound"] = q.open_lower_bound
                    task["open_upper_bound"] = q.open_upper_bound

                elif hasattr(q, 'options'):
                    task["options"] = q.options

                # Write JSONL line
                f.write(json.dumps(task) + '\n')
                collected += 1
                print(f"  ✓ {task['question_type']}: {q.question_text[:60]}...")

            except Exception as e:
                print(f"  ❌ Error: {e}")

    print(f"\n✓ Collected {collected} questions")
    print(f"✓ Saved to {args.output}")


if __name__ == "__main__":
    main()
