"""
Base client interface for forecasting platforms.

All platform clients (Metaculus, Kalshi, etc.) should extend BaseClient
and implement the required methods.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from forecasting_tools import MetaculusQuestion


class BaseClient(ABC):
    """
    Abstract base class for forecasting platform clients.

    Implementations should handle:
    - Fetching questions from the platform
    - Submitting predictions
    - Formatting questions for the forecaster prompt (platform-specific context)
    """

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Return platform identifier (e.g., 'metaculus', 'kalshi')."""
        pass

    @abstractmethod
    def get_question(self, identifier: str) -> MetaculusQuestion:
        """
        Fetch a question by platform-specific identifier.

        Args:
            identifier: Platform-specific ID (URL, post_id, ticker, etc.)

        Returns:
            MetaculusQuestion object (or compatible type)
        """
        pass

    @abstractmethod
    def submit_prediction(
        self,
        question_id: Any,
        prediction: Dict[str, Any],
        dry_run: bool = False
    ) -> None:
        """
        Submit a prediction to the platform.

        Args:
            question_id: Platform-specific question identifier
            prediction: Dict with prediction data (probability, percentiles, etc.)
            dry_run: If True, skip actual submission
        """
        pass

    @abstractmethod
    def format_question_prompt(self, question: MetaculusQuestion) -> str:
        """
        Format question details for the forecaster prompt.

        This is platform-specific - Metaculus has resolution criteria,
        Kalshi has candlestick data, etc.

        Args:
            question: The question to format

        Returns:
            Formatted string with question details
        """
        pass
