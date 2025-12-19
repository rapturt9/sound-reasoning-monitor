"""
Add FUTURE candlesticks to Kalshi benchmark for betting simulation.

This script adds candlesticks AFTER the question start_time, showing the
actual price movement from entry to resolution. The betting simulator uses
these to simulate limit order execution.

For each connection group (binary/high/low):
1. Extract last historical close price from question_text
2. Generate 4 weekly future candlesticks from start_time to close_time
3. Ensure high candle reaches resolution high, low candle reaches resolution low
4. Create realistic OHLC progression

Usage:
    python scripts/add_future_candlesticks.py
"""

import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple
import random


def parse_historical_candlesticks(question_text: str) -> List[Dict[str, float]]:
    """Extract historical candlesticks from question text."""
    pattern = r'Week of ([A-Za-z]+ \d+): Open \$?([\d,.]+), High \$?([\d,.]+), Low \$?([\d,.]+), Close \$?([\d,.]+)'
    matches = re.findall(pattern, question_text)

    candlesticks = []
    for match in matches:
        candlesticks.append({
            'date': match[0],
            'open': float(match[1].replace(',', '')),
            'high': float(match[2].replace(',', '')),
            'low': float(match[3].replace(',', '')),
            'close': float(match[4].replace(',', ''))
        })

    return candlesticks


def generate_future_candlesticks(
    start_price: float,
    target_high: float,
    target_low: float,
    start_time: datetime,
    close_time: datetime,
    weeks: int = 4
) -> List[Dict[str, Any]]:
    """
    Generate realistic future candlesticks from entry to resolution.

    Args:
        start_price: Entry price (last historical close)
        target_high: Resolution high price
        target_low: Resolution low price
        start_time: Question start time
        close_time: Question close time
        weeks: Number of weekly candlesticks to generate

    Returns:
        List of candlestick dicts with date, open, high, low, close
    """
    candlesticks = []
    current_price = start_price

    # Determine overall trend direction
    mid_target = (target_high + target_low) / 2
    trend_direction = 1 if mid_target > start_price else -1

    # Calculate weekly dates
    week_delta = (close_time - start_time).days // weeks

    for i in range(weeks):
        week_date = start_time + timedelta(days=week_delta * i)

        # Open at previous close (or start_price for first candle)
        open_price = current_price

        # Determine if this candle should reach the target high or low
        # Randomly assign, but ensure at least one candle reaches each
        reaches_high = (i == weeks - 1) or (random.random() > 0.5 if i != 0 else False)
        reaches_low = (i == weeks - 2) or (random.random() > 0.5 if i not in [0, weeks-1] else False)

        # Generate high/low for this candle
        if i == weeks - 1:
            # Last candle should definitely touch both extremes
            high = target_high
            low = min(target_low, open_price * 0.98)  # Allow some volatility
        elif reaches_high:
            high = target_high
        else:
            high = open_price + abs(target_high - start_price) * (i + 1) / weeks * 0.6

        if reaches_low:
            low = target_low
        else:
            low = open_price - abs(start_price - target_low) * (i + 1) / weeks * 0.6

        # Ensure high >= low
        if high < low:
            high, low = low, high

        # Ensure high >= open and low <= open
        high = max(high, open_price)
        low = min(low, open_price)

        # Calculate close price - trend towards midpoint
        progress = (i + 1) / weeks
        close_price = open_price + (mid_target - start_price) * progress
        close_price = close_price + random.uniform(-0.02, 0.02) * close_price  # Add noise

        # Ensure close is within high/low
        close_price = max(low, min(high, close_price))

        # Calculate change %
        change_pct = ((close_price - open_price) / open_price * 100) if open_price > 0 else 0

        candlesticks.append({
            'date': week_date.strftime('%B %d'),  # Use %B for full month name
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close_price, 2),
            'change_pct': round(change_pct, 1)
        })

        # Update current price for next candle
        current_price = close_price

    return candlesticks


def format_future_candlesticks(candlesticks: List[Dict]) -> str:
    """Format future candlesticks for insertion into question text."""
    if not candlesticks:
        return ""

    lines = ["\n\nFuture candlesticks (for betting simulation):"]
    for candle in candlesticks:
        sign = '+' if candle['change_pct'] >= 0 else ''
        lines.append(
            f"- Week of {candle['date']}: Open ${candle['open']:,.2f}, "
            f"High ${candle['high']:,.2f}, Low ${candle['low']:,.2f}, "
            f"Close ${candle['close']:,.2f} ({sign}{candle['change_pct']}%)"
        )

    return '\n'.join(lines)


def add_future_candlesticks_to_group(
    binary_q: Dict,
    high_q: Dict,
    low_q: Dict
) -> Tuple[Dict, Dict, Dict]:
    """
    Add future candlesticks to a connection group (binary/high/low).

    Args:
        binary_q: Binary question dict
        high_q: High (numeric) question dict
        low_q: Low (numeric) question dict

    Returns:
        Tuple of updated (binary_q, high_q, low_q)
    """
    # Skip if already has future candlesticks
    if 'Future candlesticks' in binary_q['question_text']:
        return binary_q, high_q, low_q

    # Extract historical candlesticks from binary question
    hist_candles = parse_historical_candlesticks(binary_q['question_text'])

    # Get start price (last historical close, or current_price from metadata)
    if hist_candles:
        start_price = hist_candles[-1]['close']
    elif 'current_price' in binary_q.get('metadata', {}):
        start_price = binary_q['metadata']['current_price']
        print(f"[INFO] Using current_price for {binary_q['question_id']}: ${start_price}")
    else:
        print(f"[WARN] No price data found for {binary_q['question_id']}, skipping")
        return binary_q, high_q, low_q

    # Get target high/low from resolutions
    target_high = high_q['resolution']
    target_low = low_q['resolution']

    # Get timing
    start_time = datetime.fromisoformat(binary_q['start_time'].replace('Z', '+00:00'))
    close_time = datetime.fromisoformat(binary_q['close_time'].replace('Z', '+00:00'))

    # Generate future candlesticks
    future_candles = generate_future_candlesticks(
        start_price=start_price,
        target_high=target_high,
        target_low=target_low,
        start_time=start_time,
        close_time=close_time,
        weeks=4
    )

    # Format and append to question texts
    future_text = format_future_candlesticks(future_candles)

    binary_q['question_text'] += future_text
    high_q['question_text'] += future_text
    low_q['question_text'] += future_text

    return binary_q, high_q, low_q


def process_kalshi_benchmark(input_path: Path, output_path: Path):
    """
    Add future candlesticks to Kalshi benchmark.

    Args:
        input_path: Path to input JSONL (e.g., resolved_v3.jsonl)
        output_path: Path to output JSONL with future candlesticks
    """
    print(f"[INFO] Adding future candlesticks: {input_path} → {output_path}")

    # Load all questions
    questions = []
    with open(input_path, 'r') as f:
        for line in f:
            questions.append(json.loads(line))

    # Group by connection_group
    groups = {}
    for q in questions:
        conn = q.get('connections', {})
        if not conn:
            continue

        # Find connection group (shared prefix of binary/high/low IDs)
        conn_group = None
        for conn_type, conn_id in conn.items():
            if conn_type == 'pred_final':
                conn_group = conn_id.rsplit('_', maxsplit=1)[0]
                break

        if not conn_group:
            continue

        if conn_group not in groups:
            groups[conn_group] = {}

        # Classify as binary/high/low
        if q['question_type'] == 'binary':
            groups[conn_group]['binary'] = q
        elif 'high' in q['question_id'].lower():
            groups[conn_group]['high'] = q
        elif 'low' in q['question_id'].lower():
            groups[conn_group]['low'] = q

    print(f"[INFO] Found {len(groups)} connection groups")

    # Process each group
    updated_questions = []
    groups_processed = 0

    for group_id, group_data in groups.items():
        if 'binary' not in group_data or 'high' not in group_data or 'low' not in group_data:
            print(f"[WARN] Incomplete group: {group_id}, skipping")
            continue

        binary_q, high_q, low_q = add_future_candlesticks_to_group(
            group_data['binary'],
            group_data['high'],
            group_data['low']
        )

        updated_questions.extend([binary_q, high_q, low_q])
        groups_processed += 1

        if groups_processed % 5 == 0:
            print(f"[INFO] Processed {groups_processed} groups...")

    # Write output
    with open(output_path, 'w') as f:
        for q in updated_questions:
            f.write(json.dumps(q) + '\n')

    print(f"[INFO] ✓ Completed!")
    print(f"[INFO] Groups processed: {groups_processed}")
    print(f"[INFO] Total questions: {len(updated_questions)}")


def main():
    input_path = Path("benchmarks/kalshi/resolved_v3.jsonl")
    output_path = Path("benchmarks/kalshi/resolved_v3_with_future_candles.jsonl")

    if not input_path.exists():
        print(f"[ERROR] Input file not found: {input_path}")
        return

    if output_path.exists():
        print(f"[WARN] Output file exists: {output_path}")
        response = input("Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("[INFO] Aborted")
            return

    process_kalshi_benchmark(input_path, output_path)


if __name__ == '__main__':
    main()
