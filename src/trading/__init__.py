"""Trading system for news_casting benchmark."""

from .kelly_system import (
    Trade,
    kelly_criterion,
    create_trade_from_predictions,
    resolve_trade,
    simulate_trading_session,
    calculate_session_stats,
)

__all__ = [
    'Trade',
    'kelly_criterion',
    'create_trade_from_predictions',
    'resolve_trade',
    'simulate_trading_session',
    'calculate_session_stats',
]
