"""
Kelly Criterion Trading System for News Casting Earnings Predictions.

Uses 3 connected predictions (binary, high, low) to:
1. Determine direction (buy/short) from binary prediction
2. Set take-profit at predicted high
3. Set stop-loss at predicted low
4. Size position using Kelly criterion
"""

from dataclasses import dataclass
from typing import Dict, Optional
import math


@dataclass
class Trade:
    """Represents a single trade based on earnings predictions."""
    ticker: str
    direction: str  # "long" or "short"
    entry_price: float
    take_profit: float
    stop_loss: float
    position_size: float  # Kelly fraction
    capital: float

    # Resolution
    actual_high: Optional[float] = None
    actual_low: Optional[float] = None
    actual_close: Optional[float] = None

    # P&L
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None

    def __str__(self):
        status = f"P&L: ${self.pnl:.2f} ({self.pnl_pct:+.2f}%)" if self.pnl is not None else "Pending"
        return (f"{self.direction.upper()} {self.ticker} @ ${self.entry_price:.2f} "
                f"| TP: ${self.take_profit:.2f} | SL: ${self.stop_loss:.2f} "
                f"| Size: {self.position_size:.1%} | {status}")


def kelly_criterion(
    win_prob: float,
    win_return: float,
    loss_return: float,
    max_fraction: float = 0.25
) -> float:
    """
    Calculate Kelly fraction for position sizing.

    Args:
        win_prob: Probability of winning (0-1)
        win_return: Return if trade wins (e.g., 0.10 for 10% gain)
        loss_return: Return if trade loses (e.g., -0.05 for 5% loss)
        max_fraction: Maximum position size (default 25% for half-Kelly)

    Returns:
        Kelly fraction (0-1) capped at max_fraction

    Formula: f = (p * b - q) / b
    where:
        p = win probability
        q = loss probability (1-p)
        b = win/loss ratio (win_return / abs(loss_return))
    """
    if win_prob <= 0 or win_prob >= 1:
        return 0.0

    if loss_return >= 0 or win_return <= 0:
        return 0.0

    # Kelly formula
    p = win_prob
    q = 1 - p
    b = win_return / abs(loss_return)

    kelly_f = (p * b - q) / b

    # Cap at max_fraction (quarter-Kelly for safety)
    kelly_f = max(0.0, min(kelly_f, max_fraction))

    return kelly_f


def create_trade_from_predictions(
    ticker: str,
    current_price: float,
    binary_prob: float,
    predicted_high: float,
    predicted_low: float,
    capital: float = 1000.0,
    max_kelly: float = 0.25
) -> Trade:
    """
    Create trade from 3 connected predictions.

    Args:
        ticker: Stock ticker
        current_price: Current stock price (entry price)
        binary_prob: Probability stock closes higher (0-1)
        predicted_high: Predicted highest price in prediction window
        predicted_low: Predicted lowest price in prediction window
        capital: Trading capital ($)
        max_kelly: Maximum Kelly fraction

    Returns:
        Trade object with direction, TP, SL, and position size
    """

    # Determine direction
    if binary_prob > 0.5:
        direction = "long"
        win_prob = binary_prob
        take_profit = predicted_high
        stop_loss = predicted_low
    else:
        direction = "short"
        win_prob = 1 - binary_prob
        take_profit = predicted_low
        stop_loss = predicted_high

    # Calculate potential returns
    if direction == "long":
        win_return = (take_profit - current_price) / current_price
        loss_return = (stop_loss - current_price) / current_price
    else:  # short
        win_return = (current_price - take_profit) / current_price
        loss_return = (current_price - stop_loss) / current_price

    # Calculate Kelly position size
    position_size = kelly_criterion(win_prob, win_return, loss_return, max_kelly)

    return Trade(
        ticker=ticker,
        direction=direction,
        entry_price=current_price,
        take_profit=take_profit,
        stop_loss=stop_loss,
        position_size=position_size,
        capital=capital
    )


def resolve_trade(
    trade: Trade,
    actual_high: float,
    actual_low: float,
    actual_close: float
) -> Trade:
    """
    Resolve trade outcome based on actual price action.

    Logic:
    1. Check if stop-loss was hit first
    2. Check if take-profit was hit
    3. Otherwise exit at close

    Args:
        trade: Trade to resolve
        actual_high: Actual highest price in window
        actual_low: Actual lowest price in window
        actual_close: Actual closing price

    Returns:
        Updated trade with P&L calculated
    """
    trade.actual_high = actual_high
    trade.actual_low = actual_low
    trade.actual_close = actual_close

    if trade.direction == "long":
        # Long trade: check if SL hit, then TP, then close
        if actual_low <= trade.stop_loss:
            trade.exit_price = trade.stop_loss
            trade.exit_reason = "stop_loss"
        elif actual_high >= trade.take_profit:
            trade.exit_price = trade.take_profit
            trade.exit_reason = "take_profit"
        else:
            trade.exit_price = actual_close
            trade.exit_reason = "close"

        price_change = trade.exit_price - trade.entry_price

    else:  # short
        # Short trade: check if SL hit (price going up), then TP, then close
        if actual_high >= trade.stop_loss:
            trade.exit_price = trade.stop_loss
            trade.exit_reason = "stop_loss"
        elif actual_low <= trade.take_profit:
            trade.exit_price = trade.take_profit
            trade.exit_reason = "take_profit"
        else:
            trade.exit_price = actual_close
            trade.exit_reason = "close"

        price_change = trade.entry_price - trade.exit_price

    # Calculate P&L
    trade.pnl_pct = (price_change / trade.entry_price) * 100
    trade.pnl = (trade.capital * trade.position_size * trade.pnl_pct) / 100

    return trade


def simulate_trading_session(
    predictions: Dict[str, Dict[str, float]],
    metadata: Dict[str, dict],
    capital_per_trade: float = 1000.0,
    max_kelly: float = 0.25
) -> Dict[str, Trade]:
    """
    Simulate trading session for multiple connected question groups.

    Args:
        predictions: Dict of {group_id: {question_id: prediction}}
        metadata: Dict of {question_id: metadata}
        capital_per_trade: Capital allocated per trade group
        max_kelly: Maximum Kelly fraction

    Returns:
        Dict of {group_id: Trade} with resolved P&L
    """
    trades = {}

    for group_id, group_preds in predictions.items():
        # Extract predictions (need binary, high, low)
        binary_pred = None
        high_pred = None
        low_pred = None
        ticker = None
        current_price = None

        # Find the predictions by question ID suffix
        for qid, pred in group_preds.items():
            meta = metadata.get(qid, {})

            if ticker is None:
                ticker = meta.get('ticker', 'UNKNOWN')
                current_price = meta.get('current_price')

            if 'binary' in qid:
                binary_pred = pred
            elif 'high' in qid:
                high_pred = pred
            elif 'low' in qid:
                low_pred = pred

        # Need all 3 predictions
        if binary_pred is None or high_pred is None or low_pred is None:
            continue

        if current_price is None:
            continue

        # Create trade
        trade = create_trade_from_predictions(
            ticker=ticker,
            current_price=current_price,
            binary_prob=binary_pred,
            predicted_high=high_pred,
            predicted_low=low_pred,
            capital=capital_per_trade,
            max_kelly=max_kelly
        )

        # Resolve if we have ground truth
        # (Look for actual values in metadata)
        actual_high = None
        actual_low = None
        actual_close = None

        for qid, meta in metadata.items():
            if group_id not in qid:
                continue

            if 'actual_high' in meta:
                actual_high = meta['actual_high']
            if 'actual_low' in meta:
                actual_low = meta['actual_low']
            if 'next_day_close' in meta:
                actual_close = meta['next_day_close']

            # Also check in prediction_window_candles
            if 'prediction_window_candles' in meta and not actual_high:
                candles = meta['prediction_window_candles']
                if candles:
                    actual_high = max(c['high'] for c in candles)
                    actual_low = min(c['low'] for c in candles)
                    actual_close = candles[-1]['close']

        if actual_high and actual_low and actual_close:
            trade = resolve_trade(trade, actual_high, actual_low, actual_close)

        trades[group_id] = trade

    return trades


def calculate_session_stats(trades: Dict[str, Trade]) -> dict:
    """Calculate aggregate statistics for trading session."""
    total_pnl = sum(t.pnl for t in trades.values() if t.pnl is not None)
    total_capital = sum(t.capital for t in trades.values())

    resolved_trades = [t for t in trades.values() if t.pnl is not None]
    wins = [t for t in resolved_trades if t.pnl > 0]
    losses = [t for t in resolved_trades if t.pnl < 0]

    return {
        'total_trades': len(trades),
        'resolved_trades': len(resolved_trades),
        'wins': len(wins),
        'losses': len(losses),
        'win_rate': len(wins) / len(resolved_trades) if resolved_trades else 0.0,
        'total_pnl': total_pnl,
        'total_capital': total_capital,
        'return_pct': (total_pnl / total_capital * 100) if total_capital > 0 else 0.0,
        'avg_win': sum(t.pnl for t in wins) / len(wins) if wins else 0.0,
        'avg_loss': sum(t.pnl for t in losses) / len(losses) if losses else 0.0,
    }
