#!/usr/bin/env python3
"""
Generate earnings question files from Alpaca dataset for multiple prediction times.

Creates question files (N events × 4 times) for the earnings benchmark.
Each file contains:
- Prediction context (date, baseline price, days until earnings)
- Historical price data (10-15 days)
- 3 questions (Binary direction, Numeric high, Numeric open)
- Ground truth section

Input: data/earnings_dataset_alpaca_clean.json
Output: questions/earnings_alpaca/{ticker}_{date}_{time}.json
"""

import json
from datetime import datetime
from pathlib import Path
import logging
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def calculate_trading_days_between(start_date: str, end_date: str, historical_days: List[Dict]) -> int:
    """
    Calculate number of trading days between two dates using historical data.

    Args:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        historical_days: List of historical daily OHLCV dicts

    Returns:
        Number of trading days
    """
    start = datetime.fromisoformat(start_date).date()
    end = datetime.fromisoformat(end_date).date()

    count = 0
    for day in historical_days:
        day_date = datetime.fromisoformat(day['date']).date()
        if start <= day_date < end:
            count += 1

    return count + 1 if count > 0 else 1


def format_price_table(historical_days: List[Dict], prediction_date: str, num_days: int = 10) -> str:
    """
    Format historical price data as a readable table.

    Args:
        historical_days: List of historical daily OHLCV dicts
        prediction_date: The prediction date (to mark as TODAY)
        num_days: Number of days to show (default: 10)

    Returns:
        Formatted table string
    """
    recent_days = historical_days[-num_days:] if len(historical_days) >= num_days else historical_days

    lines = []
    lines.append("Date          Open      High       Low     Close      Volume")
    lines.append("-" * 70)

    prediction_date_str = datetime.fromisoformat(prediction_date).date().isoformat()

    for day in recent_days:
        date = day['date']
        is_today = (date == prediction_date_str)
        today_marker = " (TODAY)" if is_today else ""

        line = (
            f"{date}  "
            f"${day['open']:7.2f}  "
            f"${day['high']:7.2f}  "
            f"${day['low']:7.2f}  "
            f"${day['close']:7.2f}  "
            f"{day['volume']:,}{today_marker}"
        )
        lines.append(line)

    return "\n".join(lines)


def generate_question_file(
    event: Dict,
    prediction_time: str,  # 'T3', 'T2', 'T1', 'T0'
    output_dir: Path
) -> str:
    """
    Generate a single question file for one event at one prediction time.

    Args:
        event: Event data from clean Alpaca dataset
        prediction_time: Which prediction time ('T3', 'T2', 'T1', 'T0')
        output_dir: Directory to save question file

    Returns:
        Path to generated file
    """
    ticker = event['ticker']
    earnings_date = event['earnings_date']

    # Get baseline price and date for this prediction time
    if prediction_time == 'T3':
        baseline_date = event['t_minus_3_date']
        baseline_price = event['t_minus_3_close']
        days_before = 3
    elif prediction_time == 'T2':
        baseline_date = event['t_minus_2_date']
        baseline_price = event['t_minus_2_close']
        days_before = 2
    elif prediction_time == 'T1':
        baseline_date = event['t_minus_1_date']
        baseline_price = event['t_minus_1_close']
        days_before = 1
    elif prediction_time == 'T0':
        baseline_date = earnings_date
        baseline_price = event['t_minus_0_close']
        days_before = 0
    else:
        raise ValueError(f"Invalid prediction_time: {prediction_time}")

    # Calculate ground truth
    # Q1: Binary - UP/DOWN at 5:00 PM after earnings (1h after 4 PM)
    post_candles = event.get('post_earnings_candles_12h', [])
    if len(post_candles) >= 2:
        # Index 1 is 5:00 PM (1 hour after 4:00 PM)
        after_hours_1h_price = post_candles[1]['close']
        direction = "UP" if after_hours_1h_price > baseline_price else "DOWN"
        direction_outcome = 1 if direction == "UP" else 0
    else:
        after_hours_1h_price = None
        direction = "UNKNOWN"
        direction_outcome = None

    # Q2: Numeric - High price in 4 hours after earnings
    if len(post_candles) >= 4:
        after_hours_high = max(c['high'] for c in post_candles[:4])
    else:
        after_hours_high = max(c['high'] for c in post_candles) if post_candles else None

    # Q3: Numeric - Next day open
    next_day_open = event.get('next_day_open')

    # Format historical data
    historical_days = event.get('historical_daily_ohlcv', [])
    price_table = format_price_table(historical_days, baseline_date, num_days=10)

    # Calculate trading days until earnings
    days_until_earnings = calculate_trading_days_between(
        baseline_date,
        earnings_date,
        historical_days
    )

    # Create question structure
    question_data = {
        "metadata": {
            "ticker": ticker,
            "earnings_date": earnings_date,
            "earnings_time": "16:00",
            "prediction_time": prediction_time,
            "prediction_date": baseline_date,
            "baseline_price": baseline_price,
            "analyst_consensus_eps": event.get('analyst_consensus_eps'),
            "days_until_earnings": days_until_earnings,
            "data_source": "Alpaca API"
        },
        "context": f"""
================================================================================
EARNINGS FORECAST: {ticker} ({prediction_time}: {days_before} {'days' if days_before != 1 else 'day'} before)
================================================================================

Prediction date: {baseline_date} 15:30 EST ({days_until_earnings} {'trading days' if days_until_earnings != 1 else 'trading day'} before earnings)
Earnings release: {earnings_date} 16:00 EST (after market close)

Current price: ${baseline_price:.2f} (baseline for this forecast)
Analyst consensus EPS: ${event.get('analyst_consensus_eps', 'N/A')}

RECENT PRICE DATA (last 10 trading days):
{price_table}

IMPORTANT: This is a "buy the rumor, sell the news" trading scenario.
- You can enter positions from now until earnings (during market hours 9:30 AM - 4:00 PM)
- Earnings announced at 4:00 PM (market close)
- You can exit during after-hours trading (4:00 PM - 8:00 PM) via Alpaca
- Or exit next day during pre-market (4:00 AM - 9:30 AM) or market hours

Trading window from this forecast: {baseline_date} to {earnings_date}
""".strip(),
        "questions": [
            {
                "id": "q1_binary_direction",
                "type": "binary",
                "question": f"What is the probability {ticker} will be UP at 5:00 PM on {earnings_date} (1 hour after earnings)?",
                "details": f"Baseline: ${baseline_price:.2f} (price on {baseline_date}) vs After-hours price at 5:00 PM on {earnings_date}",
                "answer_format": "Single probability between 0 and 1 (e.g., 0.65 means 65% chance UP, 35% chance DOWN)"
            },
            {
                "id": "q2_numeric_high",
                "type": "numeric",
                "question": f"What will be the HIGHEST price in the 4 hours after earnings on {earnings_date}?",
                "details": "After-hours session: 4:00 PM - 8:00 PM (4 hourly candles)",
                "answer_format": "Distribution as 15 percentiles: {1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99}"
            },
            {
                "id": "q3_numeric_next_day_open",
                "type": "numeric",
                "question": f"What will be {ticker}'s opening price on the next trading day?",
                "details": f"Market open at 9:30 AM on {event.get('next_day_date', 'next trading day')}",
                "answer_format": "Distribution as 15 percentiles: {1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99}"
            }
        ],
        "ground_truth": {
            "q1_direction": direction,
            "q1_outcome": direction_outcome,
            "q1_price_at_5pm": after_hours_1h_price,
            "q2_after_hours_high": after_hours_high,
            "q3_next_day_open": next_day_open,
            "analyst_consensus_eps": event.get('analyst_consensus_eps')
        }
    }

    # Save to file
    filename = f"{ticker}_{earnings_date}_{prediction_time}.json"
    filepath = output_dir / filename

    with open(filepath, 'w') as f:
        json.dump(question_data, f, indent=2)

    logger.info(f"  ✓ Generated {filename}")
    return str(filepath)


def main():
    """Generate all earnings question files."""

    # Load clean dataset
    data_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_alpaca_clean.json'

    if not data_path.exists():
        logger.error(f"Clean dataset not found at {data_path}")
        logger.info("Please run filter_clean_alpaca_earnings.py first")
        return

    logger.info(f"Loading clean dataset from {data_path}")
    with open(data_path, 'r') as f:
        data = json.load(f)

    events = data['events']
    logger.info(f"Found {len(events)} clean events")

    # Create output directory
    output_dir = Path(__file__).parent.parent / 'questions' / 'earnings_alpaca'
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Output directory: {output_dir}")

    # Generate question files
    prediction_times = ['T3', 'T2', 'T1', 'T0']
    total_files = 0

    logger.info(f"\nGenerating {len(events)} events × {len(prediction_times)} times = {len(events) * len(prediction_times)} question files\n")

    for i, event in enumerate(events, 1):
        ticker = event['ticker']
        earnings_date = event['earnings_date']

        logger.info(f"[{i}/{len(events)}] {ticker} ({earnings_date})")

        for prediction_time in prediction_times:
            try:
                generate_question_file(event, prediction_time, output_dir)
                total_files += 1
            except Exception as e:
                logger.error(f"  ✗ Error generating {prediction_time}: {e}")

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Generated {total_files} question files")
    logger.info(f"  Location: {output_dir}")
    logger.info(f"  Expected: {len(events) * len(prediction_times)} files")
    logger.info(f"  Total predictions: {total_files * 3} (3 questions per file)")
    logger.info(f"  Next step: Run generate_txt_from_json.py to create TXT files")
    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
