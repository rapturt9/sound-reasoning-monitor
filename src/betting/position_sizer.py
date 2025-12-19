"""
Position sizing using Kelly Criterion.

Calculates optimal bet size based on forecast edge and risk parameters.
"""

from typing import Optional


class KellyPositionSizer:
    """
    Calculate position sizes using Kelly Criterion.

    The Kelly formula determines optimal bet size to maximize long-term growth
    while avoiding ruin. We use fractional Kelly for safety.
    """

    def __init__(self, kelly_fraction: float = 0.25, base_bet_size: float = 1000.0):
        """
        Initialize position sizer.

        Args:
            kelly_fraction: Fraction of full Kelly to use (0.25 = quarter Kelly)
                           Lower values are more conservative
            base_bet_size: Base dollar amount per bet (simplified, no compounding)
        """
        self.kelly_fraction = kelly_fraction
        self.base_bet_size = base_bet_size

    def calculate_bet_size(
        self,
        forecast_prob: float,
        market_prob: float = 0.5,
        max_bet_size: Optional[float] = None
    ) -> float:
        """
        Calculate bet size using Kelly Criterion.

        For binary markets with even odds (2.0 decimal odds):
        Kelly = edge = |forecast_prob - market_prob|

        We then apply fractional Kelly and base bet size.

        Args:
            forecast_prob: Forecasted probability (0-1)
            market_prob: Market probability (default 0.5 for fair market)
            max_bet_size: Optional maximum bet size cap

        Returns:
            Bet size in dollars
        """
        # Calculate edge
        edge = abs(forecast_prob - market_prob)

        # Apply fractional Kelly
        kelly_bet_fraction = edge * self.kelly_fraction

        # Calculate dollar bet size
        bet_size = self.base_bet_size * kelly_bet_fraction

        # Apply max bet cap if specified
        if max_bet_size is not None:
            bet_size = min(bet_size, max_bet_size)

        # Never bet negative
        bet_size = max(0, bet_size)

        return bet_size

    def calculate_shares(
        self,
        bet_size: float,
        entry_price: float
    ) -> float:
        """
        Calculate number of shares for a given bet size.

        Args:
            bet_size: Dollar amount to invest
            entry_price: Price per share

        Returns:
            Number of shares (can be fractional)
        """
        if entry_price <= 0:
            return 0.0

        return bet_size / entry_price
