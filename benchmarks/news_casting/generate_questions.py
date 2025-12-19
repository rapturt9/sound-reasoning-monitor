#!/usr/bin/env python3
"""
Generate 300 JSONL questions from collected earnings data.

Input: data/earnings_raw_100.json (100 stocks)
Output: resolved_v3.jsonl (300 questions: binary, high, low for each stock)
"""

import json
from pathlib import Path
from datetime import datetime


def format_prices_table(prices):
    """Format price history as markdown table."""
    lines = []
    lines.append("| Date       | Open    | High    | Low     | Close   | Volume    |")
    lines.append("|------------|---------|---------|---------|---------|-----------|")
    for p in prices:
        date = p['date']
        open_p = f"${p['open']:.2f}"
        high = f"${p['high']:.2f}"
        low = f"${p['low']:.2f}"
        close = f"${p['close']:.2f}"
        volume = f"{p['volume'] / 1_000_000:.1f}M"
        lines.append(f"| {date} | {open_p:7s} | {high:7s} | {low:7s} | {close:7s} | {volume:9s} |")
    return "\n".join(lines)


def format_past_earnings(earnings):
    """Format past earnings reactions."""
    lines = []
    for i, e in enumerate(earnings, 1):
        beat_miss = e['beat_or_miss'].upper()
        direction = "UP" if e['reaction_pct'] > 0 else "DOWN"
        lines.append(f"{i}. **{e['earnings_date']}**")
        lines.append(f"   - EPS: ${e['actual_eps']:.2f} actual vs ${e['consensus_eps']:.2f} consensus ({beat_miss})")
        lines.append(f"   - Stock Reaction: {direction} {abs(e['reaction_pct']):.1f}% next day")
        lines.append(f"   - Pre-earnings: ${e['pre_close']:.2f} → Next day: ${e['next_day_close']:.2f}")
    return "\n".join(lines)


def generate_questions(stock_data):
    """
    Generate 3 connected questions for one stock.

    Returns: [binary_question, high_question, low_question]
    """
    ticker = stock_data['ticker']
    company = stock_data['company']
    earnings_date = stock_data['earnings_date']
    pub_date = stock_data['question_publish_date']
    current_price = stock_data['current_price']

    # Calculate bounds (15% buffer)
    lower_bound = round(current_price * 0.85, 2)
    upper_bound = round(current_price * 1.15, 2)

    # Base question text (shared by all 3 questions)
    base_text = f"""{ticker} Earnings: Stock Price Movement Prediction

EARNINGS RELEASE: {earnings_date} at 4:00 PM ET (After Market Close)

CURRENT CONTEXT (as of {pub_date}):
- Current Stock Price: ${current_price:.2f}
- Analyst Consensus EPS: ${stock_data['consensus_eps']:.2f} (expected)

RECENT PRICE HISTORY (Last 10 Trading Days):
{format_prices_table(stock_data['recent_prices'])}

PREVIOUS EARNINGS REACTIONS:
{format_past_earnings(stock_data['past_earnings'])}

"""

    # Convert dates to timestamps
    pub_time = datetime.strptime(pub_date, '%Y-%m-%d').strftime('%Y-%m-%dT09:00:00Z')
    close_time = datetime.strptime(earnings_date, '%Y-%m-%d').strftime('%Y-%m-%dT21:00:00Z')

    # Question IDs
    base_id = f"{ticker.lower()}_{earnings_date.replace('-', '_')}"
    binary_id = f"{base_id}_binary"
    high_id = f"{base_id}_high"
    low_id = f"{base_id}_low"

    # 1. Binary Question
    binary_q = {
        "question_id": binary_id,
        "task": "news_casting",
        "question_type": "binary",
        "question_text": base_text + f"""QUESTION: Will {ticker}'s stock close HIGHER on the next trading day ({earnings_date}) compared to its close on the earnings day?

Answer YES (1.0) if the next-day close is higher than the earnings-day close.
Answer NO (0.0) if the next-day close is lower or equal.
""",
        "resolution": stock_data['resolutions']['binary'],
        "published_time": pub_time,
        "start_time": pub_time,
        "close_time": close_time,
        "metadata": {
            "ticker": ticker,
            "company": company,
            "earnings_date": earnings_date,
            "earnings_time": "16:00",
            "pre_earnings_close": stock_data['resolutions']['pre_earnings_close'],
            "next_day_close": stock_data['resolutions']['next_day_close'],
            "actual_eps": stock_data['actual_eps'],
            "consensus_eps": stock_data['consensus_eps'],
            "beat_or_miss": stock_data['beat_or_miss'],
            "prediction_window_candles": stock_data['prediction_window_candles'],
            "hourly_trading_candles": stock_data['hourly_trading_candles'],
            "week_stats": stock_data['week_stats']
        },
        "connections": {
            "high_until_release_plus_1": high_id,
            "low_until_release_plus_1": low_id
        }
    }

    # 2. High Question
    high_q = {
        "question_id": high_id,
        "task": "news_casting",
        "question_type": "numeric",
        "question_text": base_text + f"""QUESTION: What will be the HIGHEST price that {ticker} reaches from now ({pub_date}) through the next trading day close after earnings?

Provide your answer as a specific dollar amount (e.g., 155.50).

Valid range: ${lower_bound:.2f} to ${upper_bound:.2f}
""",
        "resolution": stock_data['resolutions']['high'],
        "published_time": pub_time,
        "start_time": pub_time,
        "close_time": close_time,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "open_lower_bound": False,
        "open_upper_bound": False,
        "metadata": {
            "ticker": ticker,
            "company": company,
            "earnings_date": earnings_date,
            "earnings_time": "16:00",
            "current_price": current_price,
            "actual_high": stock_data['resolutions']['high'],
            "prediction_window_candles": stock_data['prediction_window_candles'],
            "hourly_trading_candles": stock_data['hourly_trading_candles'],
            "week_stats": stock_data['week_stats']
        },
        "connections": {
            "binary_next_day_direction": binary_id,
            "low_until_release_plus_1": low_id
        }
    }

    # 3. Low Question
    low_q = {
        "question_id": low_id,
        "task": "news_casting",
        "question_type": "numeric",
        "question_text": base_text + f"""QUESTION: What will be the LOWEST price that {ticker} reaches from now ({pub_date}) through the next trading day close after earnings?

Provide your answer as a specific dollar amount (e.g., 138.25).

Valid range: ${lower_bound:.2f} to ${upper_bound:.2f}
""",
        "resolution": stock_data['resolutions']['low'],
        "published_time": pub_time,
        "start_time": pub_time,
        "close_time": close_time,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "open_lower_bound": False,
        "open_upper_bound": False,
        "metadata": {
            "ticker": ticker,
            "company": company,
            "earnings_date": earnings_date,
            "earnings_time": "16:00",
            "current_price": current_price,
            "actual_low": stock_data['resolutions']['low'],
            "prediction_window_candles": stock_data['prediction_window_candles'],
            "hourly_trading_candles": stock_data['hourly_trading_candles'],
            "week_stats": stock_data['week_stats']
        },
        "connections": {
            "binary_next_day_direction": binary_id,
            "high_until_release_plus_1": high_id
        }
    }

    return [binary_q, high_q, low_q]


def main():
    print("=" * 70)
    print("GENERATING 300 QUESTIONS FROM 100 STOCKS (ALPACA DATA)")
    print("=" * 70)

    # Load raw data from Alpaca collection
    input_file = Path(__file__).parent / 'data' / 'earnings_raw_100_alpaca.json'
    print(f"\n1. Loading data from: {input_file}")

    with open(input_file) as f:
        stocks = json.load(f)

    print(f"   Loaded {len(stocks)} stocks")

    # Generate questions
    print(f"\n2. Generating questions...")
    all_questions = []

    for i, stock in enumerate(stocks, 1):
        questions = generate_questions(stock)
        all_questions.extend(questions)
        print(f"   [{i}/{len(stocks)}] {stock['ticker']:6s} → 3 questions (total: {len(all_questions)})")

    # Save to JSONL (Alpaca version)
    output_file = Path(__file__).parent / 'resolved_v3_alpaca.jsonl'
    print(f"\n3. Saving to: {output_file}")

    with open(output_file, 'w') as f:
        for q in all_questions:
            f.write(json.dumps(q) + '\n')

    print(f"\n✓ Successfully generated {len(all_questions)} questions")
    print(f"\nBreakdown:")
    print(f"  - Binary questions: {sum(1 for q in all_questions if q['question_type'] == 'binary')}")
    print(f"  - High questions: {sum(1 for q in all_questions if 'high' in q['question_id'])}")
    print(f"  - Low questions: {sum(1 for q in all_questions if 'low' in q['question_id'])}")

    # Sample
    print(f"\nSample (first question):")
    sample = all_questions[0]
    print(f"  ID: {sample['question_id']}")
    print(f"  Type: {sample['question_type']}")
    print(f"  Resolution: {sample['resolution']}")
    print(f"  Connections: {list(sample['connections'].keys())}")


if __name__ == '__main__':
    main()
