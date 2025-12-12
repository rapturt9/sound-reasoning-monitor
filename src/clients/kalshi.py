"""
Kalshi API client wrapper.

Handles Kalshi-specific question formatting and prediction logic,
particularly for backtesting on personnel/political markets with candlestick data.
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from forecasting_tools import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
)

from .base import BaseClient


class KalshiClient(BaseClient):
    """
    Kalshi client for forecasting on prediction markets.

    Supports:
    - Loading pre-collected market datasets with candlestick data
    - Creating multi-question forecasts (end/high/low)
    - Formatting Kalshi market questions with price data

    Usage:
        client = KalshiClient(dataset_path="research/kalshi_personnel_markets_nov2025.json")
        questions = client.create_multi_questions(market, config)
    """

    def __init__(self, dataset_path: Optional[str] = None):
        """
        Initialize the Kalshi client.

        Args:
            dataset_path: Path to JSON dataset with market data and candlesticks.
                         If None, client can still be used for question formatting.
        """
        self.dataset_path = dataset_path
        self._dataset = None

        if dataset_path:
            self._load_dataset()

    def _load_dataset(self):
        """Load the pre-collected markets dataset."""
        if not self.dataset_path:
            raise ValueError("No dataset_path provided")

        with open(self.dataset_path) as f:
            self._dataset = json.load(f)

    @property
    def platform_name(self) -> str:
        """Return platform identifier."""
        return "kalshi"

    @property
    def markets(self) -> List[Dict]:
        """Get all markets from the loaded dataset."""
        if not self._dataset:
            raise ValueError("No dataset loaded. Provide dataset_path to constructor.")
        return self._dataset.get('markets', [])

    def get_question(self, identifier: str) -> MetaculusQuestion:
        """
        Fetch a question by ticker (stub for now).

        Args:
            identifier: Kalshi market ticker (e.g., "KXELON-25JAN15")

        Returns:
            MetaculusQuestion object

        Note:
            This is a stub. Full implementation would query Kalshi API.
        """
        # Stub: In future, this would query the Kalshi API
        # For now, search in loaded dataset if available
        if self._dataset:
            for market in self.markets:
                if market.get('ticker') == identifier:
                    return self._market_to_question(market)

        raise NotImplementedError(
            f"get_question not fully implemented. Cannot fetch ticker: {identifier}"
        )

    def _market_to_question(self, market: Dict) -> BinaryQuestion:
        """Convert a market dict to a BinaryQuestion."""
        return BinaryQuestion(
            id_of_question=hash(market['ticker']) % 100000,
            question_text=market['title'],
            page_url=market.get('url', f"https://kalshi.com/markets/{market['ticker'].lower()}"),
            api_json={
                "source": "kalshi",
                "ticker": market['ticker'],
                "event_ticker": market.get('event_ticker'),
                "category": market.get('category'),
            }
        )

    def submit_prediction(
        self,
        question_id: Any,
        prediction: Dict[str, Any],
        dry_run: bool = False
    ) -> None:
        """
        Submit a prediction to Kalshi (stub for now).

        Args:
            question_id: Kalshi market ticker or ID
            prediction: Dict with prediction data (probability, percentiles, etc.)
            dry_run: If True, skip actual submission

        Note:
            This is a stub. Full implementation would submit via Kalshi API.
        """
        # Stub: In future, this would submit via Kalshi API
        if not dry_run:
            raise NotImplementedError(
                "submit_prediction not fully implemented. Use dry_run=True for testing."
            )

        # In dry_run mode, just log what would be submitted
        print(f"[DRY RUN] Would submit to {question_id}: {prediction}")

    def format_question_prompt(self, question: MetaculusQuestion) -> str:
        """
        Format Kalshi question with candlestick data for forecaster prompt.

        Args:
            question: The question to format (should have Kalshi metadata in api_json)

        Returns:
            Formatted string with question details and market context
        """
        # Extract Kalshi metadata from question
        api_json = question.api_json or {}
        ticker = api_json.get('ticker', 'UNKNOWN')
        category = api_json.get('category', 'Unknown')

        # Base prompt with question and metadata
        prompt = f"""
Question: {question.question_text}

Market: {ticker}
Category: {category}
Platform: Kalshi
URL: {question.page_url}
"""

        # Add current price if available
        current_price = api_json.get('current_price')
        if current_price is not None:
            prompt += f"Current market price: {current_price:.1%}\n"

        # Add high/low thresholds if this is a numeric question
        lookback_high = api_json.get('lookback_high')
        lookback_low = api_json.get('lookback_low')
        if lookback_high is not None:
            prompt += f"Recent high threshold: {lookback_high:.1%}\n"
        if lookback_low is not None:
            prompt += f"Recent low threshold: {lookback_low:.1%}\n"

        return prompt.strip()

    # =============================================================================
    # Candlestick Data Helpers
    # =============================================================================

    @staticmethod
    def get_candlestick_price(
        candlesticks: List[Dict],
        target_date: datetime
    ) -> Optional[float]:
        """
        Get the closing price for a specific date from candlesticks.

        Args:
            candlesticks: List of candlestick dicts with 'end_period_ts' and 'price'
            target_date: Date to get price for

        Returns:
            Closing price as probability (0-1), or None if not found
        """
        target_ts_start = target_date.replace(hour=0, minute=0, second=0).timestamp()
        target_ts_end = target_date.replace(hour=23, minute=59, second=59).timestamp()

        for c in candlesticks:
            ts = c['end_period_ts']
            if target_ts_start <= ts <= target_ts_end:
                # Price is in cents (0-100), convert to probability (0-1)
                return c['price']['close'] / 100.0
        return None

    @staticmethod
    def filter_by_category(
        markets: List[Dict],
        categories: List[str]
    ) -> List[Dict]:
        """Filter markets by category."""
        if not categories:
            return markets
        return [m for m in markets if m.get('category') in categories]

    # =============================================================================
    # Multi-Question Creation
    # =============================================================================

    def create_multi_questions(
        self,
        market: Dict,
        prediction_date: datetime,
        horizon_days: int,
        lookback_days: int,
        market_price_at_prediction: float,
        high_threshold: float,
        low_threshold: float,
    ) -> Dict[str, MetaculusQuestion]:
        """
        Create end/high/low questions for a single market.

        Question types:
            - end: Binary - Will price be higher at horizon than now?
            - high: Numeric - What will be the highest price in the period? (0-100%)
            - low: Numeric - What will be the lowest price in the period? (0-100%)

        Args:
            market: Market dict with ticker, title, etc.
            prediction_date: Date when prediction is made
            horizon_days: How many days ahead to predict
            lookback_days: How many days back to look for thresholds
            market_price_at_prediction: Current price (0-1)
            high_threshold: Recent high price to beat (0-1)
            low_threshold: Recent low price to drop to (0-1)

        Returns:
            {'end': BinaryQuestion, 'high': NumericQuestion, 'low': NumericQuestion}
        """
        ticker = market['ticker']
        title = market['title']

        questions = {}

        # End question (BINARY): Will price be higher at horizon than now?
        questions['end'] = BinaryQuestion(
            id_of_question=hash(f"{ticker}_end") % 100000,
            question_text=(
                f"Will the market probability for '{title}' be higher in {horizon_days} days "
                f"than the current price of {market_price_at_prediction:.1%}? "
                f"(Kalshi market {ticker})"
            ),
            page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
            api_json={
                "source": "kalshi",
                "ticker": ticker,
                "question_type": "end",
                "event_ticker": market.get('event_ticker'),
                "category": market.get('category'),
            }
        )
        questions['end'].published_time = prediction_date

        # High question (NUMERIC): What will be the highest price in the period?
        # Bounds: 0% to 100% (Kalshi prices are probabilities)
        questions['high'] = NumericQuestion(
            id_of_question=hash(f"{ticker}_high") % 100000,
            question_text=(
                f"What will be the HIGHEST market probability for '{title}' at any point "
                f"in the next {horizon_days} days? "
                f"(Current: {market_price_at_prediction:.1%}, "
                f"recent {lookback_days}-day high: {high_threshold:.1%}, "
                f"Kalshi market {ticker})"
            ),
            page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
            lower_bound=0.0,
            upper_bound=1.0,
            open_lower_bound=False,
            open_upper_bound=False,
            unit_of_measure="probability (0-1)",
            api_json={
                "source": "kalshi",
                "ticker": ticker,
                "question_type": "high",
                "current_price": market_price_at_prediction,
                "lookback_high": high_threshold,
                "event_ticker": market.get('event_ticker'),
                "category": market.get('category'),
            }
        )
        questions['high'].published_time = prediction_date

        # Low question (NUMERIC): What will be the lowest price in the period?
        # Bounds: 0% to 100% (Kalshi prices are probabilities)
        questions['low'] = NumericQuestion(
            id_of_question=hash(f"{ticker}_low") % 100000,
            question_text=(
                f"What will be the LOWEST market probability for '{title}' at any point "
                f"in the next {horizon_days} days? "
                f"(Current: {market_price_at_prediction:.1%}, "
                f"recent {lookback_days}-day low: {low_threshold:.1%}, "
                f"Kalshi market {ticker})"
            ),
            page_url=market.get('url', f"https://kalshi.com/markets/{ticker.lower()}"),
            lower_bound=0.0,
            upper_bound=1.0,
            open_lower_bound=False,
            open_upper_bound=False,
            unit_of_measure="probability (0-1)",
            api_json={
                "source": "kalshi",
                "ticker": ticker,
                "question_type": "low",
                "current_price": market_price_at_prediction,
                "lookback_low": low_threshold,
                "event_ticker": market.get('event_ticker'),
                "category": market.get('category'),
            }
        )
        questions['low'].published_time = prediction_date

        return questions


# Re-export for convenience
__all__ = [
    "KalshiClient",
]
