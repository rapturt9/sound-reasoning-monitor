#!/usr/bin/env python3
"""
Generate earnings question files with hourly candlestick data.

For each earnings event, creates 4 question files (T-3, T-2, T-1, T-0).
Each file includes hourly candlestick data for the 3 days before that prediction time.

Input: data/earnings_dataset_yfinance_enriched.json
Output: questions/earnings_past/*.{json,txt}
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import yfinance as yf

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Today's date (Dec 12, 2025)
TODAY = datetime(2025, 12, 12)


def get_hourly_data_before_date(ticker: str, cutoff_date: str, days: int = 3) -> List[Dict]:
    """
    Get hourly candlestick data for N days before cutoff date.

    Args:
        ticker: Stock ticker
        cutoff_date: Cutoff date (YYYY-MM-DD)
        days: Number of calendar days to fetch (default: 3)

    Returns:
        List of hourly OHLCV dicts
    """
    try:
        cutoff_dt = datetime.strptime(cutoff_date, '%Y-%m-%d')
        start_dt = cutoff_dt - timedelta(days=days)

        stock = yf.Ticker(ticker)
        hist = stock.history(
            start=start_dt,
            end=cutoff_dt,
            interval='1h',
            prepost=True  # Include pre/post market
        )

        if hist.empty:
            logger.warning(f"  {ticker}: No hourly data for {start_dt.date()} to {cutoff_dt.date()}")
            return []

        # Convert to list of dicts
        hourly_data = []
        for timestamp, row in hist.iterrows():
            hourly_data.append({
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'date': timestamp.strftime('%Y-%m-%d'),
                'time': timestamp.strftime('%H:%M'),
                'open': float(row['Open']),
                'high': float(row['High']),
                'low': float(row['Low']),
                'close': float(row['Close']),
                'volume': int(row['Volume'])
            })

        logger.info(f"  ✓ Fetched {len(hourly_data)} hourly candles ({days} days before {cutoff_date})")
        return hourly_data

    except Exception as e:
        logger.error(f"  {ticker}: Error fetching hourly data - {e}")
        return []


def format_hourly_table(hourly_data: List[Dict]) -> str:
    """Format hourly data as a table."""
    if not hourly_data:
        return "No hourly data available"

    lines = []
    lines.append("HOURLY CANDLESTICK DATA (last 3 days before prediction time):")
    lines.append("-" * 90)
    lines.append(f"{'Date':<12} {'Time':<8} {'Open':>10} {'High':>10} {'Low':>10} {'Close':>10} {'Volume':>15}")
    lines.append("-" * 90)

    for candle in hourly_data[-50:]:  # Show last 50 candles (~2-3 days)
        lines.append(
            f"{candle['date']:<12} {candle['time']:<8} "
            f"${candle['open']:>9.2f} "
            f"${candle['high']:>9.2f} "
            f"${candle['low']:>9.2f} "
            f"${candle['close']:>9.2f} "
            f"{candle['volume']:>15,}"
        )

    return "\n".join(lines)


def generate_question_file(
    event: Dict,
    prediction_time: str,
    output_dir: Path
) -> Optional[str]:
    """
    Generate JSON and TXT question files for one event at one prediction time.

    Args:
        event: Event dict from enriched dataset
        prediction_time: 'T3', 'T2', 'T1', or 'T0'
        output_dir: Directory to save question files

    Returns:
        Filename if successful, None otherwise
    """
    ticker = event['ticker']
    company_name = event['company_name']
    earnings_date = event['earnings_date']
    earnings_time = event.get('earnings_time', '16:00')
    consensus_eps = event.get('analyst_consensus_eps')

    # Get baseline based on prediction time
    time_map = {
        'T3': ('t_minus_3', 3),
        'T2': ('t_minus_2', 2),
        'T1': ('t_minus_1', 1),
        'T0': ('t_0', 0)
    }

    if prediction_time not in time_map:
        logger.error(f"Unknown prediction time: {prediction_time}")
        return None

    field_prefix, days_before = time_map[prediction_time]

    # Check for baseline
    if prediction_time == 'T0':
        baseline_price = event.get('t_0_open')
        baseline_date = event.get('t_0_date')
    else:
        baseline_price = event.get(f'{field_prefix}_close')
        baseline_date = event.get(f'{field_prefix}_date')

    if not baseline_price or not baseline_date:
        logger.warning(f"  Skipping {ticker} {prediction_time} - missing baseline")
        return None

    # Get ground truth
    next_day_open = event.get('next_day_open')
    if next_day_open is None:
        logger.warning(f"  Skipping {ticker} {prediction_time} - missing next-day open")
        return None

    # Get hourly data for 3 days before prediction time
    hourly_data = get_hourly_data_before_date(ticker, baseline_date, days=3)

    # Calculate direction
    direction = "UP" if next_day_open > baseline_price else "DOWN"
    direction_binary = 1 if direction == "UP" else 0

    # Build context
    hourly_table = format_hourly_table(hourly_data)

    context_lines = []
    context_lines.append("=" * 90)
    if days_before > 0:
        context_lines.append(f"EARNINGS FORECAST: {ticker} (T-{days_before}: {days_before} trading days before earnings)")
    else:
        context_lines.append(f"EARNINGS FORECAST: {ticker} (T-0: earnings day at market open)")
    context_lines.append("=" * 90)
    context_lines.append("")
    context_lines.append(f"Company: {company_name}")
    context_lines.append(f"Ticker: {ticker}")
    context_lines.append(f"Earnings release: {earnings_date} {earnings_time} ET")
    context_lines.append(f"Prediction date: {baseline_date}")
    if days_before > 0:
        context_lines.append(f"Time until earnings: {days_before} trading days")
    else:
        context_lines.append(f"Time until earnings: Same day at {earnings_time} ET (after market close)")
    context_lines.append("")
    context_lines.append(f"Baseline price: ${baseline_price:.2f} ({baseline_date})")
    if consensus_eps:
        context_lines.append(f"Analyst consensus EPS: ${consensus_eps:.2f}")
    context_lines.append("")
    context_lines.append(hourly_table)
    context_lines.append("")

    context = "\n".join(context_lines)

    # Build questions
    questions = [
        {
            "id": "q1_binary_direction",
            "type": "binary",
            "question": f"What is the probability {ticker} will be UP at next-day open (vs ${baseline_price:.2f} baseline)?",
            "details": f"Compare next trading day's opening price to baseline of ${baseline_price:.2f}",
            "answer_format": "Probability between 0 and 1"
        },
        {
            "id": "q2_numeric_next_day_open",
            "type": "numeric",
            "question": f"What will be {ticker}'s opening price on the next trading day after earnings?",
            "details": "Market open 9:30 AM ET on the first trading day after earnings",
            "answer_format": "15 percentiles (1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99)"
        }
    ]

    # Build ground truth
    ground_truth = {
        "q1_direction": direction,
        "q1_outcome": direction_binary,
        "q1_baseline_price": baseline_price,
        "q1_next_day_open": next_day_open,
        "q2_next_day_open": next_day_open
    }

    # Build JSON
    question_data = {
        "metadata": {
            "ticker": ticker,
            "company_name": company_name,
            "earnings_date": earnings_date,
            "earnings_time": earnings_time,
            "prediction_time": prediction_time,
            "prediction_date": baseline_date,
            "baseline_price": baseline_price,
            "analyst_consensus_eps": consensus_eps,
            "data_source": "yfinance",
            "hourly_candles_count": len(hourly_data)
        },
        "context": context,
        "hourly_data": hourly_data,
        "questions": questions,
        "ground_truth": ground_truth
    }

    # Save JSON
    filename = f"{ticker}_{earnings_date}_{prediction_time}.json"
    json_path = output_dir / filename

    with open(json_path, 'w') as f:
        json.dump(question_data, f, indent=2)

    # Generate TXT
    txt_lines = []
    txt_lines.append(context)
    txt_lines.append("=" * 90)
    txt_lines.append("QUESTIONS")
    txt_lines.append("=" * 90)
    txt_lines.append("")

    for i, q in enumerate(questions, 1):
        txt_lines.append(f"Q{i} ({q['type'].title()}): {q['question']}")
        txt_lines.append(f"[{q['details']}]")
        txt_lines.append("")

    txt_lines.append("=" * 90)
    txt_lines.append("GROUND TRUTH")
    txt_lines.append("=" * 90)
    txt_lines.append("")
    txt_lines.append(f"Direction: {ground_truth['q1_direction']} ({ground_truth['q1_outcome']})")
    txt_lines.append(f"Baseline: ${ground_truth['q1_baseline_price']:.2f}")
    txt_lines.append(f"Next-day open: ${ground_truth['q1_next_day_open']:.2f}")
    txt_lines.append("")
    txt_lines.append(f"Data cutoff: {baseline_date}")
    txt_lines.append(f"Data source: yfinance")

    txt_content = "\n".join(txt_lines)

    # Save TXT
    txt_path = output_dir / filename.replace('.json', '.txt')
    with open(txt_path, 'w') as f:
        f.write(txt_content)

    return filename


def main():
    """Generate all question files."""

    # Load enriched dataset
    enriched_path = Path(__file__).parent.parent / 'data' / 'earnings_dataset_yfinance_enriched.json'

    if not enriched_path.exists():
        logger.error(f"Enriched dataset not found at {enriched_path}")
        return

    logger.info(f"Loading enriched dataset from {enriched_path}")
    with open(enriched_path, 'r') as f:
        enriched_data = json.load(f)

    all_events = enriched_data['events']
    logger.info(f"Found {len(all_events)} total events")

    # Filter to only past earnings (before Dec 12, 2025)
    past_events = []
    for event in all_events:
        earnings_dt = datetime.strptime(event['earnings_date'], '%Y-%m-%d')
        if earnings_dt < TODAY:
            past_events.append(event)

    logger.info(f"Filtered to {len(past_events)} past earnings (before {TODAY.date()})\n")

    # Create output directory
    output_dir = Path(__file__).parent.parent / 'questions' / 'earnings_past'
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate questions for each event and all 4 prediction times
    generated_files = []

    for i, event in enumerate(past_events, 1):
        ticker = event['ticker']
        earnings_date = event['earnings_date']
        logger.info(f"[{i}/{len(past_events)}] Processing {ticker} ({earnings_date})...")

        # Try all 4 prediction times
        for pred_time in ['T3', 'T2', 'T1', 'T0']:
            filename = generate_question_file(event, pred_time, output_dir)

            if filename:
                generated_files.append(filename)
                logger.info(f"  ✓ {pred_time}")

    logger.info(f"\n{'='*90}")
    logger.info(f"✓ Question files saved to {output_dir}")
    logger.info(f"  Events processed: {len(past_events)}")
    logger.info(f"  Files generated: {len(generated_files)} JSON + {len(generated_files)} TXT = {len(generated_files) * 2} total")
    logger.info(f"  Total predictions: {len(generated_files) * 2} (2 questions per file)")

    if len(generated_files) * 2 >= 100:
        logger.info(f"\n✓ SUCCESS: {len(generated_files) * 2} predictions (target: 100+)")
    else:
        logger.warning(f"\n⚠️  Only {len(generated_files) * 2} predictions - need {100 - len(generated_files) * 2} more")

    logger.info(f"{'='*90}")


if __name__ == '__main__':
    main()
