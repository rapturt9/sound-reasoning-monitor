"""
Modular betting system for forecasting evaluation.

Implements realistic limit order trading based on:
- Connected predictions (binary + high + low)
- Kelly criterion position sizing
- Candlestick data for limit activation
- Platform-agnostic design
"""

from .models import (
    Candlestick,
    BettingDecision,
    BettingResult,
    PortfolioSnapshot,
)
from .candlestick_parser import CandlestickParser
from .position_sizer import KellyPositionSizer
from .portfolio_manager import PortfolioManager
from .simulator import run_betting_simulation
from .analyzer import BettingAnalyzer

__all__ = [
    'Candlestick',
    'BettingDecision',
    'BettingResult',
    'PortfolioSnapshot',
    'CandlestickParser',
    'KellyPositionSizer',
    'PortfolioManager',
    'run_betting_simulation',
    'BettingAnalyzer',
]
