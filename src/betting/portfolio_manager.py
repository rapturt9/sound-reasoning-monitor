"""
Portfolio management with stop-loss tracking.

Manages bankroll, enforces risk limits, and tracks overall performance.
"""

from typing import List
from .models import BettingResult, PortfolioSnapshot
from datetime import datetime


class PortfolioManager:
    """
    Manage portfolio with stop-loss and risk management.

    Simplified version: Each question gets $1000 bet (no compounding).
    """

    def __init__(
        self,
        initial_bankroll: float = 10000.0,
        max_drawdown: float = 0.20,
        max_loss_per_bet: float = 0.05
    ):
        """
        Initialize portfolio manager.

        Args:
            initial_bankroll: Starting capital
            max_drawdown: Maximum allowed drawdown before stopping (e.g., 0.20 = 20%)
            max_loss_per_bet: Maximum loss per single bet as fraction of bankroll
        """
        self.initial_bankroll = initial_bankroll
        self.current_bankroll = initial_bankroll
        self.max_drawdown = max_drawdown
        self.max_loss_per_bet = max_loss_per_bet

        self.positions: List[BettingResult] = []
        self.stopped_out = False

    def can_place_bet(self) -> bool:
        """
        Check if we can still place bets (haven't hit stop-loss).

        Returns:
            True if we can still bet, False if stopped out
        """
        if self.stopped_out:
            return False

        drawdown = self.calculate_current_drawdown()
        if drawdown >= self.max_drawdown:
            self.stopped_out = True
            return False

        return True

    def calculate_current_drawdown(self) -> float:
        """
        Calculate current drawdown percentage.

        Returns:
            Drawdown as a fraction (0.0 to 1.0)
        """
        if self.initial_bankroll <= 0:
            return 0.0

        loss = max(0, self.initial_bankroll - self.current_bankroll)
        drawdown = loss / self.initial_bankroll

        return drawdown

    def record_result(self, result: BettingResult):
        """
        Record a betting result and update bankroll.

        Args:
            result: The completed betting result
        """
        self.positions.append(result)
        self.current_bankroll += result.profit

        # Check if this result triggered stop-loss
        if self.calculate_current_drawdown() >= self.max_drawdown:
            self.stopped_out = True

    def get_performance_metrics(self) -> dict:
        """
        Calculate overall performance metrics.

        Returns:
            Dict with performance statistics
        """
        if not self.positions:
            return {
                'total_profit': 0.0,
                'roi_pct': 0.0,
                'win_rate': 0.0,
                'num_bets': 0,
                'num_wins': 0,
                'max_drawdown': 0.0,
                'avg_profit_per_bet': 0.0,
                'final_bankroll': self.current_bankroll,
                'stopped_out': self.stopped_out
            }

        total_profit = self.current_bankroll - self.initial_bankroll
        num_wins = sum(1 for r in self.positions if r.winning_trade)
        num_bets = len(self.positions)

        # Calculate maximum drawdown experienced
        max_dd = 0.0
        running_bankroll = self.initial_bankroll
        for result in self.positions:
            running_bankroll += result.profit
            loss = max(0, self.initial_bankroll - running_bankroll)
            dd = loss / self.initial_bankroll
            max_dd = max(max_dd, dd)

        return {
            'total_profit': total_profit,
            'roi_pct': (total_profit / self.initial_bankroll * 100) if self.initial_bankroll > 0 else 0.0,
            'win_rate': (num_wins / num_bets * 100) if num_bets > 0 else 0.0,
            'num_bets': num_bets,
            'num_wins': num_wins,
            'max_drawdown': max_dd,
            'avg_profit_per_bet': total_profit / num_bets if num_bets > 0 else 0.0,
            'final_bankroll': self.current_bankroll,
            'stopped_out': self.stopped_out
        }

    def get_snapshot(self) -> PortfolioSnapshot:
        """
        Get current portfolio snapshot.

        Returns:
            PortfolioSnapshot with current state
        """
        metrics = self.get_performance_metrics()

        return PortfolioSnapshot(
            timestamp=datetime.now(),
            bankroll=self.current_bankroll,
            total_profit=metrics['total_profit'],
            num_bets=metrics['num_bets'],
            num_wins=metrics['num_wins'],
            current_drawdown=self.calculate_current_drawdown(),
            roi_pct=metrics['roi_pct'],
            max_drawdown=metrics['max_drawdown']
        )
