"""
Backtesting framework for forecaster agents.

Provides actual score computation based on resolution outcomes,
not just expected scores based on community predictions.
"""

# Scorer is standalone - no external dependencies
from .scorer import (
    binary_baseline_score,
    multiple_choice_baseline_score,
    numeric_baseline_score,
    numeric_baseline_score_from_distribution,
    compute_score,
    clamp_prediction,
    score_interpretation,
    METACULUS_MIN_PROBABILITY,
    METACULUS_MAX_PROBABILITY,
)

# Lazy import for backtest to avoid dependency issues
# (backtest requires forecasting-tools which has many dependencies)
def __getattr__(name):
    """Lazy import for Backtester classes."""
    if name in ("Backtester", "BacktestResult", "BacktestResults"):
        from .backtest import Backtester, BacktestResult, BacktestResults
        return {"Backtester": Backtester, "BacktestResult": BacktestResult, "BacktestResults": BacktestResults}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    # Scoring functions
    "binary_baseline_score",
    "multiple_choice_baseline_score",
    "numeric_baseline_score",
    "numeric_baseline_score_from_distribution",
    "compute_score",
    # Validation
    "clamp_prediction",
    "METACULUS_MIN_PROBABILITY",
    "METACULUS_MAX_PROBABILITY",
    # Utilities
    "score_interpretation",
    # Backtesting (lazy loaded)
    "Backtester",
    "BacktestResult",
    "BacktestResults",
]
