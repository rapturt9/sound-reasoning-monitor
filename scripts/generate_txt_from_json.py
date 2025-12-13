#!/usr/bin/env python3
"""
Generate human-readable TXT files from JSON question files.

Converts JSON question files to detailed TXT format with:
- Full context and prediction setup
- All 3 questions with answer formats
- Ground truth section for evaluation

Input: questions/earnings_alpaca/*.json
Output: questions/earnings_alpaca/*.txt (parallel to JSON files)
"""

import json
from pathlib import Path
import logging
from typing import Dict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def format_question_as_txt(json_data: Dict) -> str:
    """
    Format a question JSON as human-readable TXT.

    Args:
        json_data: Question data from JSON file

    Returns:
        Formatted TXT string
    """
    metadata = json_data['metadata']
    context = json_data['context']
    questions = json_data['questions']
    ground_truth = json_data['ground_truth']

    # Build TXT content
    lines = []

    # Header and context (already formatted in JSON)
    lines.append(context)
    lines.append("")
    lines.append("=" * 80)
    lines.append("QUESTIONS (3 predictions for earnings day)")
    lines.append("=" * 80)
    lines.append("")

    # Question 1 (Binary)
    q1 = questions[0]
    lines.append(f"Question 1 (Binary):")
    lines.append(f"{q1['question']}")
    lines.append(f"[{q1['details']}]")
    lines.append("")

    # Question 2 (Numeric - High)
    q2 = questions[1]
    lines.append(f"Question 2 (Numeric - Distribution):")
    lines.append(f"{q2['question']}")
    lines.append(f"[{q2['details']}]")
    lines.append(f"[Answer format: 15 percentiles]")
    lines.append("")

    # Question 3 (Numeric - Next-day open)
    q3 = questions[2]
    lines.append(f"Question 3 (Numeric - Distribution):")
    lines.append(f"{q3['question']}")
    lines.append(f"[{q3['details']}]")
    lines.append(f"[Answer format: 15 percentiles]")
    lines.append("")

    # Ground truth section
    lines.append("=" * 80)
    lines.append("GROUND TRUTH (For Evaluation)")
    lines.append("=" * 80)
    lines.append("")

    lines.append(f"Q1 Direction: {ground_truth.get('q1_direction', 'N/A')}")
    lines.append(f"Q1 Outcome: {ground_truth.get('q1_outcome', 'N/A')} (UP=1, DOWN=0)")

    q1_price = ground_truth.get('q1_price_at_5pm')
    if q1_price is not None:
        lines.append(f"Q1 Price at 5:00 PM: ${q1_price:.2f}")
    else:
        lines.append(f"Q1 Price at 5:00 PM: N/A")

    lines.append("")

    q2_high = ground_truth.get('q2_after_hours_high')
    if q2_high is not None:
        lines.append(f"Q2 After-hours High (4h): ${q2_high:.2f}")
    else:
        lines.append(f"Q2 After-hours High (4h): N/A")

    lines.append("")

    q3_open = ground_truth.get('q3_next_day_open')
    if q3_open is not None:
        lines.append(f"Q3 Next-day Open: ${q3_open:.2f}")
    else:
        lines.append(f"Q3 Next-day Open: N/A")

    lines.append("")

    # Additional context
    consensus_eps = metadata.get('analyst_consensus_eps')
    if consensus_eps is not None:
        lines.append(f"Analyst consensus EPS: ${consensus_eps:.2f}")

    lines.append("")
    lines.append(f"Trading window from this forecast: {metadata['prediction_date']} to {metadata['earnings_date']}")
    lines.append(f"Data source: {metadata.get('data_source', 'Alpaca API')}")

    return "\n".join(lines)


def convert_json_to_txt(json_path: Path, txt_path: Path) -> bool:
    """
    Convert a single JSON file to TXT format.

    Args:
        json_path: Path to JSON file
        txt_path: Path to output TXT file

    Returns:
        True if successful, False otherwise
    """
    try:
        # Load JSON
        with open(json_path, 'r') as f:
            json_data = json.load(f)

        # Format as TXT
        txt_content = format_question_as_txt(json_data)

        # Save TXT
        with open(txt_path, 'w') as f:
            f.write(txt_content)

        return True

    except Exception as e:
        logger.error(f"Error converting {json_path.name}: {e}")
        return False


def main():
    """Generate TXT files from all JSON question files."""

    # Find all JSON question files
    questions_dir = Path(__file__).parent.parent / 'questions' / 'earnings_alpaca'

    if not questions_dir.exists():
        logger.error(f"Questions directory not found at {questions_dir}")
        logger.info("Please run generate_earnings_questions_alpaca.py first")
        return

    json_files = list(questions_dir.glob("*.json"))

    if not json_files:
        logger.warning(f"No JSON files found in {questions_dir}")
        logger.info("Please run generate_earnings_questions_alpaca.py first")
        return

    logger.info(f"Found {len(json_files)} JSON question files")
    logger.info(f"Generating TXT files...\n")

    # Convert each JSON to TXT
    success_count = 0

    for i, json_path in enumerate(json_files, 1):
        # Create TXT path (same name, different extension)
        txt_path = json_path.with_suffix('.txt')

        logger.info(f"[{i}/{len(json_files)}] Converting {json_path.name}...")

        if convert_json_to_txt(json_path, txt_path):
            success_count += 1
            logger.info(f"  ✓ Generated {txt_path.name}")
        else:
            logger.error(f"  ✗ Failed to convert {json_path.name}")

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Generated {success_count}/{len(json_files)} TXT files")
    logger.info(f"  Location: {questions_dir}")
    logger.info(f"  Format: Detailed TXT with context + ground truth")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
