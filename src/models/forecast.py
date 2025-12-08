"""
Forecast data models.

These are our internal models that wrap/extend forecasting-tools models.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any, Dict


@dataclass
class ForecastResult:
    """
    Result of a forecast on a single question.

    Attributes:
        question_text: The question being forecasted
        question_url: Metaculus URL for the question
        probability: Predicted probability (0.01-0.99 for binary)
        reasoning: Full reasoning/analysis text
        research_summary: Summary of research conducted
        confidence: Self-assessed confidence in the forecast
        timestamp: When the forecast was made
        metadata: Additional metadata (model used, cost, etc.)
    """

    question_text: str
    probability: float
    reasoning: str
    question_url: Optional[str] = None
    research_summary: Optional[str] = None
    confidence: Optional[float] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "question_text": self.question_text,
            "question_url": self.question_url,
            "probability": self.probability,
            "reasoning": self.reasoning,
            "research_summary": self.research_summary,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ForecastResult":
        """Create from dictionary."""
        data = data.copy()
        if "timestamp" in data and isinstance(data["timestamp"], str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        return cls(**data)


@dataclass
class ResearchResult:
    """
    Result of research phase.

    Attributes:
        query: The research query/question
        findings: Key findings from research
        sources: List of sources consulted
        raw_response: Raw response from research agent
    """

    query: str
    findings: str
    sources: list[str] = field(default_factory=list)
    raw_response: Optional[str] = None


@dataclass
class BenchmarkResult:
    """
    Result of benchmarking a forecaster.

    Attributes:
        bot_name: Name of the forecaster bot
        num_questions: Number of questions in benchmark
        expected_score: Expected baseline score
        forecasts: List of individual forecast results
        errors: List of any errors encountered
    """

    bot_name: str
    num_questions: int
    expected_score: float
    forecasts: list[ForecastResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
