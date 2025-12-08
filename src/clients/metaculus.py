"""
Metaculus API client wrapper.

Thin wrapper around forecasting-tools MetaculusClient that provides
a clean interface for fetching questions and submitting forecasts.
"""

import sys
from pathlib import Path
from typing import List, Optional, Union

# Add forecasting-tools to path
_forecasting_tools_path = Path(__file__).parent.parent.parent / "forecasting-tools"
if str(_forecasting_tools_path) not in sys.path:
    sys.path.insert(0, str(_forecasting_tools_path))

from forecasting_tools.helpers.metaculus_client import (
    MetaculusClient as _MetaculusClient,
    ApiFilter,
)
from forecasting_tools.data_models.questions import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)


class MetaculusClient:
    """
    Wrapper around forecasting-tools MetaculusClient.

    Separates Metaculus API concerns from forecasting logic.

    Usage:
        client = MetaculusClient()
        question = client.get_question_by_url("https://www.metaculus.com/questions/...")
        questions = client.get_tournament_questions("minibench")
    """

    # Tournament IDs for convenience
    MINIBENCH = "minibench"
    CURRENT_AI_COMPETITION = _MetaculusClient.CURRENT_AI_COMPETITION_ID
    CURRENT_METACULUS_CUP = _MetaculusClient.CURRENT_METACULUS_CUP_ID

    def __init__(self):
        """Initialize the Metaculus client."""
        self._client = _MetaculusClient()

    def get_question_by_url(self, url: str) -> MetaculusQuestion:
        """
        Fetch a question by its Metaculus URL.

        Args:
            url: Full Metaculus question URL

        Returns:
            MetaculusQuestion (BinaryQuestion, NumericQuestion, etc.)

        Raises:
            ValueError: If URL format is invalid
            requests.HTTPError: If API request fails
        """
        return self._client.get_question_by_url(url)

    def get_question_by_id(self, post_id: int) -> MetaculusQuestion:
        """
        Fetch a question by its post ID.

        Args:
            post_id: Metaculus post ID (from URL)

        Returns:
            MetaculusQuestion
        """
        return self._client.get_question_by_post_id(post_id)

    def get_tournament_questions(
        self,
        tournament_id: Union[int, str],
        open_only: bool = True
    ) -> List[MetaculusQuestion]:
        """
        Fetch all questions from a tournament.

        Args:
            tournament_id: Tournament ID or slug (e.g., "minibench", 32813)
            open_only: If True, only return open questions

        Returns:
            List of MetaculusQuestion objects
        """
        if open_only:
            return self._client.get_all_open_questions_from_tournament(tournament_id)
        else:
            # For closed questions, we'd need to use the filter API
            api_filter = ApiFilter(allowed_tournaments=[tournament_id])
            import asyncio
            return asyncio.run(
                self._client.get_questions_matching_filter(api_filter)
            )

    def get_benchmark_questions(
        self,
        num_questions: int = 10,
        num_forecasters_gte: int = 30,
    ) -> List[BinaryQuestion]:
        """
        Get random benchmark questions for testing.

        Args:
            num_questions: Number of questions to sample
            num_forecasters_gte: Minimum number of forecasters (quality filter)

        Returns:
            List of BinaryQuestion objects
        """
        return self._client.get_benchmark_questions(
            num_of_questions_to_return=num_questions,
            num_forecasters_gte=num_forecasters_gte,
            error_if_question_target_missed=False,
        )

    def submit_binary_prediction(
        self,
        question_id: int,
        probability: float
    ) -> None:
        """
        Submit a prediction for a binary question.

        Args:
            question_id: The question ID (not post ID)
            probability: Probability between 0.001 and 0.999
        """
        self._client.post_binary_question_prediction(question_id, probability)

    def submit_numeric_prediction(
        self,
        question_id: int,
        cdf_values: List[float]
    ) -> None:
        """
        Submit a prediction for a numeric question.

        Args:
            question_id: The question ID
            cdf_values: CDF values (typically 201 points)
        """
        self._client.post_numeric_question_prediction(question_id, cdf_values)

    def submit_multiple_choice_prediction(
        self,
        question_id: int,
        options_with_probabilities: dict[str, float]
    ) -> None:
        """
        Submit a prediction for a multiple choice question.

        Args:
            question_id: The question ID
            options_with_probabilities: Dict mapping option names to probabilities
        """
        self._client.post_multiple_choice_question_prediction(
            question_id, options_with_probabilities
        )

    def post_comment(
        self,
        post_id: int,
        comment_text: str,
        is_private: bool = True,
        included_forecast: bool = True
    ) -> None:
        """
        Post a comment/private note on a question.

        For MiniBench tournament, private notes are required with reasoning.
        They are made public after the question closes.

        Args:
            post_id: The post ID (not question ID)
            comment_text: The reasoning/comment text (markdown supported)
            is_private: True for private notes (default), False for public
            included_forecast: True to link comment to your forecast
        """
        self._client.post_question_comment(
            post_id, comment_text, is_private, included_forecast
        )


# Re-export question types for convenience
__all__ = [
    "MetaculusClient",
    "MetaculusQuestion",
    "BinaryQuestion",
    "NumericQuestion",
    "MultipleChoiceQuestion",
]
