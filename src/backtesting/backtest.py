"""
Backtesting orchestrator for forecaster agents.

Fetches resolved questions from Metaculus tournaments, runs the forecaster
agent on each, and computes actual scores using real resolution outcomes.
"""

import sys
import random
import logging
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any, Dict, List, Callable, Union

import numpy as np

# Add forecasting-tools to path
_forecasting_tools_path = Path(__file__).parent.parent.parent / "forecasting-tools"
if str(_forecasting_tools_path) not in sys.path:
    sys.path.insert(0, str(_forecasting_tools_path))

from forecasting_tools.helpers.metaculus_client import MetaculusClient, ApiFilter
from forecasting_tools.data_models.questions import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
    QuestionState,
)

from .scorer import (
    binary_baseline_score,
    multiple_choice_baseline_score,
    compute_score,
    score_interpretation,
)

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """Result of backtesting on a single question."""

    question_id: int
    question_text: str
    question_url: str
    question_type: str

    # Prediction
    prediction: Union[float, Dict[str, float], None]
    reasoning: str

    # Resolution
    resolution: Any
    resolution_string: str

    # Score
    score: Optional[float]
    score_interpretation: str

    # Metadata
    forecast_time_seconds: float
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_id": self.question_id,
            "question_text": self.question_text,
            "question_url": self.question_url,
            "question_type": self.question_type,
            "prediction": self.prediction,
            "reasoning": self.reasoning,
            "resolution": str(self.resolution),
            "resolution_string": self.resolution_string,
            "score": self.score,
            "score_interpretation": self.score_interpretation,
            "forecast_time_seconds": self.forecast_time_seconds,
            "error": self.error,
        }


@dataclass
class BacktestResults:
    """Aggregated results from backtesting."""

    tournament_id: str
    num_questions: int
    question_results: List[BacktestResult]

    # Aggregate scores
    average_score: Optional[float] = None
    median_score: Optional[float] = None
    std_score: Optional[float] = None

    # By question type
    scores_by_type: Dict[str, List[float]] = field(default_factory=dict)

    # Timing
    total_time_seconds: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    # Errors
    num_errors: int = 0

    def __post_init__(self):
        """Compute aggregate statistics."""
        valid_scores = [r.score for r in self.question_results if r.score is not None]

        if valid_scores:
            self.average_score = float(np.mean(valid_scores))
            self.median_score = float(np.median(valid_scores))
            self.std_score = float(np.std(valid_scores))

        # Group by question type
        for r in self.question_results:
            if r.score is not None:
                if r.question_type not in self.scores_by_type:
                    self.scores_by_type[r.question_type] = []
                self.scores_by_type[r.question_type].append(r.score)

        self.num_errors = sum(1 for r in self.question_results if r.error is not None)

    def summary(self) -> str:
        """Return a summary string."""
        lines = [
            f"Backtest Results: {self.tournament_id}",
            f"=" * 50,
            f"Questions: {self.num_questions}",
            f"Errors: {self.num_errors}",
            f"",
            f"Scores:",
            f"  Average: {self.average_score:.2f}" if self.average_score else "  Average: N/A",
            f"  Median:  {self.median_score:.2f}" if self.median_score else "  Median: N/A",
            f"  Std Dev: {self.std_score:.2f}" if self.std_score else "  Std Dev: N/A",
            f"",
        ]

        if self.scores_by_type:
            lines.append("By Question Type:")
            for qtype, scores in self.scores_by_type.items():
                avg = np.mean(scores)
                lines.append(f"  {qtype}: {avg:.2f} (n={len(scores)})")

        lines.extend([
            f"",
            f"Total Time: {self.total_time_seconds:.1f}s",
            f"Timestamp: {self.timestamp.isoformat()}",
        ])

        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tournament_id": self.tournament_id,
            "num_questions": self.num_questions,
            "average_score": self.average_score,
            "median_score": self.median_score,
            "std_score": self.std_score,
            "scores_by_type": self.scores_by_type,
            "total_time_seconds": self.total_time_seconds,
            "num_errors": self.num_errors,
            "timestamp": self.timestamp.isoformat(),
            "question_results": [r.to_dict() for r in self.question_results],
        }


class Backtester:
    """
    Backtester for forecaster agents.

    Fetches resolved questions from a Metaculus tournament, runs the forecaster
    on each question, and computes actual scores using real resolution outcomes.

    Usage:
        from src.agents.orchestrator import ForecasterAgent
        from src.backtesting import Backtester

        agent = ForecasterAgent(model="sonnet")
        backtester = Backtester(forecaster=agent.forecast)

        results = await backtester.run(
            tournament_id="minibench-2025-10-27",
            num_questions=10,
        )
        print(results.summary())
    """

    def __init__(
        self,
        forecaster: Callable,
        metaculus_client: Optional[MetaculusClient] = None,
    ):
        """
        Initialize backtester.

        Args:
            forecaster: Async callable that takes a MetaculusQuestion and returns
                        a ForecastResult (or similar with .probability attribute)
            metaculus_client: Optional MetaculusClient instance
        """
        self.forecaster = forecaster
        self.client = metaculus_client or MetaculusClient()

    async def run(
        self,
        tournament_id: str,
        num_questions: Optional[int] = None,
        question_types: List[str] = ["binary"],
        random_sample: bool = True,
    ) -> BacktestResults:
        """
        Run backtest on resolved questions from a tournament.

        Args:
            tournament_id: Metaculus tournament ID or slug
            num_questions: Number of questions to backtest (None = all)
            question_types: List of question types to include
            random_sample: If True and num_questions set, randomly sample

        Returns:
            BacktestResults with scores and statistics
        """
        import time
        start_time = time.time()

        # Fetch resolved questions
        logger.info(f"Fetching resolved questions from tournament: {tournament_id}")
        questions = await self._fetch_resolved_questions(
            tournament_id, question_types
        )

        logger.info(f"Found {len(questions)} resolved questions")

        # Sample if requested
        if num_questions and len(questions) > num_questions:
            if random_sample:
                questions = random.sample(questions, num_questions)
            else:
                questions = questions[:num_questions]

        logger.info(f"Backtesting on {len(questions)} questions")

        # Run forecaster on each question
        results: List[BacktestResult] = []
        for i, question in enumerate(questions):
            logger.info(f"[{i+1}/{len(questions)}] {question.question_text[:50]}...")

            result = await self._backtest_single_question(question)
            results.append(result)

            if result.score is not None:
                logger.info(f"  Score: {result.score:.2f} ({result.score_interpretation})")
            else:
                logger.warning(f"  Error: {result.error}")

        total_time = time.time() - start_time

        return BacktestResults(
            tournament_id=tournament_id,
            num_questions=len(questions),
            question_results=results,
            total_time_seconds=total_time,
        )

    async def _fetch_resolved_questions(
        self,
        tournament_id: str,
        question_types: List[str],
    ) -> List[MetaculusQuestion]:
        """Fetch resolved questions from tournament."""

        # Map string types to forecasting-tools types
        type_map = {
            "binary": "binary",
            "numeric": "numeric",
            "multiple_choice": "multiple_choice",
        }
        allowed_types = [type_map[t] for t in question_types if t in type_map]

        api_filter = ApiFilter(
            allowed_statuses=["resolved"],
            allowed_types=allowed_types,
            allowed_tournaments=[tournament_id],
        )

        questions = await self.client.get_questions_matching_filter(
            api_filter,
            error_if_question_target_missed=False,
        )

        # Filter out cancelled/ambiguous resolutions
        valid_questions = []
        for q in questions:
            if q.resolution_string in ["annulled", "ambiguous"]:
                logger.debug(f"Skipping {q.id_of_question}: {q.resolution_string}")
                continue
            valid_questions.append(q)

        return valid_questions

    async def _backtest_single_question(
        self, question: MetaculusQuestion
    ) -> BacktestResult:
        """Run forecaster on a single question and compute score."""
        import time
        start_time = time.time()

        question_type = self._get_question_type(question)

        try:
            # Run forecaster
            forecast_result = await self.forecaster(question)

            # Extract prediction
            prediction = self._extract_prediction(forecast_result, question_type)
            reasoning = getattr(forecast_result, "reasoning", "")

            # Get resolution
            resolution = question.typed_resolution
            resolution_string = question.resolution_string or str(resolution)

            # Compute score
            score = self._compute_score(question_type, prediction, resolution)
            interp = score_interpretation(score) if score is not None else "N/A"

            return BacktestResult(
                question_id=question.id_of_question,
                question_text=question.question_text,
                question_url=question.page_url or "",
                question_type=question_type,
                prediction=prediction,
                reasoning=reasoning,
                resolution=resolution,
                resolution_string=resolution_string,
                score=score,
                score_interpretation=interp,
                forecast_time_seconds=time.time() - start_time,
            )

        except Exception as e:
            logger.error(f"Error forecasting {question.id_of_question}: {e}")
            return BacktestResult(
                question_id=question.id_of_question,
                question_text=question.question_text,
                question_url=question.page_url or "",
                question_type=question_type,
                prediction=None,
                reasoning="",
                resolution=question.typed_resolution,
                resolution_string=question.resolution_string or "",
                score=None,
                score_interpretation="Error",
                forecast_time_seconds=time.time() - start_time,
                error=str(e),
            )

    def _get_question_type(self, question: MetaculusQuestion) -> str:
        """Get question type string."""
        if isinstance(question, BinaryQuestion):
            return "binary"
        elif isinstance(question, NumericQuestion):
            return "numeric"
        elif isinstance(question, MultipleChoiceQuestion):
            return "multiple_choice"
        else:
            return "unknown"

    def _extract_prediction(
        self, forecast_result: Any, question_type: str
    ) -> Union[float, Dict[str, float], None]:
        """Extract prediction from forecast result."""
        if hasattr(forecast_result, "probability"):
            return forecast_result.probability
        elif hasattr(forecast_result, "prediction"):
            return forecast_result.prediction
        elif isinstance(forecast_result, (int, float)):
            return float(forecast_result)
        elif isinstance(forecast_result, dict):
            return forecast_result
        else:
            raise ValueError(f"Cannot extract prediction from {type(forecast_result)}")

    def _compute_score(
        self,
        question_type: str,
        prediction: Union[float, Dict[str, float], None],
        resolution: Any,
    ) -> Optional[float]:
        """Compute score based on question type."""
        if prediction is None:
            return None

        try:
            if question_type == "binary":
                # Resolution is True/False for binary
                resolved_yes = bool(resolution)
                return binary_baseline_score(float(prediction), resolved_yes)

            elif question_type == "multiple_choice":
                # Resolution is the correct option string
                if isinstance(prediction, dict):
                    return multiple_choice_baseline_score(prediction, str(resolution))
                else:
                    logger.warning("MC prediction not a dict, cannot score")
                    return None

            elif question_type == "numeric":
                # Numeric scoring is more complex
                logger.warning("Numeric scoring not fully implemented")
                return None

            else:
                logger.warning(f"Unknown question type: {question_type}")
                return None

        except Exception as e:
            logger.error(f"Error computing score: {e}")
            return None
