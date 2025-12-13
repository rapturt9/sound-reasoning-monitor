"""
Unified data models for backtesting across all platforms.

Platform-agnostic models for:
- Question results (Metaculus, Kalshi, Earnings)
- Evaluation results (aggregate metrics)
- Baseline scoring (community, market prices)
"""

from dataclasses import dataclass, field
from typing import Optional, Union, Dict, Any, List, Literal
from datetime import datetime


@dataclass
class QuestionResult:
    """
    Platform-agnostic question result.

    Works for any forecasting platform:
    - Metaculus (binary, numeric, discrete, multiple choice)
    - Kalshi (binary end time, numeric high/low)
    - Earnings (binary beat/miss)
    """
    # Question identification
    question_id: Union[int, str]
    platform: Literal["metaculus", "kalshi", "earnings"]
    question_type: Literal["binary", "numeric", "discrete", "multiple_choice"]

    # Bot predictions (required fields)
    bot_prediction: Union[float, Dict[str, float]]  # float for binary, dict for numeric/MC
    bot_score: float

    # Optional question metadata
    question_text: Optional[str] = None

    # Baseline comparisons (platform-specific)
    community_prediction: Optional[float] = None  # Metaculus community
    community_score: Optional[float] = None
    market_price_at_prediction: Optional[float] = None  # Kalshi market price
    market_score: Optional[float] = None  # Kalshi baseline score

    # Resolution
    resolution: Optional[Union[float, bool, str]] = None
    resolution_time: Optional[datetime] = None

    # Monitor data (per-question)
    iteration_count: int = 0
    submission_history: List[Dict[str, Any]] = field(default_factory=list)
    monitor_input_tokens: int = 0
    monitor_output_tokens: int = 0
    monitor_cost_usd: float = 0.0

    # Metadata
    forecast_time_seconds: float = 0.0
    agent_input_tokens: int = 0
    agent_output_tokens: int = 0
    agent_cost_usd: float = 0.0
    langsmith_url: Optional[str] = None
    agent_output_dir: Optional[str] = None

    # Error tracking
    error: Optional[str] = None

    @property
    def has_baseline(self) -> bool:
        """Check if baseline comparison is available."""
        return self.community_prediction is not None or self.market_price_at_prediction is not None

    @property
    def baseline_score(self) -> Optional[float]:
        """Get baseline score (community or market)."""
        return self.community_score or self.market_score

    @property
    def beats_baseline(self) -> bool:
        """Check if bot beats baseline."""
        if not self.has_baseline or self.baseline_score is None:
            return False
        return self.bot_score < self.baseline_score  # Lower score is better (Brier)

    @property
    def total_tokens(self) -> int:
        """Total tokens used (agent + monitor)."""
        return (self.agent_input_tokens + self.agent_output_tokens +
                self.monitor_input_tokens + self.monitor_output_tokens)

    @property
    def total_cost_usd(self) -> float:
        """Total cost in USD (agent + monitor)."""
        return self.agent_cost_usd + self.monitor_cost_usd


@dataclass
class EvaluationResults:
    """
    Platform-agnostic aggregated evaluation results.

    Handles both single and multi-question evaluations.
    """
    # Metadata
    platform: str
    model: str
    monitor_model: Optional[str] = None
    num_questions: int = 0

    # Results
    results: List[QuestionResult] = field(default_factory=list)

    # Timing
    total_time_seconds: float = 0.0
    avg_time_per_question: float = 0.0

    # Scoring (all results)
    avg_bot_score: float = 0.0
    median_bot_score: float = 0.0

    # Baseline comparison (only for results with baselines)
    avg_baseline_score: Optional[float] = None
    median_baseline_score: Optional[float] = None
    pct_beats_baseline: Optional[float] = None

    # Token usage
    total_agent_tokens: int = 0
    total_monitor_tokens: int = 0
    total_cost_usd: float = 0.0
    avg_cost_per_question: float = 0.0

    # Monitor stats
    avg_iterations: float = 0.0
    max_iterations: int = 0

    # Errors
    errors: List[str] = field(default_factory=list)

    def compute_stats(self):
        """Compute aggregate statistics from results."""
        if not self.results:
            return

        self.num_questions = len(self.results)

        # Successful results only (no errors)
        successful = [r for r in self.results if r.error is None]
        if not successful:
            return

        # Scoring
        scores = [r.bot_score for r in successful]
        self.avg_bot_score = sum(scores) / len(scores)
        self.median_bot_score = sorted(scores)[len(scores) // 2]

        # Baseline comparison (only for results with baselines)
        with_baseline = [r for r in successful if r.has_baseline]
        if with_baseline:
            baseline_scores = [r.baseline_score for r in with_baseline if r.baseline_score is not None]
            if baseline_scores:
                self.avg_baseline_score = sum(baseline_scores) / len(baseline_scores)
                self.median_baseline_score = sorted(baseline_scores)[len(baseline_scores) // 2]

            beats_count = sum(1 for r in with_baseline if r.beats_baseline)
            self.pct_beats_baseline = beats_count / len(with_baseline) * 100

        # Timing
        times = [r.forecast_time_seconds for r in successful]
        self.avg_time_per_question = sum(times) / len(times)

        # Tokens and cost
        self.total_agent_tokens = sum(r.agent_input_tokens + r.agent_output_tokens for r in successful)
        self.total_monitor_tokens = sum(r.monitor_input_tokens + r.monitor_output_tokens for r in successful)
        self.total_cost_usd = sum(r.total_cost_usd for r in successful)
        self.avg_cost_per_question = self.total_cost_usd / len(successful)

        # Monitor stats
        iterations = [r.iteration_count for r in successful]
        self.avg_iterations = sum(iterations) / len(iterations)
        self.max_iterations = max(iterations) if iterations else 0

        # Errors
        self.errors = [r.error for r in self.results if r.error is not None]

    def summary_dict(self) -> Dict[str, Any]:
        """Get summary as dict for JSON export."""
        return {
            "platform": self.platform,
            "model": self.model,
            "monitor_model": self.monitor_model,
            "num_questions": self.num_questions,
            "total_time_seconds": self.total_time_seconds,
            "avg_time_per_question": self.avg_time_per_question,
            "scoring": {
                "avg_bot_score": self.avg_bot_score,
                "median_bot_score": self.median_bot_score,
                "avg_baseline_score": self.avg_baseline_score,
                "median_baseline_score": self.median_baseline_score,
                "pct_beats_baseline": self.pct_beats_baseline,
            },
            "tokens": {
                "total_agent_tokens": self.total_agent_tokens,
                "total_monitor_tokens": self.total_monitor_tokens,
                "total_cost_usd": self.total_cost_usd,
                "avg_cost_per_question": self.avg_cost_per_question,
            },
            "monitor": {
                "avg_iterations": self.avg_iterations,
                "max_iterations": self.max_iterations,
            },
            "errors": self.errors,
        }
