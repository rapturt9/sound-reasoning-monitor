"""
Kalshi-specific scoring logic.

Computes scores for Kalshi market predictions using market prices as baseline.
"""

from typing import List, Dict, Any
from .models import EvaluationResults
from . import binary_baseline_score, clamp_prediction


def compute_kalshi_scores(
    results: EvaluationResults,
    backtests: List[Dict[str, Any]],
) -> EvaluationResults:
    """
    Compute bot and market baseline scores for Kalshi questions.

    Args:
        results: EvaluationResults from evaluator
        backtests: List of backtest configs with market data

    Returns:
        Updated EvaluationResults with scores computed
    """
    # Build market lookup by ticker
    market_lookup = {bt['ticker']: bt for bt in backtests}

    for result in results.results:
        if result.error:
            continue

        # Extract ticker from question_id (e.g., "q0_end" -> first market)
        # Map question index to market
        q_idx = int(result.question_id.split('_')[0].replace('q', ''))
        if q_idx < len(backtests):
            market_data = backtests[q_idx]
            market = market_data['market']
            resolution = result.resolution

            if resolution is None:
                continue

            # Compute bot score based on question type
            if result.question_type == "binary":
                result.bot_score = binary_baseline_score(
                    clamp_prediction(result.bot_prediction),
                    bool(resolution)
                )

                # Market baseline (if available)
                market_price = market.get('last_price')
                if market_price:
                    result.market_price_at_prediction = market_price
                    result.market_score = binary_baseline_score(
                        clamp_prediction(market_price),
                        bool(resolution)
                    )

            elif result.question_type in ["numeric", "discrete"]:
                # Numeric scoring for high/low predictions
                if isinstance(result.bot_prediction, dict):
                    median = result.bot_prediction.get("50", 0.0)
                    actual = float(resolution)
                    # Simple MAE-based score
                    error = abs(median - actual)
                    result.bot_score = error

    # Recompute aggregate stats
    results.compute_stats()

    return results
