"""
Core betting simulation logic.

Simulates realistic limit order trading using:
- Connected predictions (binary + high + low)
- Candlestick data for entry/exit prices
- Kelly criterion position sizing
- Portfolio stop-loss management
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import json

from .models import BettingDecision, BettingResult, Candlestick
from .candlestick_parser import CandlestickParser
from .position_sizer import KellyPositionSizer
from .portfolio_manager import PortfolioManager


def run_betting_simulation(
    evaluation_results_path: Path,
    portfolio: PortfolioManager,
    position_sizer: Optional[KellyPositionSizer] = None,
    min_edge: float = 0.05
) -> List[BettingResult]:
    """
    Run betting simulation on evaluation results.

    Args:
        evaluation_results_path: Path to evaluation results JSON
        portfolio: PortfolioManager instance
        position_sizer: KellyPositionSizer instance (default: quarter Kelly)
        min_edge: Minimum edge required to place bet

    Returns:
        List of BettingResults
    """
    if position_sizer is None:
        position_sizer = KellyPositionSizer(kelly_fraction=0.25, base_bet_size=1000.0)

    # Load evaluation results
    with open(evaluation_results_path, 'r') as f:
        eval_data = json.load(f)

    results = []

    # Group questions by connection_group
    connection_groups = _group_by_connections(eval_data)

    for group_id, group_questions in connection_groups.items():
        # Skip if stopped out
        if not portfolio.can_place_bet():
            break

        # Process this connection group
        betting_result = _process_connection_group(
            group_id,
            group_questions,
            portfolio,
            position_sizer,
            min_edge
        )

        if betting_result is not None:
            results.append(betting_result)

    return results


def _group_by_connections(eval_data: Dict[str, Any]) -> Dict[str, List[Dict]]:
    """
    Group questions by their connection_group field.

    Args:
        eval_data: Evaluation results data

    Returns:
        Dict mapping connection_group -> list of question results
    """
    groups = {}

    for question in eval_data.get('questions', []):
        connection_group = question.get('metadata', {}).get('connection_group')

        if connection_group is None:
            # Skip questions without connection groups
            continue

        if connection_group not in groups:
            groups[connection_group] = []

        groups[connection_group].append(question)

    return groups


def _process_connection_group(
    group_id: str,
    questions: List[Dict],
    portfolio: PortfolioManager,
    position_sizer: KellyPositionSizer,
    min_edge: float
) -> Optional[BettingResult]:
    """
    Process a connection group and generate betting decision.

    Args:
        group_id: Connection group identifier
        questions: List of questions in this group
        portfolio: Portfolio manager
        position_sizer: Position sizer
        min_edge: Minimum edge to bet

    Returns:
        BettingResult or None if no bet placed
    """
    # Extract predictions
    binary_q = next((q for q in questions if q.get('question_type') == 'binary'), None)
    high_q = next((q for q in questions if 'high' in q.get('question_id', '').lower()), None)
    low_q = next((q for q in questions if 'low' in q.get('question_id', '').lower()), None)

    # Need all three predictions
    if not all([binary_q, high_q, low_q]):
        return None

    # Get forecasts
    binary_forecast = binary_q.get('bot_prediction')
    high_forecast = high_q.get('bot_prediction')
    low_forecast = low_q.get('bot_prediction')

    if any(f is None for f in [binary_forecast, high_forecast, low_forecast]):
        return None

    # Get question start and close times
    # Entry happens at start_time (when forecast is made)
    # Exit can happen anytime between start_time and close_time
    start_time_str = binary_q.get('metadata', {}).get('start_time') or binary_q.get('start_time')
    close_time_str = binary_q.get('close_time')

    if start_time_str is None or close_time_str is None:
        return None

    start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
    close_time = datetime.fromisoformat(close_time_str.replace('Z', '+00:00'))

    # Parse candlestick data from question text
    question_text = binary_q.get('question', '')
    all_candlesticks = CandlestickParser.parse_from_question(question_text)

    if not all_candlesticks:
        return None

    # Get entry price (last candlestick close before start_time)
    # This is the price at which we enter the trade
    entry_price = CandlestickParser.get_entry_price(all_candlesticks, start_time)
    if entry_price is None:
        return None

    # Determine direction based on binary forecast
    if binary_forecast > 0.5:
        direction = "LONG"
        # For LONG: edge = how much better than 50/50
        # If forecast is 65%, market is 50%, edge = 0.65 - 0.50 = 0.15
        edge = binary_forecast - 0.5
    else:
        direction = "SHORT"
        # For SHORT: edge = how much below 50%
        # If forecast is 35%, market is 50%, edge = 0.50 - 0.35 = 0.15
        edge = 0.5 - binary_forecast

    # Check minimum edge
    if edge < min_edge:
        return None

    # Calculate position size
    bet_size = position_sizer.calculate_bet_size(
        binary_forecast,
        market_prob=0.5,
        max_bet_size=portfolio.current_bankroll * portfolio.max_loss_per_bet
    )

    if bet_size <= 0:
        return None

    shares = position_sizer.calculate_shares(bet_size, entry_price)

    # Set take-profit and stop-loss prices
    take_profit_price = high_forecast
    stop_loss_price = low_forecast

    # Create betting decision
    decision = BettingDecision(
        question_id=binary_q.get('question_id', ''),
        connection_group=group_id,
        entry_price=entry_price,
        entry_time=start_time,  # Enter at start_time, not close_time
        direction=direction,
        position_size=bet_size,
        shares=shares,
        binary_forecast=binary_forecast,
        high_forecast=high_forecast,
        low_forecast=low_forecast,
        take_profit_price=take_profit_price,
        stop_loss_price=stop_loss_price,
        kelly_edge=edge,
        reason=f"{direction} position with {edge:.1%} edge",
        risk_passed=True
    )

    # Get future candlesticks (between start_time and close_time)
    future_candlesticks = CandlestickParser.get_future_candlesticks(
        all_candlesticks,
        start_time  # Look for candles AFTER start_time (not close_time)
    )

    # Find which limit triggers
    limit_result = CandlestickParser.find_limit_trigger(
        entry_price=entry_price,
        take_profit=take_profit_price,
        stop_loss=stop_loss_price,
        future_candlesticks=future_candlesticks,
        direction=direction
    )

    # Calculate profit/loss
    exit_price = limit_result['exit_price']
    exit_time = limit_result['exit_time'] or close_time
    exit_reason = limit_result['exit_reason']

    if direction == "LONG":
        price_change = exit_price - entry_price
    else:  # SHORT
        price_change = entry_price - exit_price

    profit = price_change * shares
    roi_pct = (profit / bet_size * 100) if bet_size > 0 else 0.0

    winning_trade = profit > 0

    # Record result in portfolio
    result = BettingResult(
        decision=decision,
        exit_price=exit_price,
        exit_time=exit_time,
        exit_reason=exit_reason,
        profit=profit,
        roi_pct=roi_pct,
        candlesticks_checked=limit_result['candlesticks_checked'],
        winning_trade=winning_trade,
        bankroll_after=portfolio.current_bankroll + profit,
        stopped_out=False
    )

    # Update portfolio
    portfolio.record_result(result)

    # Update stopped_out flag
    result.stopped_out = portfolio.stopped_out

    return result
