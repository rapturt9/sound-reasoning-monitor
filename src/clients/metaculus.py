"""
Metaculus API client wrapper.

Thin wrapper around forecasting-tools MetaculusApi that provides
a clean interface for fetching questions and submitting forecasts.
"""

from typing import Any, Dict, List, Optional, Union

from forecasting_tools import (
    MetaculusApi,
    ApiFilter,
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion

from .base import BaseClient


class MetaculusClient(BaseClient):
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
    CURRENT_AI_COMPETITION = MetaculusApi.CURRENT_AI_COMPETITION_ID
    CURRENT_METACULUS_CUP = MetaculusApi.CURRENT_METACULUS_CUP_ID

    def __init__(self):
        """Initialize the Metaculus client."""
        self._client = MetaculusApi

    @property
    def platform_name(self) -> str:
        """Return platform identifier."""
        return "metaculus"

    def get_question(self, identifier: str) -> MetaculusQuestion:
        """
        Fetch a question by platform-specific identifier.

        Args:
            identifier: Metaculus URL or post ID (as string)

        Returns:
            MetaculusQuestion

        Raises:
            ValueError: If identifier format is invalid
        """
        # Try URL first, fall back to post ID
        if identifier.startswith("http"):
            return self.get_question_by_url(identifier)
        else:
            try:
                post_id = int(identifier)
                return self.get_question_by_id(post_id)
            except ValueError:
                raise ValueError(f"Invalid identifier: {identifier}. Must be URL or post ID")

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

    def submit_prediction(
        self,
        question_id: Any,
        prediction: Dict[str, Any],
        dry_run: bool = False
    ) -> None:
        """
        Submit a prediction to Metaculus.

        Args:
            question_id: The question ID (not post ID)
            prediction: Dict with prediction data:
                - For binary: {"probability": float}
                - For numeric: {"cdf_values": List[float]}
                - For multiple choice: {"options": Dict[str, float]}
            dry_run: If True, skip actual submission

        Raises:
            ValueError: If prediction format is invalid
        """
        if dry_run:
            return

        # Detect prediction type and route to appropriate method
        if "probability" in prediction:
            self.submit_binary_prediction(question_id, prediction["probability"])
        elif "cdf_values" in prediction:
            self.submit_numeric_prediction(question_id, prediction["cdf_values"])
        elif "options" in prediction:
            self.submit_multiple_choice_prediction(question_id, prediction["options"])
        else:
            raise ValueError(f"Unknown prediction format: {prediction.keys()}")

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

    def format_question_prompt(self, question: MetaculusQuestion) -> str:
        """
        Format question details for the forecaster prompt.

        Args:
            question: The Metaculus question to format

        Returns:
            Formatted string with question details, background, resolution criteria
        """
        sections = []

        # Basic info
        sections.append(f"**Question**: {question.question_text}")
        sections.append(f"**URL**: {question.page_url}")
        sections.append(f"**Question ID**: {question.id_of_question}")

        # Question type
        if isinstance(question, BinaryQuestion):
            sections.append("**Type**: Binary (Yes/No)")
            if question.community_prediction_at_access_time:
                sections.append(f"**Community Prediction**: {question.community_prediction_at_access_time:.1%}")
        elif isinstance(question, DiscreteQuestion):
            sections.append("**Type**: Discrete (integer values)")
            lower = question.lower_bound
            upper = question.upper_bound
            range_size = upper - lower
            sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
            sections.append(f"**Lower Bound**: {lower} ({'open - can go below' if getattr(question, 'open_lower_bound', False) else 'closed'})")
            sections.append(f"**Upper Bound**: {upper} ({'open - can exceed' if getattr(question, 'open_upper_bound', False) else 'closed'})")
            if hasattr(question, 'unit_of_measure') and question.unit_of_measure:
                sections.append(f"**Units**: {question.unit_of_measure}")
            sections.append(f"\n**Distribution Guidance**: Create a smooth distribution. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")
        elif isinstance(question, NumericQuestion):
            sections.append("**Type**: Numeric")
            lower = question.lower_bound
            upper = question.upper_bound
            range_size = upper - lower
            sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
            sections.append(f"**Lower Bound**: {lower} ({'OPEN - values can go below' if question.open_lower_bound else 'CLOSED - values must be ≥ this'})")
            sections.append(f"**Upper Bound**: {upper} ({'OPEN - values can exceed' if question.open_upper_bound else 'CLOSED - values must be ≤ this'})")
            if question.unit_of_measure:
                sections.append(f"**Units**: {question.unit_of_measure}")
            sections.append(f"\n**Distribution Guidance**: Create a smooth distribution across this range. Don't cluster all probability in a narrow band. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")
        elif isinstance(question, MultipleChoiceQuestion):
            sections.append("**Type**: Multiple Choice")
            sections.append("**Options**:")
            for opt in question.options:
                sections.append(f"  - {opt}")
        else:
            sections.append(f"**Type**: {type(question).__name__}")

        # Background
        if question.background_info:
            sections.append(f"\n**Background**:\n{question.background_info}")

        # Resolution criteria
        if question.resolution_criteria:
            sections.append(f"\n**Resolution Criteria**:\n{question.resolution_criteria}")

        # Fine print
        if question.fine_print:
            sections.append(f"\n**Fine Print**:\n{question.fine_print}")

        return "\n".join(sections)


# Re-export question types for convenience
__all__ = [
    "MetaculusClient",
    "MetaculusQuestion",
    "BinaryQuestion",
    "NumericQuestion",
    "MultipleChoiceQuestion",
]
