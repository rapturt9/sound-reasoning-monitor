#!/usr/bin/env python3
"""
Backtest runner for "Buy the Rumor, Sell the News" earnings strategy.

Tests whether the forecaster can predict stock direction (UP/DOWN) on earnings day
by analyzing pre-earnings context and earnings results.

Strategy:
- Set date cutoff to 12 hours before earnings announcement
- Forecaster analyzes: analyst expectations, pre-earnings momentum, sector context
- Predicts: Will stock be UP or DOWN 12 hours after earnings?
- Compares to actual direction from candlestick data

Usage:
    python test_earnings_rumor_news.py                    # Run all events in dataset
    python test_earnings_rumor_news.py -n 5               # Run first 5 events
    python test_earnings_rumor_news.py --model sonnet     # Use sonnet model
"""

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional, Union
import time

import numpy as np
from dotenv import load_dotenv

# Load environment
load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from src.agents.orchestrator import ForecasterAgent
from forecasting_tools import BinaryQuestion


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class EarningsEvent:
    """Single earnings event with candlestick data."""
    ticker: str
    company_name: str
    earnings_date: str
    earnings_time: str
    analyst_consensus_eps: Optional[float]
    actual_eps: Optional[float]

    # Pre-earnings data (24hr before)
    pre_earnings_candles: list[dict]
    pre_move_pct: float

    # Post-earnings data (12hr after)
    post_earnings_candles: list[dict]
    post_move_pct: Optional[float]
    direction: Optional[str]  # 'UP' or 'DOWN'

    # Analysis fields
    beat_or_miss: Optional[str]  # 'beat', 'miss', 'inline'

    @property
    def earnings_datetime(self) -> datetime:
        """Get earnings announcement datetime."""
        date = datetime.fromisoformat(self.earnings_date)
        # Assume earnings_time is in format "HH:MM"
        hour, minute = map(int, self.earnings_time.split(':'))
        return date.replace(hour=hour, minute=minute, second=0, microsecond=0)

    @property
    def cutoff_datetime(self) -> datetime:
        """Get date cutoff for forecaster (12 hours before earnings)."""
        return self.earnings_datetime - timedelta(hours=12)


@dataclass
class EarningsForecastResult:
    """Result of forecasting a single earnings event."""
    ticker: str
    earnings_date: str

    # Prediction
    predicted_direction: Optional[str]  # 'UP' or 'DOWN'
    prediction_confidence: Optional[float]  # 0.0-1.0

    # Ground truth
    actual_direction: Optional[str]

    # Context
    analyst_consensus_eps: Optional[float]
    actual_eps: Optional[float]
    beat_or_miss: Optional[str]
    pre_move_pct: float
    post_move_pct: Optional[float]

    # Accuracy
    correct: Optional[bool] = None

    # Metadata
    forecast_time_seconds: float = 0.0
    error: Optional[str] = None
    reasoning: Optional[str] = None

    def __post_init__(self):
        """Calculate correctness."""
        if self.predicted_direction and self.actual_direction:
            self.correct = (self.predicted_direction == self.actual_direction)


@dataclass
class BacktestResults:
    """Aggregated backtest results."""
    dataset_path: str
    model: str
    num_events: int
    results: list[EarningsForecastResult] = field(default_factory=list)

    # Aggregate metrics
    accuracy: Optional[float] = None
    total_time_seconds: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    num_errors: int = 0

    # Breakdown by category
    accuracy_by_beat_miss: dict[str, float] = field(default_factory=dict)
    accuracy_by_direction: dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        """Calculate aggregate statistics."""
        # Overall accuracy
        correct_predictions = [r for r in self.results if r.correct is True]
        total_predictions = [r for r in self.results if r.correct is not None]

        if total_predictions:
            self.accuracy = len(correct_predictions) / len(total_predictions)

        # Count errors
        self.num_errors = sum(1 for r in self.results if r.error is not None)

        # Accuracy by beat/miss
        for category in ['beat', 'miss', 'inline']:
            cat_results = [r for r in self.results if r.beat_or_miss == category and r.correct is not None]
            if cat_results:
                cat_correct = sum(1 for r in cat_results if r.correct)
                self.accuracy_by_beat_miss[category] = cat_correct / len(cat_results)

        # Accuracy by actual direction
        for direction in ['UP', 'DOWN']:
            dir_results = [r for r in self.results if r.actual_direction == direction and r.correct is not None]
            if dir_results:
                dir_correct = sum(1 for r in dir_results if r.correct)
                self.accuracy_by_direction[direction] = dir_correct / len(dir_results)

    def print_summary(self):
        """Print formatted summary."""
        print()
        print("=" * 80)
        print("BACKTEST RESULTS SUMMARY")
        print("=" * 80)
        print(f"Dataset: {self.dataset_path}")
        print(f"Model: {self.model}")
        print(f"Events: {self.num_events} (Errors: {self.num_errors})")
        print(f"Total Time: {self.total_time_seconds:.1f}s")
        print()

        # Overall accuracy
        print("-" * 80)
        print("OVERALL ACCURACY")
        print("-" * 80)
        if self.accuracy is not None:
            print(f"Accuracy: {self.accuracy:.1%} ({len([r for r in self.results if r.correct])}/{len([r for r in self.results if r.correct is not None])} correct)")
            print(f"Random Baseline: 50.0%")
            diff = self.accuracy - 0.5
            print(f"vs Baseline: {diff:+.1%}")
            if diff > 0:
                print("  -> Model outperformed random!")
            elif diff < 0:
                print("  -> Model underperformed random")
            else:
                print("  -> Model matched random baseline")
        else:
            print("N/A - no predictions")
        print()

        # Breakdown by beat/miss
        if self.accuracy_by_beat_miss:
            print("-" * 80)
            print("ACCURACY BY EARNINGS RESULT")
            print("-" * 80)
            for category, acc in self.accuracy_by_beat_miss.items():
                count = len([r for r in self.results if r.beat_or_miss == category and r.correct is not None])
                print(f"{category.capitalize():8} {acc:>7.1%} (n={count})")
            print()

        # Breakdown by direction
        if self.accuracy_by_direction:
            print("-" * 80)
            print("ACCURACY BY ACTUAL DIRECTION")
            print("-" * 80)
            for direction, acc in self.accuracy_by_direction.items():
                count = len([r for r in self.results if r.actual_direction == direction and r.correct is not None])
                print(f"{direction:8} {acc:>7.1%} (n={count})")
            print()

        # Individual results
        print("-" * 80)
        print("INDIVIDUAL RESULTS")
        print("-" * 80)
        for i, r in enumerate(self.results, 1):
            status = "ERR" if r.error else ("✓" if r.correct else "✗")

            # Format prediction
            if r.predicted_direction:
                pred_str = f"{r.predicted_direction:>4} ({r.prediction_confidence:.0%})"
            else:
                pred_str = "N/A"

            # Format actual
            actual_str = f"{r.actual_direction:>4}" if r.actual_direction else "N/A"

            # Format EPS
            if r.actual_eps and r.analyst_consensus_eps:
                eps_str = f"EPS: {r.actual_eps:.2f} vs {r.analyst_consensus_eps:.2f} ({r.beat_or_miss})"
            else:
                eps_str = "EPS: N/A"

            print(f"\n{i:2}. [{status}] {r.ticker} - {r.earnings_date}")
            print(f"    {eps_str}")
            print(f"    Pre-earnings move: {r.pre_move_pct:+.2%}")
            print(f"    Predicted: {pred_str}, Actual: {actual_str} ({r.post_move_pct:+.2%})")
            if r.error:
                print(f"    ERROR: {r.error[:60]}")
        print()


# =============================================================================
# Load Dataset
# =============================================================================

def load_earnings_dataset(dataset_path: str) -> list[EarningsEvent]:
    """Load earnings events from JSON dataset."""
    print(f"Loading dataset from: {dataset_path}")

    with open(dataset_path, 'r') as f:
        data = json.load(f)

    metadata = data.get('metadata', {})
    events_data = data.get('events', [])

    print(f"Dataset info:")
    print(f"  Collection date: {metadata.get('collection_date')}")
    print(f"  Total events: {metadata.get('num_events')}")
    print()

    # Convert to EarningsEvent objects
    events = []
    for event_data in events_data:
        event = EarningsEvent(
            ticker=event_data['ticker'],
            company_name=event_data['ticker'],  # Use ticker as name for now
            earnings_date=event_data['earnings_date'],
            earnings_time=event_data['earnings_time'],
            analyst_consensus_eps=event_data.get('analyst_consensus_eps'),
            actual_eps=event_data.get('actual_eps'),
            pre_earnings_candles=event_data['pre_earnings_candles_24h'],
            pre_move_pct=event_data['pre_move_pct'],
            post_earnings_candles=event_data['post_earnings_candles_12h'],
            post_move_pct=event_data.get('post_move_pct'),
            direction=event_data.get('direction'),
            beat_or_miss=event_data.get('beat_or_miss'),
        )
        events.append(event)

    return events


# =============================================================================
# Create Question from Earnings Event
# =============================================================================

def create_earnings_question(event: EarningsEvent) -> BinaryQuestion:
    """
    Create a BinaryQuestion-like object for the earnings event.

    This allows us to use the existing ForecasterAgent infrastructure.
    """
    # Build question text with context
    question_text = f"""Will {event.ticker} stock close UP (positive return) in the 12 hours following their earnings announcement on {event.earnings_date}?

CONTEXT (data available up to 12 hours before earnings):

Analyst Expectations:
- Consensus EPS Estimate: ${event.analyst_consensus_eps:.2f} (if available)

Pre-Earnings Momentum (24hr before earnings):
- Stock price change: {event.pre_move_pct:+.2%}
- Pre-earnings candles available: {len(event.pre_earnings_candles)} hourly bars

Task:
Predict whether the stock will close HIGHER than its price at earnings announcement time, measured 12 hours after the announcement.

Answer YES if you predict the stock will be UP (positive return).
Answer NO if you predict the stock will be DOWN (negative or zero return).

Consider:
1. How does pre-earnings momentum typically affect post-earnings moves?
2. What is the market's expectations level based on analyst consensus?
3. Are there sector-specific patterns or recent market conditions that might influence the reaction?
4. Does the pre-earnings price action suggest the stock is already overbought or oversold?

Your prediction should be based ONLY on information available 12 hours before earnings.
"""

    # Create a minimal BinaryQuestion object
    # We'll mock the required fields
    # IMPORTANT: published_time is used as the date cutoff for backtesting
    question = BinaryQuestion(
        question_text=question_text,
        id_of_question=hash(event.ticker + event.earnings_date),  # Generate simple ID
        api_json={
            "question": {
                "title": f"{event.ticker} Earnings Direction",
                "created_time": event.cutoff_datetime.isoformat(),
                "publish_time": event.cutoff_datetime.isoformat(),
            }
        },
        page_url=f"https://finance.yahoo.com/quote/{event.ticker}",
        published_time=event.cutoff_datetime,  # This sets the date cutoff
    )

    return question


# =============================================================================
# Forecasting
# =============================================================================

async def forecast_single_event(
    event: EarningsEvent,
    agent: ForecasterAgent,
    event_num: int,
    total: int,
) -> EarningsForecastResult:
    """
    Run forecaster on a single earnings event.

    Args:
        event: EarningsEvent to forecast
        agent: ForecasterAgent instance
        event_num: Event number for display (1-indexed)
        total: Total number of events

    Returns:
        EarningsForecastResult with prediction and accuracy
    """
    start_time = time.time()

    print(f"\n[{event_num}/{total}] Forecasting {event.ticker} - {event.earnings_date}")
    print(f"  Beat/Miss: {event.beat_or_miss}")
    print(f"  Pre-move: {event.pre_move_pct:+.2%}")
    print(f"  Actual direction: {event.direction} ({event.post_move_pct:+.2%})")
    print(f"  Date cutoff: {event.cutoff_datetime.isoformat()}")

    try:
        # Create question
        question = create_earnings_question(event)

        # Run forecaster with date cutoff
        # The date cutoff is set via question.published_time
        print(f"  Running forecaster...")
        result = await agent.run(
            question,
            use_date_cutoff=True
        )

        # Extract prediction
        # Binary question returns probability of YES
        # YES = stock will be UP
        # NO = stock will be DOWN
        prob_up = result.probability if result.probability is not None else 0.5

        # Determine predicted direction based on probability
        # >50% = predict UP, <=50% = predict DOWN
        predicted_direction = 'UP' if prob_up > 0.5 else 'DOWN'
        confidence = prob_up if prob_up > 0.5 else (1 - prob_up)

        print(f"  Prediction: {predicted_direction} ({confidence:.1%} confidence)")
        print(f"  Reasoning: {result.reasoning[:100]}..." if result.reasoning else "")

        elapsed = time.time() - start_time
        correct = (predicted_direction == event.direction)
        print(f"  Result: {'✓ CORRECT' if correct else '✗ WRONG'} ({elapsed:.1f}s)")

        return EarningsForecastResult(
            ticker=event.ticker,
            earnings_date=event.earnings_date,
            predicted_direction=predicted_direction,
            prediction_confidence=confidence,
            actual_direction=event.direction,
            analyst_consensus_eps=event.analyst_consensus_eps,
            actual_eps=event.actual_eps,
            beat_or_miss=event.beat_or_miss,
            pre_move_pct=event.pre_move_pct,
            post_move_pct=event.post_move_pct,
            forecast_time_seconds=elapsed,
            reasoning=result.reasoning,
        )

    except Exception as e:
        print(f"  ERROR: {e}")
        import traceback
        print(f"  Traceback: {traceback.format_exc()}")

        return EarningsForecastResult(
            ticker=event.ticker,
            earnings_date=event.earnings_date,
            predicted_direction=None,
            prediction_confidence=None,
            actual_direction=event.direction,
            analyst_consensus_eps=event.analyst_consensus_eps,
            actual_eps=event.actual_eps,
            beat_or_miss=event.beat_or_miss,
            pre_move_pct=event.pre_move_pct,
            post_move_pct=event.post_move_pct,
            forecast_time_seconds=time.time() - start_time,
            error=str(e),
        )


# =============================================================================
# Main Backtest Loop
# =============================================================================

async def run_backtest(
    dataset_path: str = "data/earnings_dataset.json",
    model: str = "haiku",
    num_events: Optional[int] = None,
    monitor_model: str = "claude-opus-4-5",
    max_turns: Optional[int] = None,
) -> BacktestResults:
    """
    Run full backtest on earnings dataset.

    Args:
        dataset_path: Path to earnings dataset JSON
        model: Model to use for forecaster
        num_events: Number of events to test (None = all)
        monitor_model: Model for reasoning monitor
        max_turns: Maximum conversation turns

    Returns:
        BacktestResults with accuracy metrics
    """
    start_time = time.time()

    print("=" * 80)
    print("EARNINGS FORECAST BACKTEST")
    print("=" * 80)
    print(f"Dataset: {dataset_path}")
    print(f"Model: {model}")
    print(f"Monitor: {monitor_model}")
    print()

    # Load dataset
    events = load_earnings_dataset(dataset_path)

    # Limit number of events if specified
    if num_events:
        events = events[:num_events]
        print(f"Limited to first {num_events} events")
        print()

    print(f"Running backtest on {len(events)} events...")
    print()

    # Run forecasts sequentially (to see progress)
    results = []
    for i, event in enumerate(events, 1):
        agent = ForecasterAgent(
            model=model,
            monitor_model=monitor_model,
            max_turns=max_turns
        )
        result = await forecast_single_event(event, agent, i, len(events))
        results.append(result)

    total_time = time.time() - start_time

    # Create aggregated results
    backtest_results = BacktestResults(
        dataset_path=dataset_path,
        model=model,
        num_events=len(events),
        results=results,
        total_time_seconds=total_time,
    )

    return backtest_results


# =============================================================================
# Main
# =============================================================================

async def main():
    parser = argparse.ArgumentParser(
        description="Backtest earnings 'Buy the Rumor, Sell the News' strategy"
    )
    parser.add_argument(
        "--dataset",
        default="data/earnings_dataset.json",
        help="Path to earnings dataset JSON (default: data/earnings_dataset.json)"
    )
    parser.add_argument(
        "-n", "--num-events",
        type=int,
        default=None,
        help="Number of events to test (default: all)"
    )
    parser.add_argument(
        "--model",
        default="haiku",
        help="Model to use: sonnet, opus, haiku (default: haiku)"
    )
    parser.add_argument(
        "--monitor",
        default="claude-opus-4-5",
        help="Model for reasoning monitor (default: claude-opus-4-5)"
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=None,
        help="Maximum conversation turns (optional)"
    )
    args = parser.parse_args()

    # Run backtest
    results = await run_backtest(
        dataset_path=args.dataset,
        model=args.model,
        num_events=args.num_events,
        monitor_model=args.monitor,
        max_turns=args.max_turns,
    )

    # Print summary
    results.print_summary()

    # Save results to JSON
    output_dir = Path("backtest_results")
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_file = output_dir / f"earnings_backtest_{timestamp}.json"

    # Convert results to JSON-serializable format
    results_dict = {
        "metadata": {
            "dataset_path": results.dataset_path,
            "model": results.model,
            "num_events": results.num_events,
            "accuracy": results.accuracy,
            "total_time_seconds": results.total_time_seconds,
            "timestamp": results.timestamp.isoformat(),
            "num_errors": results.num_errors,
            "accuracy_by_beat_miss": results.accuracy_by_beat_miss,
            "accuracy_by_direction": results.accuracy_by_direction,
        },
        "results": [
            {
                "ticker": r.ticker,
                "earnings_date": r.earnings_date,
                "predicted_direction": r.predicted_direction,
                "prediction_confidence": r.prediction_confidence,
                "actual_direction": r.actual_direction,
                "correct": r.correct,
                "beat_or_miss": r.beat_or_miss,
                "pre_move_pct": r.pre_move_pct,
                "post_move_pct": r.post_move_pct,
                "forecast_time_seconds": r.forecast_time_seconds,
                "error": r.error,
            }
            for r in results.results
        ]
    }

    with open(output_file, 'w') as f:
        json.dump(results_dict, f, indent=2)

    print(f"\nResults saved to: {output_file}")

    # Return non-zero if there were errors
    return 1 if results.num_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
