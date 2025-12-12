#!/usr/bin/env python3
"""
Kalshi Personnel/Political Markets Benchmark

Evaluates the forecaster agent on political personnel decisions where LLMs
have a comparative advantage over quants (news-driven, no historical patterns).

Uses pre-collected dataset with Nov 2025 candlestick data for backtesting.
"""

import os
import sys
import json
import asyncio
import random
import argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional
from dataclasses import dataclass

from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent / '.env')


# =============================================================================
# Data Structures
# =============================================================================

@dataclass
class BacktestConfig:
    """Configuration for a single backtest."""
    market: dict
    prediction_date: datetime
    horizon_days: int
    market_price_at_prediction: float  # 0-1
    market_price_at_horizon: float     # 0-1 (outcome to predict)


@dataclass
class MultiBacktestConfig:
    """Configuration for multi-question backtest (end + high + low)."""
    market: dict
    prediction_date: datetime
    horizon_days: int
    lookback_days: int
    # Prices at prediction time
    market_price_at_prediction: float  # 0-1
    # Actual outcomes during horizon period
    market_price_at_horizon: float     # End price (0-1)
    period_high: float                 # Highest price during horizon period (0-1)
    period_low: float                  # Lowest price during horizon period (0-1)
    # Thresholds (from recent candles before prediction)
    high_threshold: float              # Recent high to beat (0-1)
    low_threshold: float               # Recent low to drop to (0-1)


# Question types for multi-question mode
QUESTION_TYPES = ['end', 'high', 'low']


# =============================================================================
# Dataset Loading
# =============================================================================

def load_dataset(path: str = "research/kalshi_personnel_markets_nov2025.json") -> dict:
    """Load the pre-collected personnel markets dataset."""
    with open(path) as f:
        return json.load(f)


def filter_by_category(markets: list[dict], categories: list[str]) -> list[dict]:
    """Filter markets by category."""
    if not categories:
        return markets
    return [m for m in markets if m.get('category') in categories]


def get_candlestick_price(candlesticks: list[dict], target_date: datetime) -> Optional[float]:
    """Get the closing price for a specific date from candlesticks."""
    target_ts_start = target_date.replace(hour=0, minute=0, second=0).timestamp()
    target_ts_end = target_date.replace(hour=23, minute=59, second=59).timestamp()

    for c in candlesticks:
        ts = c['end_period_ts']
        if target_ts_start <= ts <= target_ts_end:
            # Price is in cents (0-100), convert to probability (0-1)
            return c['price']['close'] / 100.0
    return None


def prepare_backtests(
    markets: list[dict],
    horizon_days: int = 5,
    prediction_offset_days: int = 10,  # How many days from start to predict
) -> list[BacktestConfig]:
    """
    Prepare backtest configurations from markets with candlestick data.

    For each market:
    1. Pick prediction_date = start + offset days
    2. Pick horizon_date = prediction_date + horizon days
    3. Get market prices at both dates
    """
    backtests = []

    for market in markets:
        candlesticks = market.get('candlesticks', [])
        if len(candlesticks) < prediction_offset_days + horizon_days + 1:
            continue

        # Get date range from candlesticks
        first_ts = candlesticks[0]['end_period_ts']
        last_ts = candlesticks[-1]['end_period_ts']
        first_date = datetime.fromtimestamp(first_ts)
        last_date = datetime.fromtimestamp(last_ts)

        # Prediction date is offset days from start
        prediction_date = first_date + timedelta(days=prediction_offset_days)
        horizon_date = prediction_date + timedelta(days=horizon_days)

        # Ensure horizon date is within our data
        if horizon_date > last_date:
            continue

        # Get prices
        price_at_prediction = get_candlestick_price(candlesticks, prediction_date)
        price_at_horizon = get_candlestick_price(candlesticks, horizon_date)

        if price_at_prediction is None or price_at_horizon is None:
            continue

        backtests.append(BacktestConfig(
            market=market,
            prediction_date=prediction_date,
            horizon_days=horizon_days,
            market_price_at_prediction=price_at_prediction,
            market_price_at_horizon=price_at_horizon,
        ))

    return backtests


def prepare_multi_backtests(
    markets: list[dict],
    horizon_days: int = 5,
    prediction_offset_days: int = 10,
    lookback_days: int = 7,
) -> list[MultiBacktestConfig]:
    """
    Prepare multi-question backtest configurations with high/low thresholds.

    For each market:
    1. Get prediction_date price
    2. Calculate high/low thresholds from lookback period BEFORE prediction
    3. Get actual high/low DURING horizon period (for scoring)
    """
    backtests = []

    for market in markets:
        candlesticks = market.get('candlesticks', [])
        # Need enough data for lookback + offset + horizon
        min_candles = lookback_days + prediction_offset_days + horizon_days + 1
        if len(candlesticks) < min_candles:
            continue

        # Get date range from candlesticks
        first_ts = candlesticks[0]['end_period_ts']
        last_ts = candlesticks[-1]['end_period_ts']
        first_date = datetime.fromtimestamp(first_ts)
        last_date = datetime.fromtimestamp(last_ts)

        # Prediction date is offset days from start
        prediction_date = first_date + timedelta(days=prediction_offset_days)
        horizon_date = prediction_date + timedelta(days=horizon_days)
        lookback_start = prediction_date - timedelta(days=lookback_days)

        # Ensure horizon date is within our data
        if horizon_date > last_date:
            continue

        # Get price at prediction
        price_at_prediction = get_candlestick_price(candlesticks, prediction_date)
        price_at_horizon = get_candlestick_price(candlesticks, horizon_date)

        if price_at_prediction is None or price_at_horizon is None:
            continue

        # Get lookback candles (before prediction) for thresholds
        lookback_candles = []
        for c in candlesticks:
            c_date = datetime.fromtimestamp(c['end_period_ts'])
            if lookback_start <= c_date < prediction_date:
                lookback_candles.append(c)

        if not lookback_candles:
            continue

        # Calculate thresholds from lookback period (convert cents to probability)
        high_threshold = max(c['price']['high'] for c in lookback_candles) / 100.0
        low_threshold = min(c['price']['low'] for c in lookback_candles) / 100.0

        # Get horizon candles (during prediction period) for actual outcomes
        horizon_candles = []
        for c in candlesticks:
            c_date = datetime.fromtimestamp(c['end_period_ts'])
            if prediction_date <= c_date <= horizon_date:
                horizon_candles.append(c)

        if not horizon_candles:
            continue

        # Calculate actual high/low during horizon period
        period_high = max(c['price']['high'] for c in horizon_candles) / 100.0
        period_low = min(c['price']['low'] for c in horizon_candles) / 100.0

        backtests.append(MultiBacktestConfig(
            market=market,
            prediction_date=prediction_date,
            horizon_days=horizon_days,
            lookback_days=lookback_days,
            market_price_at_prediction=price_at_prediction,
            market_price_at_horizon=price_at_horizon,
            period_high=period_high,
            period_low=period_low,
            high_threshold=high_threshold,
            low_threshold=low_threshold,
        ))

    return backtests


# =============================================================================
# Scoring Functions
# =============================================================================

def brier_score(prediction: float, outcome: float) -> float:
    """Calculate Brier score (lower is better, 0 = perfect)."""
    return (prediction - outcome) ** 2


def direction_correct(prediction: float, baseline: float, outcome: float) -> bool:
    """Check if prediction correctly predicted direction of movement."""
    pred_direction = prediction > baseline
    actual_direction = outcome > baseline
    return pred_direction == actual_direction


# =============================================================================
# Multi-Question Functions
# =============================================================================

def create_multi_questions(
    market: dict,
    config: MultiBacktestConfig,
) -> dict[str, 'MetaculusQuestion']:
    """
    Create end/high/low questions for a single market.

    Question types:
        - end: Binary - Will price be higher at horizon than now?
        - high: Numeric - What will be the highest price in the period? (0-100%)
        - low: Numeric - What will be the lowest price in the period? (0-100%)

    Returns:
        {'end': BinaryQuestion, 'high': NumericQuestion, 'low': NumericQuestion}
    """
    from forecasting_tools import BinaryQuestion, NumericQuestion

    ticker = market['ticker']
    title = market['title']

    questions = {}

    # End question (BINARY): Will price be higher at horizon than now?
    questions['end'] = BinaryQuestion(
        id_of_question=hash(f"{ticker}_end") % 100000,
        question_text=(
            f"Will the market probability for '{title}' be higher in {config.horizon_days} days "
            f"than the current price of {config.market_price_at_prediction:.1%}? "
            f"(Kalshi market {ticker})"
        ),
        page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
        api_json={
            "source": "kalshi",
            "ticker": ticker,
            "question_type": "end",
            "event_ticker": market.get('event_ticker'),
            "category": market.get('category'),
        }
    )
    questions['end'].published_time = config.prediction_date

    # High question (NUMERIC): What will be the highest price in the period?
    # Bounds: 0% to 100% (Kalshi prices are probabilities)
    questions['high'] = NumericQuestion(
        id_of_question=hash(f"{ticker}_high") % 100000,
        question_text=(
            f"What will be the HIGHEST market probability for '{title}' at any point "
            f"in the next {config.horizon_days} days? "
            f"(Current: {config.market_price_at_prediction:.1%}, "
            f"recent {config.lookback_days}-day high: {config.high_threshold:.1%}, "
            f"Kalshi market {ticker})"
        ),
        page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
        lower_bound=0.0,
        upper_bound=1.0,
        open_lower_bound=False,
        open_upper_bound=False,
        unit_of_measure="probability (0-1)",
        api_json={
            "source": "kalshi",
            "ticker": ticker,
            "question_type": "high",
            "current_price": config.market_price_at_prediction,
            "lookback_high": config.high_threshold,
            "event_ticker": market.get('event_ticker'),
            "category": market.get('category'),
        }
    )
    questions['high'].published_time = config.prediction_date

    # Low question (NUMERIC): What will be the lowest price in the period?
    # Bounds: 0% to 100% (Kalshi prices are probabilities)
    questions['low'] = NumericQuestion(
        id_of_question=hash(f"{ticker}_low") % 100000,
        question_text=(
            f"What will be the LOWEST market probability for '{title}' at any point "
            f"in the next {config.horizon_days} days? "
            f"(Current: {config.market_price_at_prediction:.1%}, "
            f"recent {config.lookback_days}-day low: {config.low_threshold:.1%}, "
            f"Kalshi market {ticker})"
        ),
        page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
        lower_bound=0.0,
        upper_bound=1.0,
        open_lower_bound=False,
        open_upper_bound=False,
        unit_of_measure="probability (0-1)",
        api_json={
            "source": "kalshi",
            "ticker": ticker,
            "question_type": "low",
            "current_price": config.market_price_at_prediction,
            "lookback_low": config.low_threshold,
            "event_ticker": market.get('event_ticker'),
            "category": market.get('category'),
        }
    )
    questions['low'].published_time = config.prediction_date

    return questions


def score_multi_results(
    predictions: dict[str, any],
    config: MultiBacktestConfig,
) -> dict[str, dict]:
    """
    Score all 3 predictions against actual outcomes.

    Args:
        predictions: {
            'end': 0.7,  # Binary probability
            'high': {'median': 0.45, 'percentiles': {...}},  # Numeric
            'low': {'median': 0.25, 'percentiles': {...}},   # Numeric
        }
        config: MultiBacktestConfig with actual outcomes

    Returns:
        {'end': {...}, 'high': {...}, 'low': {...}} with scores for each
    """
    # Actual outcomes
    actual_outcomes = {
        'end': config.market_price_at_horizon > config.market_price_at_prediction,  # Boolean
        'high': config.period_high,  # Numeric value (0-1)
        'low': config.period_low,    # Numeric value (0-1)
    }

    scores = {}

    # Score END (binary) - Brier score
    end_pred = predictions.get('end', 0.5)
    if isinstance(end_pred, dict):
        end_pred = end_pred.get('probability', 0.5)
    end_outcome = 1.0 if actual_outcomes['end'] else 0.0
    scores['end'] = {
        'prediction': end_pred,
        'outcome': actual_outcomes['end'],
        'outcome_value': end_outcome,
        'brier': (end_pred - end_outcome) ** 2,
        'correct': (end_pred > 0.5) == actual_outcomes['end'],
        'question_type': 'binary',
    }

    # Score HIGH (numeric) - Squared error from median
    high_pred = predictions.get('high', {})
    if isinstance(high_pred, dict):
        high_median = high_pred.get('median', high_pred.get('probability', 0.5))
    else:
        high_median = high_pred
    high_actual = actual_outcomes['high']
    scores['high'] = {
        'prediction': high_median,
        'outcome': high_actual,
        'outcome_value': high_actual,
        'squared_error': (high_median - high_actual) ** 2,
        'absolute_error': abs(high_median - high_actual),
        'question_type': 'numeric',
    }

    # Score LOW (numeric) - Squared error from median
    low_pred = predictions.get('low', {})
    if isinstance(low_pred, dict):
        low_median = low_pred.get('median', low_pred.get('probability', 0.5))
    else:
        low_median = low_pred
    low_actual = actual_outcomes['low']
    scores['low'] = {
        'prediction': low_median,
        'outcome': low_actual,
        'outcome_value': low_actual,
        'squared_error': (low_median - low_actual) ** 2,
        'absolute_error': abs(low_median - low_actual),
        'question_type': 'numeric',
    }

    return scores


# =============================================================================
# Main Benchmark
# =============================================================================

async def run_benchmark(
    dataset_path: str = "research/kalshi_personnel_markets_nov2025.json",
    categories: list[str] = None,
    n_questions: int = 10,
    horizon_days: int = 5,
    model: str = "sonnet",
    use_monitor: bool = True,
    dry_run: bool = True,
    seed: int = None,
    multi_question: bool = False,
    lookback_days: int = 7,
) -> list[dict]:
    """
    Run benchmark on personnel/political markets.

    For each market:
    1. Set prediction date in Nov 2025 (from candlestick data)
    2. Run forecaster with date cutoff
    3. Compare bot prediction vs market price at prediction time
    4. Score both against actual price at horizon

    If multi_question=True, also predicts high/low in addition to end.
    """

    # Set random seed for reproducibility
    if seed is not None:
        random.seed(seed)

    # Load dataset
    print(f"\nLoading dataset from {dataset_path}...")
    data = load_dataset(dataset_path)
    markets = data['markets']
    print(f"  Loaded {len(markets)} markets")

    # Filter by category
    if categories:
        markets = filter_by_category(markets, categories)
        print(f"  Filtered to {len(markets)} markets in categories: {categories}")

    # Prepare backtests (different functions for single vs multi)
    if multi_question:
        backtests = prepare_multi_backtests(markets, horizon_days=horizon_days, lookback_days=lookback_days)
        print(f"  Prepared {len(backtests)} valid multi-backtests (lookback={lookback_days}d)")
    else:
        backtests = prepare_backtests(markets, horizon_days=horizon_days)
        print(f"  Prepared {len(backtests)} valid backtests")

    if not backtests:
        print("ERROR: No valid backtests found!")
        return []

    # Sample if needed
    if len(backtests) > n_questions:
        backtests = random.sample(backtests, n_questions)

    print(f"\nSelected {len(backtests)} markets for evaluation:")
    for i, bt in enumerate(backtests, 1):
        m = bt.market
        print(f"  [{i}] {m['ticker']}: {m['title'][:50]}...")
        if multi_question:
            print(f"      Category: {m['category']} | Current: {bt.market_price_at_prediction:.0%}")
            print(f"      Thresholds: high={bt.high_threshold:.0%}, low={bt.low_threshold:.0%}")
        else:
            print(f"      Category: {m['category']} | Market at prediction: {bt.market_price_at_prediction:.0%}")

    # Import forecaster
    from src.agents.forecaster import ForecasterAgent
    from forecasting_tools import BinaryQuestion

    results = []

    mode_str = "MULTI-QUESTION (end+high+low)" if multi_question else "SINGLE-QUESTION"
    print(f"\n{'='*70}")
    print(f"RUNNING FORECASTER - {mode_str} (model={model}, monitor={use_monitor})")
    print(f"{'='*70}\n")

    for i, bt in enumerate(backtests, 1):
        market = bt.market
        print(f"\n[{i}/{len(backtests)}] {market['ticker']}")
        print(f"  Question: {market['title']}")
        print(f"  Category: {market['category']}")
        print(f"  Prediction date: {bt.prediction_date.date()}")
        print(f"  Market price at prediction: {bt.market_price_at_prediction:.1%}")
        print(f"  Market price at horizon (+{bt.horizon_days}d): {bt.market_price_at_horizon:.1%}")

        if multi_question:
            # Multi-question mode: run end + high + low questions in SINGLE agent run
            print(f"  High threshold: {bt.high_threshold:.1%} (actual high: {bt.period_high:.1%})")
            print(f"  Low threshold: {bt.low_threshold:.1%} (actual low: {bt.period_low:.1%})")

            questions = create_multi_questions(market, bt)

            try:
                # Run all questions together with shared research
                print(f"\n  Running forecaster for all 3 questions (shared research)...")
                agent = ForecasterAgent(
                    model=model,
                    monitor_enabled=use_monitor,
                )
                multi_results = await agent.run_multi(
                    questions=questions,
                    use_date_cutoff=True,
                    dry_run=dry_run,
                )

                # Extract predictions from results (handle binary vs numeric)
                predictions = {}
                for qtype in QUESTION_TYPES:
                    result = multi_results[qtype]
                    if qtype == 'end':
                        # Binary question - use probability
                        predictions[qtype] = result.probability
                    else:
                        # Numeric question (high/low) - MUST have median in metadata
                        if hasattr(result, 'metadata') and result.metadata:
                            submission = result.metadata.get('submission', {})
                            if 'median' not in submission:
                                raise ValueError(f"Numeric question '{qtype}' missing median in submission. Got: {submission}")
                            predictions[qtype] = {'median': submission['median']}
                        else:
                            raise ValueError(f"Numeric question '{qtype}' has no metadata/submission. Cannot extract median.")

                # Print predictions with appropriate formatting
                for qtype in QUESTION_TYPES:
                    pred = predictions[qtype]
                    if qtype == 'end':
                        print(f"    {qtype.upper()}: {pred:.1%} (binary)")
                    else:
                        median = pred['median'] if isinstance(pred, dict) else pred
                        print(f"    {qtype.upper()}: {median:.3f} (numeric, as probability)")

                # Score all predictions
                scores = score_multi_results(predictions, bt)

                # Print summary for this market
                print(f"\n  MULTI-QUESTION RESULTS:")
                for qtype in QUESTION_TYPES:
                    s = scores[qtype]
                    if s['question_type'] == 'binary':
                        outcome_str = "YES" if s['outcome'] else "NO"
                        correct_str = "✓" if s['correct'] else "✗"
                        print(f"    {qtype:4}: pred={s['prediction']:.1%}, actual={outcome_str}, brier={s['brier']:.4f} [{correct_str}]")
                    else:  # numeric
                        print(f"    {qtype:4}: pred={s['prediction']:.3f}, actual={s['outcome']:.3f}, sq_err={s['squared_error']:.4f}, abs_err={s['absolute_error']:.3f}")

                # Count "correct" only for binary (end), numeric uses error metrics
                num_correct_binary = sum(1 for qtype, s in scores.items() if s['question_type'] == 'binary' and s.get('correct', False))
                total_binary = sum(1 for s in scores.values() if s['question_type'] == 'binary')
                print(f"    Binary correct: {num_correct_binary}/{total_binary}")

                # Calculate total error for numeric questions
                numeric_errors = [s['absolute_error'] for s in scores.values() if s['question_type'] == 'numeric']
                if numeric_errors:
                    avg_numeric_error = sum(numeric_errors) / len(numeric_errors)
                    print(f"    Numeric avg abs error: {avg_numeric_error:.3f}")

                # For backward compat in results, set num_correct based on binary only
                num_correct = num_correct_binary
                print(f"    Correct: {num_correct}/3")

                results.append({
                    "ticker": market['ticker'],
                    "title": market['title'],
                    "category": market['category'],
                    "prediction_date": bt.prediction_date.isoformat(),
                    "horizon_days": bt.horizon_days,
                    "lookback_days": bt.lookback_days,
                    "market_at_prediction": bt.market_price_at_prediction,
                    "market_at_horizon": bt.market_price_at_horizon,
                    "period_high": bt.period_high,
                    "period_low": bt.period_low,
                    "high_threshold": bt.high_threshold,
                    "low_threshold": bt.low_threshold,
                    "predictions": predictions,
                    "scores": scores,
                    "num_correct": num_correct,
                    "multi_question": True,
                    "success": True,
                })

            except Exception as e:
                print(f"  ERROR: {e}")
                import traceback
                traceback.print_exc()
                results.append({
                    "ticker": market['ticker'],
                    "title": market['title'],
                    "category": market['category'],
                    "error": str(e),
                    "multi_question": True,
                    "success": False,
                })

        else:
            # Single question mode (original behavior)
            # Create question for forecaster
            question = BinaryQuestion(
                id_of_question=hash(market['ticker']) % 100000,
                question_text=market['title'],
                page_url=market.get('url', f"https://kalshi.com/markets/{market['ticker'].lower()}"),
                api_json={
                    "source": "kalshi",
                    "ticker": market['ticker'],
                    "event_ticker": market.get('event_ticker'),
                    "category": market.get('category'),
                }
            )

            # Set backtest date
            question.published_time = bt.prediction_date

            try:
                # Run forecaster
                agent = ForecasterAgent(
                    model=model,
                    monitor_enabled=use_monitor,
                )
                result = await agent.run(question, use_date_cutoff=True, dry_run=dry_run)

                bot_prediction = result.probability
                market_prediction = bt.market_price_at_prediction
                outcome = bt.market_price_at_horizon

                # Score both predictions against the horizon outcome
                bot_brier = brier_score(bot_prediction, outcome)
                market_brier = brier_score(market_prediction, outcome)

                # Positive delta = bot beat market
                delta = market_brier - bot_brier

                # Direction accuracy
                bot_direction = direction_correct(bot_prediction, market_prediction, outcome)

                print(f"  Bot prediction: {bot_prediction:.1%}")
                print(f"  Bot Brier: {bot_brier:.4f} | Market Brier: {market_brier:.4f}")
                print(f"  Delta: {delta:+.4f} ({'BOT WINS' if delta > 0 else 'MARKET WINS'})")
                print(f"  Direction correct: {bot_direction}")

                results.append({
                    "ticker": market['ticker'],
                    "title": market['title'],
                    "category": market['category'],
                    "prediction_date": bt.prediction_date.isoformat(),
                    "horizon_days": bt.horizon_days,
                    "market_at_prediction": market_prediction,
                    "market_at_horizon": outcome,
                    "bot_prediction": bot_prediction,
                    "bot_brier": bot_brier,
                    "market_brier": market_brier,
                    "delta": delta,
                    "bot_wins": delta > 0,
                    "direction_correct": bot_direction,
                    "multi_question": False,
                    "success": True,
                })

            except Exception as e:
                print(f"  ERROR: {e}")
                import traceback
                traceback.print_exc()
                results.append({
                    "ticker": market['ticker'],
                    "title": market['title'],
                    "category": market['category'],
                    "error": str(e),
                    "multi_question": False,
                    "success": False,
                })

    # Summary
    print(f"\n{'='*70}")
    print("BENCHMARK RESULTS SUMMARY")
    print(f"{'='*70}")

    successful = [r for r in results if r.get("success")]

    # Initialize summary variables
    summary_data = {
        "total": len(results),
        "successful": len(successful),
        "multi_question": multi_question,
    }

    if successful:
        if multi_question:
            # Multi-question summary
            print(f"\nSuccessful forecasts: {len(successful)}/{len(results)} markets")
            print(f"Questions per market: 3 (end + high + low)")
            print(f"Total questions: {len(successful) * 3}")

            # Aggregate by question type - separate binary and numeric
            print(f"\nBinary Question Results (end):")
            print(f"  {'Type':8} {'Accuracy':>10} {'Avg Brier':>12} {'Outcomes':>12}")
            print(f"  {'-'*8} {'-'*10} {'-'*12} {'-'*12}")

            # Binary questions (end)
            for qtype in ['end']:
                type_results = [(r['predictions'][qtype], r['scores'][qtype]) for r in successful]
                accuracy = sum(1 for _, s in type_results if s.get('correct', False)) / len(type_results)
                avg_brier = sum(s['brier'] for _, s in type_results) / len(type_results)
                outcomes_yes = sum(1 for _, s in type_results if s['outcome'])
                print(f"  {qtype:8} {accuracy:>9.1%} {avg_brier:>12.4f} {outcomes_yes:>4}/{len(type_results)} yes")

                summary_data[f"{qtype}_accuracy"] = accuracy
                summary_data[f"{qtype}_avg_brier"] = avg_brier

            # Numeric questions (high, low)
            print(f"\nNumeric Question Results (high/low):")
            print(f"  {'Type':8} {'Avg Sq Err':>12} {'Avg Abs Err':>12} {'Mean Actual':>12}")
            print(f"  {'-'*8} {'-'*12} {'-'*12} {'-'*12}")

            for qtype in ['high', 'low']:
                type_results = [(r['predictions'][qtype], r['scores'][qtype]) for r in successful]
                avg_sq_err = sum(s['squared_error'] for _, s in type_results) / len(type_results)
                avg_abs_err = sum(s['absolute_error'] for _, s in type_results) / len(type_results)
                mean_actual = sum(s['outcome'] for _, s in type_results) / len(type_results)
                print(f"  {qtype:8} {avg_sq_err:>12.4f} {avg_abs_err:>12.4f} {mean_actual:>12.3f}")

                summary_data[f"{qtype}_avg_squared_error"] = avg_sq_err
                summary_data[f"{qtype}_avg_absolute_error"] = avg_abs_err
                summary_data[f"{qtype}_mean_actual"] = mean_actual

            # Binary accuracy summary
            binary_correct = sum(r['num_correct'] for r in successful)
            total_binary = len(successful)  # 1 binary question per market
            print(f"\nBinary Question Accuracy (end):")
            print(f"  Correct: {binary_correct}/{total_binary} ({binary_correct/total_binary:.1%})")

            summary_data["binary_accuracy"] = binary_correct / total_binary

            # Numeric error summary across high+low
            all_numeric_errors = []
            for r in successful:
                for qtype in ['high', 'low']:
                    all_numeric_errors.append(r['scores'][qtype]['absolute_error'])
            overall_numeric_mae = sum(all_numeric_errors) / len(all_numeric_errors)
            print(f"\nNumeric Question Error (high + low combined):")
            print(f"  Mean Absolute Error: {overall_numeric_mae:.4f}")

            summary_data["numeric_mae"] = overall_numeric_mae

            # By category
            categories_seen = set(r['category'] for r in successful)
            if len(categories_seen) > 1:
                print(f"\nBy Category:")
                for cat in sorted(categories_seen):
                    cat_results = [r for r in successful if r['category'] == cat]
                    cat_binary_correct = sum(r['num_correct'] for r in cat_results)
                    cat_binary_total = len(cat_results)
                    cat_numeric_errors = []
                    for r in cat_results:
                        for qtype in ['high', 'low']:
                            cat_numeric_errors.append(r['scores'][qtype]['absolute_error'])
                    cat_mae = sum(cat_numeric_errors) / len(cat_numeric_errors) if cat_numeric_errors else 0
                    print(f"  {cat}: binary={cat_binary_correct}/{cat_binary_total} ({cat_binary_correct/cat_binary_total:.1%}), numeric MAE={cat_mae:.3f} ({len(cat_results)} markets)")

        else:
            # Single-question summary (original)
            avg_bot_brier = sum(r["bot_brier"] for r in successful) / len(successful)
            avg_market_brier = sum(r["market_brier"] for r in successful) / len(successful)
            avg_delta = sum(r["delta"] for r in successful) / len(successful)
            bot_wins = sum(1 for r in successful if r["bot_wins"])
            direction_correct_count = sum(1 for r in successful if r["direction_correct"])

            print(f"\nSuccessful forecasts: {len(successful)}/{len(results)}")
            print(f"\nBrier Scores (lower is better):")
            print(f"  Bot average:    {avg_bot_brier:.4f}")
            print(f"  Market average: {avg_market_brier:.4f}")
            print(f"  Average delta:  {avg_delta:+.4f} ({'BOT EDGE' if avg_delta > 0 else 'NO EDGE'})")
            print(f"\nWin Rate:")
            print(f"  Bot beat market: {bot_wins}/{len(successful)} ({bot_wins/len(successful):.1%})")
            print(f"  Direction correct: {direction_correct_count}/{len(successful)} ({direction_correct_count/len(successful):.1%})")

            summary_data["avg_bot_brier"] = avg_bot_brier
            summary_data["avg_market_brier"] = avg_market_brier
            summary_data["avg_delta"] = avg_delta
            summary_data["bot_win_rate"] = bot_wins / len(successful)

            # By category
            categories_seen = set(r['category'] for r in successful)
            if len(categories_seen) > 1:
                print(f"\nBy Category:")
                for cat in sorted(categories_seen):
                    cat_results = [r for r in successful if r['category'] == cat]
                    cat_delta = sum(r['delta'] for r in cat_results) / len(cat_results)
                    cat_wins = sum(1 for r in cat_results if r['bot_wins'])
                    print(f"  {cat}: delta={cat_delta:+.4f}, wins={cat_wins}/{len(cat_results)}")
    else:
        print("No successful forecasts!")

    # Save results
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    mode_suffix = "multi" if multi_question else "single"
    output_dir = Path("scores") / f"kalshi_personnel_{mode_suffix}_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    results_file = output_dir / "results.json"
    with open(results_file, 'w') as f:
        json.dump({
            "config": {
                "dataset": dataset_path,
                "categories": categories,
                "n_questions": n_questions,
                "horizon_days": horizon_days,
                "lookback_days": lookback_days if multi_question else None,
                "model": model,
                "use_monitor": use_monitor,
                "seed": seed,
                "multi_question": multi_question,
            },
            "summary": summary_data,
            "results": results,
        }, f, indent=2, default=str)

    print(f"\nResults saved to: {results_file}")

    return results


async def main():
    parser = argparse.ArgumentParser(description="Kalshi Personnel Markets Benchmark")
    parser.add_argument("-n", type=int, default=10, help="Number of markets to evaluate")
    parser.add_argument("--dataset", type=str, default="research/kalshi_personnel_markets_nov2025.json",
                        help="Path to dataset JSON file")
    parser.add_argument("--category", type=str, default=None,
                        help="Filter by category (comma-separated, e.g., FED_CHAIR_NOMINATION,CABINET_DEPARTURE)")
    parser.add_argument("--horizon", type=int, default=5, help="Prediction horizon in days")
    parser.add_argument("--model", type=str, default="sonnet", help="Agent model to use")
    parser.add_argument("--monitor-model", type=str, default="none", help="Monitor model (default: none)")
    parser.add_argument("--monitor", action="store_true", default=False, help="Enable reasoning monitor")
    parser.add_argument("--no-monitor", action="store_true", help="Disable reasoning monitor")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Don't submit to API")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    parser.add_argument("--list-categories", action="store_true", help="List available categories and exit")
    parser.add_argument("--single", action="store_true", help="Single question mode (end only, no high/low)")
    parser.add_argument("--lookback", type=int, default=7, help="Days to look back for high/low thresholds (default: 7)")

    args = parser.parse_args()

    # List categories mode
    if args.list_categories:
        data = load_dataset(args.dataset)
        categories = {}
        for m in data['markets']:
            cat = m.get('category', 'OTHER')
            categories[cat] = categories.get(cat, 0) + 1
        print("Available categories:")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            print(f"  {cat}: {count} markets")
        sys.exit(0)

    # Parse categories
    categories = None
    if args.category:
        categories = [c.strip() for c in args.category.split(',')]

    # Determine monitor setting
    use_monitor = args.monitor
    if args.no_monitor:
        use_monitor = False

    # Multi-question is default for trading (need all 3 predictions)
    multi_question = not args.single

    # Set up TeeLogger and scores folder for multi-question mode
    tee_logger = None
    scores_dir = None

    if multi_question:
        from src.backtesting.kalshi_scorer import TeeLogger, create_kalshi_scores_folder

        # Create scores folder early to start logging
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        model_safe = args.model.replace("/", "_")
        monitor_safe = args.monitor_model.replace("/", "_") if args.monitor_model != "none" else "none"
        scores_dir = Path("scores/kalshi") / f"{timestamp}_agent-{model_safe}_monitor-{monitor_safe}"
        scores_dir.mkdir(parents=True, exist_ok=True)

        # Start logging
        tee_logger = TeeLogger(scores_dir / "evaluation_log.txt")
        tee_logger.start()
        print(f"Logging output to: {scores_dir / 'evaluation_log.txt'}")

    # Run benchmark
    results = await run_benchmark(
        dataset_path=args.dataset,
        categories=categories,
        n_questions=args.n,
        horizon_days=args.horizon,
        model=args.model,
        use_monitor=use_monitor,
        dry_run=args.dry_run,
        seed=args.seed,
        multi_question=multi_question,
        lookback_days=args.lookback,
    )

    # Create scores folder with all reports and graphs
    if multi_question and results and scores_dir:
        from src.backtesting.kalshi_scorer import (
            _generate_kalshi_readme,
            _generate_kalshi_question_report,
            _save_question_submission,
            _save_question_result,
            plot_binary_aggregate,
            plot_numeric_aggregate,
            QUESTION_TYPE_MAP,
        )

        config = {
            "dataset": args.dataset,
            "categories": categories,
            "n_questions": args.n,
            "horizon_days": args.horizon,
            "lookback_days": args.lookback,
            "model": args.model,
            "monitor_model": args.monitor_model,
            "use_monitor": use_monitor,
            "seed": args.seed,
        }

        # Process each successful market result
        successful = [r for r in results if r.get('success')]
        for r in successful:
            ticker = r['ticker']
            predictions = r.get('predictions', {})
            scores = r.get('scores', {})

            for qtype_short, qtype_full in QUESTION_TYPE_MAP.items():
                pred = predictions.get(qtype_short)
                score = scores.get(qtype_short, {})

                _generate_kalshi_question_report(
                    scores_dir=scores_dir,
                    ticker=ticker,
                    qtype=qtype_full,
                    market_result=r,
                    question_score=score,
                    prediction=pred,
                )
                _save_question_submission(scores_dir, ticker, qtype_full, pred, score, r)
                _save_question_result(scores_dir, ticker, qtype_full, pred, score, r)

        # Generate aggregate graphs
        print(f"\n📊 Generating aggregate graphs...")
        plot_binary_aggregate(successful, scores_dir)
        plot_numeric_aggregate(successful, 'high', scores_dir)
        plot_numeric_aggregate(successful, 'low', scores_dir)

        # Generate README
        _generate_kalshi_readme(scores_dir, results, config)

        # Save full results.json
        results_path = scores_dir / "results.json"
        with open(results_path, 'w') as f:
            json.dump({
                'config': config,
                'results': results,
                'summary': {
                    'total_markets': len(results),
                    'successful': len(successful),
                    'failed': len(results) - len(successful),
                }
            }, f, indent=2, default=str)

        print(f"\n✅ Scores saved to: {scores_dir}")

    # Stop logging
    if tee_logger:
        tee_logger.stop()
        print(f"Full log saved to: {scores_dir / 'evaluation_log.txt'}")

    # Exit code based on success rate
    success_rate = sum(1 for r in results if r.get("success")) / len(results) if results else 0
    sys.exit(0 if success_rate >= 0.5 else 1)


if __name__ == "__main__":
    asyncio.run(main())
