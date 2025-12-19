#!/usr/bin/env python3
"""
Filter out problematic stocks with extreme price moves.

Removes stocks with data quality issues:
- Extreme price moves (>20% in 1 hour)
- Invalid OHLC relationships (low > close or close > high)

Input: data/earnings_dataset_alpaca_enriched.json
Output: data/earnings_dataset_alpaca_clean.json
"""

import json
from pathlib import Path
import logging
from typing import Dict, List
from datetime import datetime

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
        curr_high = candles[i]['high']
        curr_low = candles[i]['low']

        # Check for extreme moves
        high_move = abs(curr_high - prev_close) / prev_close
        low_move = abs(curr_low - prev_close) / prev_close

        if high_move > threshold:
            issues.append({
                'type': 'extreme_high',
                'candle_index': i,
                'prev_close': prev_close,
                'current_high': curr_high,
                'move_pct': high_move,
                'severity': 'warning' if high_move < 0.30 else 'critical'
            })

        if low_move > threshold:
            issues.append({
                'type': 'extreme_low',
                'candle_index': i,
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
                'issue': f'Open ${o:.2f} not between Low ${l:.2f} and High ${h:.2f}',
                'severity': 'critical'
            })

        if not (l <= c <= h):
            issues.append({
                'type': 'invalid_ohlc',
                'candle_index': i,
                'issue': f'Close ${c:.2f} not between Low ${l:.2f} and High ${h:.2f}',
                'severity': 'critical'
            })

        if not (l <= h):
            issues.append({
                'type': 'invalid_ohlc',
                'candle_index': i,
                'issue': f'Low ${l:.2f} > High ${h:.2f}',
                'severity': 'critical'
            })

    return issues


def check_event_quality(event: Dict) -> tuple[bool, List[Dict]]:
    """
    Check data quality for a single event.

    Args:
        event: Event dict with OHLCV data

    Returns:
        (is_clean, issues) tuple
    """
    ticker = event['ticker']
    all_issues = []

    # Check historical daily candles
    historical_candles = event.get('historical_daily_ohlcv', [])
    if historical_candles:
        issues = check_extreme_moves(historical_candles, threshold=0.20)
        all_issues.extend([{**issue, 'period': 'historical'} for issue in issues])

        issues = check_ohlc_validity(historical_candles)
        all_issues.extend([{**issue, 'period': 'historical'} for issue in issues])

    # Check after-hours candles
    after_hours_candles = event.get('post_earnings_candles_12h', [])
    if after_hours_candles:
        issues = check_extreme_moves(after_hours_candles, threshold=0.20)
        all_issues.extend([{**issue, 'period': 'after-hours'} for issue in issues])

        issues = check_ohlc_validity(after_hours_candles)
        all_issues.extend([{**issue, 'period': 'after-hours'} for issue in issues])

    # Determine if stock is clean
    # Exclude if any critical issues (>30% moves or invalid OHLC)
    critical_issues = [i for i in all_issues if i.get('severity') == 'critical' or i.get('move_pct', 0) > 0.30]

    is_clean = len(critical_issues) == 0

    return is_clean, all_issues


def main():
    """Filter dataset to keep only clean stocks."""

    # Load enriched dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_alpaca_enriched.json'

    if not data_path.exists():
        logger.error(f"Enriched dataset not found at {data_path}")
        logger.info("Please run enrich_alpaca_baselines.py first")
        return

    logger.info(f"Loading enriched dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    events = data['events']
    logger.info(f"Original dataset: {len(events)} events\n")

    # Check data quality
    clean_events = []
    problematic_events = []

    for i, event in enumerate(events, 1):
        ticker = event['ticker']
        earnings_date = event['earnings_date']

        logger.info(f"[{i}/{len(events)}] Checking {ticker} ({earnings_date})...")

        is_clean, issues = check_event_quality(event)

        if is_clean:
            clean_events.append(event)
            logger.info(f"  ✓ Clean - no critical issues")
        else:
            problematic_events.append({
                'ticker': ticker,
                'earnings_date': earnings_date,
                'issues': issues
            })
            logger.warning(f"  ✗ Problematic - {len(issues)} issues found")

            # Log critical issues
            critical = [i for i in issues if i.get('severity') == 'critical' or i.get('move_pct', 0) > 0.30]
            for issue in critical[:3]:  # Show first 3 critical issues
                if 'move_pct' in issue:
                    logger.warning(f"     • {issue['type']}: {issue['move_pct']:.1%} move in {issue['period']}")
                else:
                    logger.warning(f"     • {issue['type']}: {issue['issue']}")

    # Summary
    filtered_count = len(problematic_events)

    logger.info(f"\n{'='*60}")
    logger.info(f"DATA QUALITY SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Original events: {len(events)}")
    logger.info(f"Clean events: {len(clean_events)}")
    logger.info(f"Filtered out: {filtered_count}")

    if problematic_events:
        logger.warning(f"\nProblematic stocks (filtered out):")
        for p in problematic_events:
            logger.warning(f"  ✗ {p['ticker']} ({p['earnings_date']}) - {len(p['issues'])} issues")
    else:
        logger.info(f"\n✓ All events passed data quality checks!")

    # Update dataset
    data['events'] = clean_events
    data['metadata']['filtered_stocks'] = [p['ticker'] for p in problematic_events]
    data['metadata']['num_events'] = len(clean_events)
    data['metadata']['filter_date'] = datetime.now().isoformat()

    # Save clean dataset
    output_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_alpaca_clean.json'

    logger.info(f"\nSaving clean dataset to {output_path}")
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Dataset filtered successfully")
    logger.info(f"  Clean events: {len(clean_events)}")
    logger.info(f"  Questions to generate: {len(clean_events)} × 4 times = {len(clean_events) * 4}")
    logger.info(f"  Total predictions: {len(clean_events) * 4 * 3} (comparable to MiniBench)")
    logger.info(f"  Next step: Run generate_earnings_questions_alpaca.py")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
