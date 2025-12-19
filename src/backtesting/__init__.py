"""
Backtesting framework for forecaster agents.

Provides actual score computation based on resolution outcomes,
not just expected scores based on community predictions.

Unified framework:
- models: Platform-agnostic data models (QuestionResult, EvaluationResults)
- utils: TeeLogger, metadata extraction, artifact copying
- evaluator: Shared evaluation loop (run_evaluation, evaluate_question)
- graphs: Unified graphing (plot_question_progression, plot_aggregate_progression, etc.)
- reports: Unified reporting (generate_question_report, generate_evaluation_readme)
- scorer: Scoring functions (binary_baseline_score, numeric_baseline_score, etc.)
"""

# Unified models
from .models import QuestionResult, EvaluationResults, BenchmarkTask, SubQuestion

# Unified utilities
from .utils import TeeLogger, extract_metadata_from_result, copy_agent_artifacts

# Unified evaluator
from .evaluator import run_evaluation, evaluate_question

# JSONL benchmark loader
from .loader import load_benchmark, validate_jsonl_file

# Unified graphs
from .graphs import (
    plot_question_progression,
    plot_aggregate_progression,
    plot_score_comparison_bar,
    plot_binary_distribution,
    plot_numeric_distribution,
)

# Unified reports
from .reports import (
    generate_question_report,
    generate_evaluation_readme,
    save_results_json,
)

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
    # Unified models
    "QuestionResult",
    "EvaluationResults",
    "BenchmarkTask",
    "SubQuestion",
    # Unified utilities
    "TeeLogger",
    "extract_metadata_from_result",
    "copy_agent_artifacts",
    # Unified evaluator
    "run_evaluation",
    "evaluate_question",
    # JSONL benchmark loader
    "load_benchmark",
    "validate_jsonl_file",
    # Unified graphs
    "plot_question_progression",
    "plot_aggregate_progression",
    "plot_score_comparison_bar",
    "plot_binary_distribution",
    "plot_numeric_distribution",
    # Unified reports
    "generate_question_report",
    "generate_evaluation_readme",
    "save_results_json",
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
