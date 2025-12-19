"""
Data models for betting system.

Provides clean interfaces for candlestick data, betting decisions,
results, and portfolio tracking.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class Candlestick:
    """OHLC candlestick data for a time period."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None

    def __repr__(self) -> str:
        return f"Candlestick({self.timestamp.strftime('%Y-%m-%d')}: O={self.open:.2f}, H={self.high:.2f}, L={self.low:.2f}, C={self.close:.2f})"


@dataclass
class BettingDecision:
    """
    A single betting decision based on forecasts.

    Uses connected predictions:
    - binary_forecast: Direction and edge for position sizing
    - high_forecast: Take-profit limit
    - low_forecast: Stop-loss limit
    """
    question_id: str
    connection_group: str

    # Entry details
    entry_price: float
    entry_time: datetime

    # Position details
    direction: str  # "LONG" or "SHORT"
    position_size: float  # Dollar amount
    shares: float  # Number of shares/contracts

    # Forecasts used
    binary_forecast: float
    high_forecast: float
    low_forecast: float

    # Limits
    take_profit_price: float
    stop_loss_price: float

    # Metadata
    kelly_edge: float
    reason: str
    risk_passed: bool = True

    def __repr__(self) -> str:
        return f"BettingDecision({self.connection_group} {self.direction} ${self.position_size:.2f} @ {self.entry_price:.2f})"


@dataclass
class BettingResult:
    """
    Result of a betting decision after resolution.

    Tracks which limit was hit first and calculates P&L.
    """
    decision: BettingDecision

    # Exit details
    exit_price: float
    exit_time: datetime
    exit_reason: str  # "TAKE_PROFIT", "STOP_LOSS", "NO_TRIGGER"

    # Outcome
    profit: float
    roi_pct: float

    # Candlestick tracking
    candlesticks_checked: int
    winning_trade: bool

    # Portfolio state
    bankroll_after: float
    stopped_out: bool = False

    def __repr__(self) -> str:
        sign = "+" if self.profit >= 0 else ""
        return f"BettingResult({self.decision.connection_group}: {sign}${self.profit:.2f} via {self.exit_reason})"


@dataclass
class PortfolioSnapshot:
    """Snapshot of portfolio state at a point in time."""
    timestamp: datetime
    bankroll: float
    total_profit: float
    num_bets: int
    num_wins: int
    current_drawdown: float
    roi_pct: float
    max_drawdown: float

    def __repr__(self) -> str:
        return f"Portfolio(${self.bankroll:.2f}, ROI={self.roi_pct:.1f}%, DD={self.current_drawdown:.1f}%)"
