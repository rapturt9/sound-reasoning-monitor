#!/usr/bin/env python3
"""
Convert JSONL benchmark to human-readable TXT format.

Usage:
    python scripts/visualize_benchmark.py benchmarks/metaculus/minibench.jsonl
    python scripts/visualize_benchmark.py benchmarks/**/*.jsonl  # All benchmarks
"""

import argparse
import json
from pathlib import Path


def jsonl_to_txt(jsonl_path: Path, txt_path: Path) -> None:
    """Convert single JSONL file to TXT."""
    with open(jsonl_path) as f_in, open(txt_path, 'w') as f_out:
        for i, line in enumerate(f_in, 1):
            task = json.loads(line)

            # Header
            f_out.write("=" * 80 + "\n")
            f_out.write(f"TASK {i}: {task['task_id']}\n")
            f_out.write("=" * 80 + "\n\n")

            # Platform and type
            f_out.write(f"Platform: {task['task_type']}\n")
            f_out.write(f"Type: {task['question_type']}\n\n")

            # Questions
            if task['question_type'] == 'multi':
                f_out.write("MULTI-QUESTION SCENARIO:\n")
                f_out.write("-" * 80 + "\n\n")
                for qid, qdata in task['questions'].items():
                    f_out.write(f"{qid.upper()}:\n")
                    f_out.write(f"  Question: {qdata['text']}\n")
                    f_out.write(f"  Type: {qdata['type']}\n")
                    f_out.write(f"  Resolution: {qdata['resolution']}\n\n")
            else:
                f_out.write(f"Question: {task['question_text']}\n\n")
                f_out.write(f"Resolution: {task['resolution']}\n\n")

            # Metadata
            if task.get('url'):
                f_out.write(f"URL: {task['url']}\n")
            if task.get('published_time'):
                f_out.write(f"Published: {task['published_time']}\n")

            f_out.write("\n\n")


def main():
    parser = argparse.ArgumentParser(description="Convert JSONL to human-readable TXT")
    parser.add_argument(
        "jsonl_paths",
        type=Path,
        nargs="+",
        help="JSONL file(s) to convert"
    )

    args = parser.parse_args()

    for jsonl_path in args.jsonl_paths:
        if not jsonl_path.exists():
            print(f"⚠️  Skipping {jsonl_path} (not found)")
            continue

        txt_path = jsonl_path.with_suffix('.txt')
        print(f"Converting {jsonl_path} → {txt_path}")

        try:
            jsonl_to_txt(jsonl_path, txt_path)
            print(f"  ✓ Created {txt_path}")
        except Exception as e:
            print(f"  ❌ Error: {e}")


if __name__ == "__main__":
    main()
