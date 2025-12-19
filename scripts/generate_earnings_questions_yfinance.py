#!/usr/bin/env python3
"""
Generate earnings question files from yfinance dataset.

Creates JSON and TXT files for each prediction time with:
- Q1 (Binary): Direction at next-day open
- Q2 (Numeric): Next-day opening price

Input: data/earnings_dataset_yfinance_enriched.json
Output: questions/earnings_2025/*.{json,txt}
"""

import json
from datetime import datetime
from pathlib import Path
import logging
from typing import Dict, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def format_price_table(historical_data: list, num_days: int = 10) -> str:
    """Format recent price data as a table."""
    # Take last N days
    recent = historical_data[-num_days:] if len(historical_data) > num_days else historical_data

    lines = []
    lines.append("RECENT PRICE DATA (last 10 trading days):")
    lines.append("-" * 80)
    lines.append(f"{'Date':<12} {'Open':>10} {'High':>10} {'Low':>10} {'Close':>10} {'Volume':>15}")
    lines.append("-" * 80)

    for day in recent:
        lines.append(
            f"{day['date']:<12} "
            f"${day['open']:>9.2f} "
            f"${day['high']:>9.2f} "
            f"${day['low']:>9.2f} "
            f"${day['close']:>9.2f} "
            f"{day['volume']:>15,}"
        )

    return "\n".join(lines)


def generate_question_file(
    event: Dict,
    prediction_time: str,  # 'T3' or 'T0'
    output_dir: Path
) -> Optional[str]:
    """
    Generate JSON and TXT question files for one event at one prediction time.

    Args:
        event: Event dict from enriched dataset
        prediction_time: 'T3' (3 days before) or 'T0' (earnings day morning)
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
    if prediction_time == 'T3':
        if not event.get('t_minus_3_close'):
            logger.warning(f"  Skipping {ticker} {prediction_time} - missing T-3 baseline")
            return None
        baseline_date = event['t_minus_3_date']
        baseline_price = event['t_minus_3_close']
        days_before = 3
    elif prediction_time == 'T0':
        if not event.get('t_0_open'):
            logger.warning(f"  Skipping {ticker} {prediction_time} - missing T-0 baseline")
            return None
        baseline_date = event['t_0_date']
        baseline_price = event['t_0_open']
        days_before = 0
    else:
        logger.error(f"Unknown prediction time: {prediction_time}")
        return None

    # Get ground truth
    next_day_open = event.get('next_day_open')

    if next_day_open is None:
        logger.warning(f"  Skipping {ticker} {prediction_time} - missing next-day open")
        return None

    # Calculate direction
    direction = "UP" if next_day_open > baseline_price else "DOWN"
    direction_binary = 1 if direction == "UP" else 0

    # Build context
    price_table = format_price_table(event['historical_daily_ohlcv'])

    context_lines = []
    context_lines.append("=" * 80)
    context_lines.append(f"EARNINGS FORECAST: {ticker} ({prediction_time}: {days_before} days before)" if days_before > 0 else f"EARNINGS FORECAST: {ticker} ({prediction_time}: earnings day morning)")
    context_lines.append("=" * 80)
    context_lines.append("")
    context_lines.append(f"Company: {company_name}")
    context_lines.append(f"Ticker: {ticker}")
    context_lines.append(f"Earnings release: {earnings_date} {earnings_time} ET")
    context_lines.append(f"Prediction date: {baseline_date}")
    if days_before > 0:
        context_lines.append(f"Time until earnings: {days_before} trading days")
    else:
        context_lines.append(f"Time until earnings: Same day at {earnings_time} ET")
    context_lines.append("")
    context_lines.append(f"Current baseline price: ${baseline_price:.2f} ({baseline_date})")
    if consensus_eps:
        context_lines.append(f"Analyst consensus EPS: ${consensus_eps:.2f}")
    context_lines.append("")
    context_lines.append(price_table)
    context_lines.append("")

    context = "\n".join(context_lines)

    # Build questions
    questions = [
        {
            "id": "q1_binary_direction",
            "type": "binary",
            "question": f"What is the probability {ticker} will be UP at next-day open (vs ${baseline_price:.2f} baseline)?",
            "details": f"Compare next trading day's opening price on the day after earnings to baseline price of ${baseline_price:.2f}",
            "answer_format": "Probability between 0 and 1"
        },
        {
            "id": "q2_numeric_next_day_open",
            "type": "numeric",
            "question": f"What will be {ticker}'s opening price on the next trading day after earnings?",
            "details": "Market open 9:30 AM ET on the first trading day after earnings announcement",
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
            "data_source": "yfinance"
        },
        "context": context,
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
    txt_lines.append("=" * 80)
    txt_lines.append("QUESTIONS (2 predictions for next trading day)")
    txt_lines.append("=" * 80)
    txt_lines.append("")

    # Q1
    q1 = questions[0]
    txt_lines.append(f"Question 1 (Binary):")
    txt_lines.append(f"{q1['question']}")
    txt_lines.append(f"[{q1['details']}]")
    txt_lines.append("")

    # Q2
    q2 = questions[1]
    txt_lines.append(f"Question 2 (Numeric - Distribution):")
    txt_lines.append(f"{q2['question']}")
    txt_lines.append(f"[{q2['details']}]")
    txt_lines.append(f"[Answer format: 15 percentiles]")
    txt_lines.append("")

    # Ground truth
    txt_lines.append("=" * 80)
    txt_lines.append("GROUND TRUTH (For Evaluation)")
    txt_lines.append("=" * 80)
    txt_lines.append("")
    txt_lines.append(f"Q1 Direction: {ground_truth['q1_direction']}")
    txt_lines.append(f"Q1 Outcome: {ground_truth['q1_outcome']} (UP=1, DOWN=0)")
    txt_lines.append(f"Q1 Baseline Price: ${ground_truth['q1_baseline_price']:.2f}")
    txt_lines.append(f"Q1 Next-day Open: ${ground_truth['q1_next_day_open']:.2f}")
    txt_lines.append("")
    txt_lines.append(f"Q2 Next-day Open: ${ground_truth['q2_next_day_open']:.2f}")
    txt_lines.append("")
    txt_lines.append(f"Prediction window: {baseline_date} to {earnings_date}")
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
        logger.info("Please run enrich_yfinance_data.py first")
        return

    logger.info(f"Loading enriched dataset from {enriched_path}")
    with open(enriched_path, 'r') as f:
        enriched_data = json.load(f)

    events = enriched_data['events']
    logger.info(f"Found {len(events)} events\n")

    # Create output directory
    output_dir = Path(__file__).parent.parent / 'questions' / 'earnings_2025'
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate questions for each event and prediction time
    generated_files = []

    for i, event in enumerate(events, 1):
        ticker = event['ticker']
        logger.info(f"[{i}/{len(events)}] Processing {ticker}...")

        # Try each prediction time
        for pred_time in ['T3', 'T0']:
            filename = generate_question_file(event, pred_time, output_dir)

            if filename:
                generated_files.append(filename)
                logger.info(f"  ✓ Generated {filename}")

    logger.info(f"\n{'='*60}")
    logger.info(f"✓ Question files saved to {output_dir}")
    logger.info(f"  Total files generated: {len(generated_files)} JSON + {len(generated_files)} TXT")
    logger.info(f"  Total predictions: {len(generated_files) * 2} (2 questions per file)")

    if len(generated_files) * 2 >= 100:
        logger.info(f"\n✓ SUCCESS: Generated {len(generated_files) * 2} predictions (target: 100+)")
    else:
        logger.warning(f"\n⚠️  Only {len(generated_files) * 2} predictions - need {100 - len(generated_files) * 2} more")

    logger.info(f"{'='*60}")


if __name__ == '__main__':
    main()
