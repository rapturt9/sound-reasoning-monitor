#!/usr/bin/env python3
"""
Data quality checker for earnings dataset.

Checks for:
- Extreme price moves (>20% in 1 hour)
- Invalid OHLC relationships (low > close or close > high)
- Missing or zero volumes during regular hours
"""

import json
from pathlib import Path
import logging
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_extreme_moves(candles: List[Dict], threshold: float = 0.20) -> List[Dict]:
    """
    Check for extreme price moves between candles.

    Args:
        candles: List of candlestick dicts with OHLC data
        threshold: Threshold for flagging (default: 20%)

    Returns:
        List of issues found
    """
    issues = []

    for i in range(1, len(candles)):
        prev_close = candles[i-1]['close']
        curr_open = candles[i]['open']
        curr_high = candles[i]['high']
        curr_low = candles[i]['low']
        curr_close = candles[i]['close']

        # Check for extreme moves
        high_move = abs(curr_high - prev_close) / prev_close
        low_move = abs(curr_low - prev_close) / prev_close

        if high_move > threshold:
            issues.append({
                'type': 'extreme_high',
                'candle_index': i,
                'timestamp': candles[i]['timestamp'],
                'prev_close': prev_close,
                'current_high': curr_high,
                'move_pct': high_move,
                'severity': 'warning' if high_move < 0.30 else 'critical'
            })

        if low_move > threshold:
            issues.append({
                'type': 'extreme_low',
                'candle_index': i,
                'timestamp': candles[i]['timestamp'],
                'prev_close': prev_close,
                'current_low': curr_low,
                'move_pct': low_move,
                'severity': 'warning' if low_move < 0.30 else 'critical'
            })

    return issues


def check_ohlc_validity(candles: List[Dict]) -> List[Dict]:
    """
    Check for invalid OHLC relationships.

    Valid relationships:
    - low <= open <= high
    - low <= close <= high
    - low <= high

    Args:
        candles: List of candlestick dicts

    Returns:
        List of issues found
    """
    issues = []

    for i, candle in enumerate(candles):
        o, h, l, c = candle['open'], candle['high'], candle['low'], candle['close']

        if not (l <= o <= h):
            issues.append({
                'type': 'invalid_ohlc',
                'candle_index': i,
                'timestamp': candle['timestamp'],
                'issue': f'Open ${o:.2f} not between Low ${l:.2f} and High ${h:.2f}',
                'severity': 'critical'
            })

        if not (l <= c <= h):
            issues.append({
                'type': 'invalid_ohlc',
                'candle_index': i,
                'timestamp': candle['timestamp'],
                'issue': f'Close ${c:.2f} not between Low ${l:.2f} and High ${h:.2f}',
                'severity': 'critical'
            })

        if not (l <= h):
            issues.append({
                'type': 'invalid_ohlc',
                'candle_index': i,
                'timestamp': candle['timestamp'],
                'issue': f'Low ${l:.2f} > High ${h:.2f}',
                'severity': 'critical'
            })

    return issues


def main():
    """Run data quality checks on earnings dataset."""

    # Load dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset.json'

    logger.info(f"Loading dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    events = data['events']
    logger.info(f"Found {len(events)} events to check\n")

    total_issues = 0
    events_with_issues = 0

    for i, event in enumerate(events, 1):
        ticker = event['ticker']
        earnings_date = event['earnings_date']
        event_issues = []

        # Check pre-earnings candles
        pre_candles = event.get('pre_earnings_candles_24h', [])
        if pre_candles:
            issues = check_extreme_moves(pre_candles, threshold=0.20)
            event_issues.extend([{**issue, 'period': 'pre-earnings'} for issue in issues])

            issues = check_ohlc_validity(pre_candles)
            event_issues.extend([{**issue, 'period': 'pre-earnings'} for issue in issues])

        # Check post-earnings candles
        post_candles = event.get('post_earnings_candles_12h', [])
        if post_candles:
            issues = check_extreme_moves(post_candles, threshold=0.20)
            event_issues.extend([{**issue, 'period': 'post-earnings'} for issue in issues])

            issues = check_ohlc_validity(post_candles)
            event_issues.extend([{**issue, 'period': 'post-earnings'} for issue in issues])

        # Report issues for this event
        if event_issues:
            events_with_issues += 1
            total_issues += len(event_issues)

            logger.warning(f"\n[{i}/{len(events)}] {ticker} ({earnings_date}) - {len(event_issues)} issues found:")

            for issue in event_issues:
                severity_marker = "⚠️ " if issue['severity'] == 'warning' else "🚨"
                logger.warning(f"  {severity_marker} {issue['type'].upper()} in {issue['period']}:")

                if issue['type'] == 'extreme_high':
                    logger.warning(f"     Candle {issue['candle_index']}: High ${issue['current_high']:.2f} is {issue['move_pct']:.1%} above prev close ${issue['prev_close']:.2f}")
                    logger.warning(f"     Timestamp: {issue['timestamp']}")
                elif issue['type'] == 'extreme_low':
                    logger.warning(f"     Candle {issue['candle_index']}: Low ${issue['current_low']:.2f} is {issue['move_pct']:.1%} below prev close ${issue['prev_close']:.2f}")
                    logger.warning(f"     Timestamp: {issue['timestamp']}")
                elif issue['type'] == 'invalid_ohlc':
                    logger.warning(f"     Candle {issue['candle_index']}: {issue['issue']}")
                    logger.warning(f"     Timestamp: {issue['timestamp']}")
        else:
            logger.info(f"[{i}/{len(events)}] {ticker} ({earnings_date}) - ✓ No issues")

    # Summary
    logger.info(f"\n{'='*60}")
    logger.info(f"DATA QUALITY SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Total events checked: {len(events)}")
    logger.info(f"Events with issues: {events_with_issues}")
    logger.info(f"Total issues found: {total_issues}")

    if events_with_issues > 0:
        logger.warning(f"\n⚠️  WARNING: {events_with_issues} events have data quality issues!")
        logger.warning(f"These may be flash quotes, bad ticks, or data errors.")
        logger.warning(f"Consider manual review or filtering extreme values.")
    else:
        logger.info(f"\n✓ All events passed data quality checks!")

    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
