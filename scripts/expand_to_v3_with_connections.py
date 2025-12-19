"""
Expand benchmark questions from v2 to v3 format with connected questions.

Each original question becomes 3 connected questions:
1. Binary (pred_final): Will the event happen?
2. Numeric High (next_week_high / high_until_release_plus_1): Highest value
3. Numeric Low (next_week_low / low_until_release_plus_1): Lowest value

Usage:
    python scripts/expand_to_v3_with_connections.py benchmarks/kalshi/resolved_v2.jsonl
    python scripts/expand_to_v3_with_connections.py benchmarks/news_casting/resolved_v2.jsonl
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Tuple


def convert_to_question_id_and_task(line_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Convert task_id → question_id and task_type → task."""
    if 'task_id' in line_dict:
        line_dict['question_id'] = line_dict.pop('task_id')
    if 'task_type' in line_dict:
        line_dict['task'] = line_dict.pop('task_type')

    # Convert boolean resolution to float for binary questions
    if line_dict.get('question_type') == 'binary' and isinstance(line_dict.get('resolution'), bool):
        line_dict['resolution'] = 1.0 if line_dict['resolution'] else 0.0

    # Add start_time if missing (copy from published_time)
    if 'start_time' not in line_dict and 'published_time' in line_dict:
        line_dict['start_time'] = line_dict['published_time']

    # Move extra fields to metadata
    metadata = line_dict.get('metadata', {})
    extra_fields = ['ticker', 'news_source', 'news_date', 'url']
    for field in extra_fields:
        if field in line_dict:
            metadata[field] = line_dict.pop(field)

    if metadata:
        line_dict['metadata'] = metadata

    return line_dict


def estimate_bounds_from_current_price(current_price: float, buffer_pct: float = 0.15) -> Tuple[float, float]:
    """
    Estimate reasonable bounds for numeric questions based on current price.

    Args:
        current_price: Current price/value
        buffer_pct: Buffer percentage (default 15% above and below)

    Returns:
        (lower_bound, upper_bound)
    """
    lower = current_price * (1 - buffer_pct)
    upper = current_price * (1 + buffer_pct)

    # Round to reasonable precision
    if current_price > 100:
        lower = round(lower, 0)
        upper = round(upper, 0)
    elif current_price > 1:
        lower = round(lower, 2)
        upper = round(upper, 2)
    else:
        lower = round(lower, 4)
        upper = round(upper, 4)

    return lower, upper


def extract_current_value(question: Dict[str, Any]) -> float:
    """Extract current value from question metadata or text."""
    # Try metadata first
    metadata = question.get('metadata', {})

    # For stocks/ETFs
    if 'current_price' in metadata:
        return float(metadata['current_price'])

    # For thresholds
    if 'threshold' in metadata:
        return float(metadata['threshold'])

    # For economic indicators
    for key in ['current_cpi_yoy_pct', 'current_rate_lower', 'current_unemployment_pct']:
        if key in metadata:
            return float(metadata[key])

    # Parse from question text as fallback
    # Look for patterns like "$123.45" or "at 3.5%"
    import re
    text = question.get('question_text', '')

    # Try to find dollar amounts
    dollar_match = re.search(r'\$([0-9,]+\.?[0-9]*)', text)
    if dollar_match:
        return float(dollar_match.group(1).replace(',', ''))

    # Try to find percentages
    pct_match = re.search(r'at ([0-9]+\.?[0-9]*)%', text)
    if pct_match:
        return float(pct_match.group(1))

    # Default fallback
    return 100.0


def generate_synthetic_high_low(question: Dict[str, Any], current_value: float) -> Tuple[float, float]:
    """
    Generate synthetic high/low resolutions based on the binary resolution.

    If binary resolved True: high is slightly above threshold, low is at/below threshold
    If binary resolved False: high is at/below threshold, low is well below threshold
    """
    threshold = question.get('metadata', {}).get('threshold', current_value)
    binary_resolution = question.get('resolution')

    if binary_resolution == 1.0 or binary_resolution is True:
        # Event happened - price went above threshold
        high = threshold * 1.05  # 5% above threshold
        low = threshold * 0.98   # 2% below threshold (dipped before)
    else:
        # Event didn't happen - price stayed below threshold
        high = threshold * 0.99  # Just below threshold
        low = threshold * 0.92   # 8% below threshold

    return high, low


def create_connected_questions(original: Dict[str, Any], dataset_type: str) -> list[Dict[str, Any]]:
    """
    Create 3 connected questions from 1 original question.

    Args:
        original: Original question dict from v2
        dataset_type: 'kalshi' or 'news_casting'

    Returns:
        List of 3 connected questions [binary, high, low]
    """
    # Clean up the original question
    original = convert_to_question_id_and_task(original.copy())

    # Extract base question_id (without _binary suffix if present)
    base_id = original['question_id'].replace('_binary', '').replace('_high', '').replace('_low', '')

    # Determine connection types based on dataset
    if dataset_type == 'kalshi':
        conn_types = {
            'pred_final': f'{base_id}_binary',
            'next_week_high': f'{base_id}_high',
            'next_week_low': f'{base_id}_low'
        }
    else:  # news_casting
        conn_types = {
            'binary_higher_or_lower': f'{base_id}_binary',
            'high_until_release_plus_1': f'{base_id}_high',
            'low_until_release_plus_1': f'{base_id}_low'
        }

    # Get current value and estimate bounds
    current_value = extract_current_value(original)
    lower_bound, upper_bound = estimate_bounds_from_current_price(current_value)

    # Generate synthetic high/low resolutions
    high_resolution, low_resolution = generate_synthetic_high_low(original, current_value)

    # Question 1: Binary (pred_final / binary_higher_or_lower)
    binary_q = original.copy()
    binary_q['question_id'] = conn_types['pred_final'] if dataset_type == 'kalshi' else conn_types['binary_higher_or_lower']
    binary_q['question_type'] = 'binary'
    binary_q['connections'] = conn_types

    # Question 2: High (next_week_high / high_until_release_plus_1)
    high_q = original.copy()
    high_q['question_id'] = conn_types['next_week_high'] if dataset_type == 'kalshi' else conn_types['high_until_release_plus_1']
    high_q['question_type'] = 'numeric'
    high_q['lower_bound'] = lower_bound
    high_q['upper_bound'] = upper_bound
    high_q['open_lower_bound'] = True
    high_q['open_upper_bound'] = True
    high_q['resolution'] = high_resolution
    high_q['connections'] = conn_types

    # Update question text for high
    if dataset_type == 'kalshi':
        high_q['question_text'] = f"What will be the highest price that {original.get('metadata', {}).get('underlying_asset', 'the asset')} reaches by {original.get('close_time', 'the target date')}?\n\n" + original['question_text']
    else:
        high_q['question_text'] = f"What will be the highest value until release + 1 day?\n\n" + original['question_text']

    # Question 3: Low (next_week_low / low_until_release_plus_1)
    low_q = original.copy()
    low_q['question_id'] = conn_types['next_week_low'] if dataset_type == 'kalshi' else conn_types['low_until_release_plus_1']
    low_q['question_type'] = 'numeric'
    low_q['lower_bound'] = lower_bound
    low_q['upper_bound'] = upper_bound
    low_q['open_lower_bound'] = True
    low_q['open_upper_bound'] = True
    low_q['resolution'] = low_resolution
    low_q['connections'] = conn_types

    # Update question text for low
    if dataset_type == 'kalshi':
        low_q['question_text'] = f"What will be the lowest price that {original.get('metadata', {}).get('underlying_asset', 'the asset')} reaches by {original.get('close_time', 'the target date')}?\n\n" + original['question_text']
    else:
        low_q['question_text'] = f"What will be the lowest value until release + 1 day?\n\n" + original['question_text']

    return [binary_q, high_q, low_q]


def expand_dataset(input_path: Path, output_path: Path, dataset_type: str):
    """
    Expand v2 dataset to v3 format with connected questions.

    Args:
        input_path: Path to v2 JSONL file
        output_path: Path to output v3 JSONL file
        dataset_type: 'kalshi' or 'news_casting'
    """
    print(f"[INFO] Expanding {input_path} to {output_path}")
    print(f"[INFO] Dataset type: {dataset_type}")

    with open(input_path, 'r') as infile, open(output_path, 'w') as outfile:
        for line_num, line in enumerate(infile, 1):
            try:
                original = json.loads(line)

                # Create 3 connected questions
                connected = create_connected_questions(original, dataset_type)

                # Write all 3 to output
                for q in connected:
                    outfile.write(json.dumps(q) + '\n')

                print(f"[INFO] Line {line_num}: Created 3 connected questions for {original.get('task_id', original.get('question_id'))}")

            except Exception as e:
                print(f"[ERROR] Line {line_num}: {e}")
                continue

    print(f"[INFO] ✓ Completed! Check {output_path}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nUsage: python scripts/expand_to_v3_with_connections.py <input_file>")
        sys.exit(1)

    input_path = Path(sys.argv[1])

    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}")
        sys.exit(1)

    # Determine dataset type from path
    if 'kalshi' in str(input_path):
        dataset_type = 'kalshi'
    elif 'news_casting' in str(input_path):
        dataset_type = 'news_casting'
    else:
        print("[ERROR] Cannot determine dataset type. Path must contain 'kalshi' or 'news_casting'")
        sys.exit(1)

    # Generate output path (v2 → v3)
    output_path = input_path.parent / input_path.name.replace('_v2', '_v3')

    if output_path.exists():
        response = input(f"[WARN] {output_path} already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("[INFO] Aborted")
            sys.exit(0)

    expand_dataset(input_path, output_path, dataset_type)


if __name__ == '__main__':
    main()
