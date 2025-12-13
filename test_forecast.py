#!/usr/bin/env python3
"""
Evaluation script for the Metaculus Forecaster.

Runs forecaster agent on resolved questions from minibench tournaments and
computes baseline scores compared to community predictions.

Uses stratified random sampling to ensure at least 1 question of each type:
- Binary: Yes/No questions
- Multiple Choice: Questions with multiple options
- Numeric/Discrete: Continuous or discrete value predictions

Usage:
    python test_forecast.py                              # Run evaluation on 10 random questions (all types)
    python test_forecast.py -n 5                         # Run on 5 questions
    python test_forecast.py --model sonnet               # Use sonnet model
    python test_forecast.py --monitor haiku              # Use haiku for reasoning monitor
    python test_forecast.py --search-mode websearch      # Use WebSearch (default)
    python test_forecast.py --search-mode mcp            # Use MCP tools instead
    python test_forecast.py --url "..."                  # Run specific URL (no scoring)
    python test_forecast.py --tournament minibench-2025-11-24  # Specific tournament
    python test_forecast.py --graph                      # Save comparison graph
"""
# fastest
# python test_forecast.py -n 1 --model haiku --graph --max-turns 1 --max-monitor-retries 1 --checkpoint

# python test_forecast.py -n 10 --model haiku --graph --monitor claude-opus-4-5-20251101
# python test_forecast.py -n 1 --model haiku --graph --monitor claude-opus-4-5-20251101
# python test_forecast.py -n 10 --model sonnet --graph --monitor claude-opus-4-5-20251101
# python test_forecast.py -n 10 --model opus --graph --monitor claude-opus-4-5-20251101
# also ablate tools, exa, asknews, perplexity, exa has publisheddate: https://docs.exa.ai/reference/search, https://docs.asknews.app/en/news, https://docs.perplexity.ai/guides/search-date-time-filters#last-updated-before-filter, https://parallel.ai/blog/introducing-parallel, https://www.linkup.so/, look into how in depth the results can be, test all 8 configurations of on and off. Test each individiually and all toegether


# also test z-ai/glm-4.6 extended thinking, kimi-k2-thinking, qwen3-max, oss 120b, deepseek 3.2, https://artificialanalysis.ai/

# get cost of each over 5 monitor iterations to determine what is the best, before making experience db
# test optimal monitor, then optimol model
models = ["haiku", "sonnet", "opus", "openrouter/openai/gpt-oss-120b", "openrouter/deepseek/deepseek-v3.2", "openrouter/moonshotai/kimi-k2-thinking", "openrouter/minimax/minimax-m2", "openrouter/z-ai/glm-4.6"] 
monitors = ["haiku", "sonnet", "opus", "openrouter/openai/gpt-oss-120b", "openrouter/deepseek/deepseek-v3.2"]
# prioritize latency for both with openrouter

import argparse
import asyncio
import io
import json
import random
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
from dotenv import load_dotenv


# =============================================================================
# TeeLogger - Capture stdout to file while still printing to console
# =============================================================================

class TeeLogger:
    """
    Tee stdout to both console and a file.

    Usage:
        tee = TeeLogger("output.txt")
        tee.start()
        print("This goes to both console and file")
        tee.stop()
    """
    def __init__(self, filepath: Path):
        self.filepath = Path(filepath)
        self.file = None
        self.original_stdout = None
        self.buffer = io.StringIO()

    def start(self):
        """Start capturing stdout."""
        self.original_stdout = sys.stdout
        self.file = open(self.filepath, 'w', encoding='utf-8')
        sys.stdout = self

    def stop(self):
        """Stop capturing and restore original stdout."""
        if self.original_stdout:
            sys.stdout = self.original_stdout
        if self.file:
            self.file.close()

    def write(self, text):
        """Write to both console and file."""
        if self.original_stdout:
            self.original_stdout.write(text)
        if self.file:
            self.file.write(text)
            self.file.flush()  # Ensure immediate write

    def flush(self):
        """Flush both streams."""
        if self.original_stdout:
            self.original_stdout.flush()
        if self.file:
            self.file.flush()


class QuestionLogger:
    """
    Capture stdout to a per-question log file while still printing to console.

    Unlike TeeLogger which replaces stdout globally, this uses a context manager
    pattern and works in parallel evaluation scenarios.

    Usage:
        with QuestionLogger("q123_log.txt") as logger:
            print("This goes to both console and the question log")
    """
    def __init__(self, filepath: Path):
        self.filepath = Path(filepath)
        self.file = None
        self.buffer = []
        self._active = False

    def __enter__(self):
        """Start capturing."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self.file = open(self.filepath, 'w', encoding='utf-8')
        self._active = True
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop capturing and close file."""
        self._active = False
        if self.file:
            self.file.close()
        return False  # Don't suppress exceptions

    def log(self, text: str):
        """Write text to both console and file."""
        print(text)
        if self._active and self.file:
            self.file.write(text + "\n")
            self.file.flush()

    def log_raw(self, text: str):
        """Write text to file only (no console output)."""
        if self._active and self.file:
            self.file.write(text)
            self.file.flush()

# Graphing support (optional)
try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# Load environment variables from .env
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

# Import from forecasting-tools (PyPI package)
from forecasting_tools import (
    MetaculusApi,
    ApiFilter,
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)

from src.clients.metaculus import MetaculusClient
from src.agents.orchestrator import ForecasterAgent
from src.backtesting.scorer import (
    binary_baseline_score,
    multiple_choice_baseline_score,
    numeric_baseline_score,
    score_interpretation,
    clamp_prediction,
)


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class EvaluationResult:
    """Result of evaluating a single question."""
    question_id: int
    question_url: str
    question_type: str
    question_text: str

    # Bot results
    bot_prediction: Union[float, dict, None]
    bot_score: Optional[float]

    # Community results
    community_prediction: Union[float, dict, None]  # float for binary, dict for MC
    community_score: Optional[float]

    # Resolution
    resolution: Any
    resolution_string: str

    # Comparison
    score_vs_community: Optional[float] = None  # bot_score - community_score

    # Metadata
    forecast_time_seconds: float = 0.0
    error: Optional[str] = None
    submission_metadata: Optional[dict] = None  # Contains percentiles/options for scoring

    # Monitor iteration data (for score progression charts)
    iteration_count: int = 0
    iteration_history: list[float] = field(default_factory=list)  # Point estimates at each iteration
    submission_history: list[dict] = field(default_factory=list)  # Full submission data at each iteration

    # Monitor token usage
    monitor_input_tokens: int = 0
    monitor_output_tokens: int = 0

    # Log file path (per-question)
    log_file_path: Optional[str] = None

    # LangSmith trajectory URL
    langsmith_url: Optional[str] = None

    def __post_init__(self):
        if self.bot_score is not None and self.community_score is not None:
            self.score_vs_community = self.bot_score - self.community_score


@dataclass
class EvaluationResults:
    """Aggregated evaluation results."""
    tournament: str
    model: str
    num_questions: int
    results: list[EvaluationResult] = field(default_factory=list)

    # Aggregate scores (computed in __post_init__)
    bot_avg_score: Optional[float] = None
    bot_median_score: Optional[float] = None
    community_avg_score: Optional[float] = None
    community_median_score: Optional[float] = None

    # By question type
    scores_by_type: dict[str, dict] = field(default_factory=dict)

    # Timing
    total_time_seconds: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    num_errors: int = 0

    def __post_init__(self):
        """Compute aggregate statistics."""
        # Bot scores
        bot_scores = [r.bot_score for r in self.results if r.bot_score is not None]
        if bot_scores:
            self.bot_avg_score = float(np.mean(bot_scores))
            self.bot_median_score = float(np.median(bot_scores))

        # Community scores
        community_scores = [r.community_score for r in self.results if r.community_score is not None]
        if community_scores:
            self.community_avg_score = float(np.mean(community_scores))
            self.community_median_score = float(np.median(community_scores))

        # Group by question type
        for r in self.results:
            qtype = r.question_type
            if qtype not in self.scores_by_type:
                self.scores_by_type[qtype] = {"bot_scores": [], "community_scores": []}
            if r.bot_score is not None:
                self.scores_by_type[qtype]["bot_scores"].append(r.bot_score)
            if r.community_score is not None:
                self.scores_by_type[qtype]["community_scores"].append(r.community_score)

        self.num_errors = sum(1 for r in self.results if r.error is not None)

    def print_summary(self):
        """Print formatted summary."""
        print()
        print("=" * 70)
        print("EVALUATION RESULTS SUMMARY")
        print("=" * 70)
        print(f"Tournament: {self.tournament}")
        print(f"Model: {self.model}")
        print(f"Questions: {self.num_questions} (Errors: {self.num_errors})")
        print(f"Total Time: {self.total_time_seconds:.1f}s")
        print()

        # Overall scores
        print("-" * 70)
        print("OVERALL SCORES (higher is better, 0 = random baseline)")
        print("-" * 70)
        print(f"{'':20} {'Average':>12} {'Median':>12}")
        print(f"{'Bot:':20} {self.bot_avg_score:>12.2f} {self.bot_median_score:>12.2f}" if self.bot_avg_score else f"{'Bot:':20} {'N/A':>12} {'N/A':>12}")
        print(f"{'Community:':20} {self.community_avg_score:>12.2f} {self.community_median_score:>12.2f}" if self.community_avg_score else f"{'Community:':20} {'N/A':>12} {'N/A':>12}")

        if self.bot_avg_score and self.community_avg_score:
            diff = self.bot_avg_score - self.community_avg_score
            print(f"{'Bot vs Community:':20} {diff:>+12.2f}")
            if diff > 0:
                print("  -> Bot outperformed community!")
            elif diff < 0:
                print("  -> Community outperformed bot")
        print()

        # By question type
        if self.scores_by_type:
            print("-" * 70)
            print("SCORES BY QUESTION TYPE")
            print("-" * 70)
            for qtype, scores in self.scores_by_type.items():
                bot_scores = scores["bot_scores"]
                comm_scores = scores["community_scores"]
                bot_avg = np.mean(bot_scores) if bot_scores else None
                comm_avg = np.mean(comm_scores) if comm_scores else None
                print(f"{qtype}:")
                print(f"  Bot: {bot_avg:.2f} (n={len(bot_scores)})" if bot_avg else f"  Bot: N/A")
                print(f"  Community: {comm_avg:.2f} (n={len(comm_scores)})" if comm_avg else f"  Community: N/A")
            print()

        # Individual results with full details
        print("-" * 70)
        print("INDIVIDUAL RESULTS (with predictions and resolutions)")
        print("-" * 70)
        for i, r in enumerate(self.results, 1):
            status = "ERR" if r.error else "OK"

            # Format predictions based on question type
            if r.question_type == "binary":
                # Binary: show as percentage
                if isinstance(r.bot_prediction, float):
                    bot_pred_str = f"{r.bot_prediction:.1%}"
                else:
                    bot_pred_str = "N/A"
                if isinstance(r.community_prediction, float):
                    cp_pred_str = f"{r.community_prediction:.1%}"
                else:
                    cp_pred_str = "N/A"
            elif r.question_type == "numeric":
                # Numeric: show as actual value
                if isinstance(r.bot_prediction, float):
                    bot_pred_str = f"{r.bot_prediction:.2f}"
                elif isinstance(r.bot_prediction, dict) and "median" in r.bot_prediction:
                    bot_pred_str = f"{r.bot_prediction['median']:.2f}"
                else:
                    bot_pred_str = "N/A"
                if isinstance(r.community_prediction, float):
                    cp_pred_str = f"{r.community_prediction:.2f}"
                else:
                    cp_pred_str = "N/A"
            elif r.question_type == "multiple_choice":
                # Multiple choice: show selected option or probability dist
                # Get options from submission_metadata if available
                options_dict = None
                if r.submission_metadata and "options" in r.submission_metadata:
                    options_dict = r.submission_metadata["options"]
                elif isinstance(r.bot_prediction, dict):
                    options_dict = r.bot_prediction

                if options_dict:
                    top_opt = max(options_dict, key=options_dict.get)
                    bot_pred_str = f"{top_opt[:10]}({options_dict[top_opt]:.0%})"
                elif isinstance(r.bot_prediction, float):
                    # Just the probability
                    bot_pred_str = f"{r.bot_prediction:.0%}"
                else:
                    bot_pred_str = "N/A"

                if isinstance(r.community_prediction, dict):
                    if r.community_prediction:
                        top_opt = max(r.community_prediction, key=r.community_prediction.get)
                        cp_pred_str = f"{top_opt[:10]}({r.community_prediction[top_opt]:.0%})"
                    else:
                        cp_pred_str = "dist"
                else:
                    cp_pred_str = "N/A"
            else:
                # Fallback
                bot_pred_str = str(r.bot_prediction)[:15] if r.bot_prediction else "N/A"
                cp_pred_str = str(r.community_prediction)[:15] if r.community_prediction else "N/A"

            # Format scores
            bot_score_str = f"{r.bot_score:+.1f}" if r.bot_score is not None else "N/A"
            cp_score_str = f"{r.community_score:+.1f}" if r.community_score is not None else "N/A"
            diff_str = f"{r.score_vs_community:+.1f}" if r.score_vs_community is not None else "N/A"

            print(f"\n{i:2}. [{status}] {r.question_type}")
            print(f"    Q: {r.question_text[:65]}...")
            print(f"    Resolution: {r.resolution_string}")
            print(f"    Bot:       {bot_pred_str:>7} pred -> {bot_score_str:>7} score")
            print(f"    Community: {cp_pred_str:>7} pred -> {cp_score_str:>7} score")
            print(f"    Diff: {diff_str} (positive = bot wins)")
            if r.langsmith_url:
                print(f"    Trajectory: {r.langsmith_url}")
            # Time, iterations, and tokens
            print(f"    Time: {r.forecast_time_seconds:.1f}s, Iterations: {r.iteration_count}")
            if r.monitor_input_tokens or r.monitor_output_tokens:
                print(f"    Monitor Tokens: {r.monitor_input_tokens:,} in / {r.monitor_output_tokens:,} out")
            if r.log_file_path:
                print(f"    Log: {r.log_file_path}")
            if r.error:
                print(f"    ERROR: {r.error[:60]}")
        print()


# =============================================================================
# Hardcoded Evaluation Questions (for reproducibility)
# =============================================================================

# 10 hardcoded question URLs for consistent evaluation (minibench-2025-11-24)
# Mix of types: 6 binary, 2 numeric (continuous), 2 multiple choice
EVALUATION_QUESTION_URLS = [
    # Numeric questions (continuous - Treasury yields)
    "https://www.metaculus.com/questions/40789",  # Treasury yield (DGS20)
    # community: 53.5
    # Multiple choice questions
    "https://www.metaculus.com/questions/40817",  # Jonathan Joss Google Trends
    # community: -56.3
    # Binary questions (stock price comparisons)
    "https://www.metaculus.com/questions/40825",  # D (Dominion Energy) stock
    # community: -5.9
    "https://www.metaculus.com/questions/40834",  # UBER stock
    # community: 13.8
    "https://www.metaculus.com/questions/40824",  # HIG (Hartford) stock
    # community: -12
    "https://www.metaculus.com/questions/40806",  # USB (US Bancorp) stock
    # community: 13.8
    "https://www.metaculus.com/questions/40826",  # DOV (Dover) stock
    # community: -15.2
    "https://www.metaculus.com/questions/40794",  # VRTX stock
    # community: 13.8
    # Numeric question (continuous - Treasury yield)
    "https://www.metaculus.com/questions/40790",  # Treasury yield (DGS7)
    # community: 70.1
    "https://www.metaculus.com/questions/40837",  # Jasmine Crockett Google Trends
    # community: -37.9
]


# =============================================================================
# Question Fetching
# =============================================================================

async def get_evaluation_questions(
    num_questions: int = 10,
) -> list[MetaculusQuestion]:
    """
    Fetch hardcoded evaluation questions for reproducible testing.

    The questions are pre-selected to include a mix of types:
    - 6 binary (stock price comparisons)
    - 1 numeric (treasury yield)
    - 1 discrete (integer count)
    - 2 multiple choice (Google Trends)

    Args:
        num_questions: Number of questions to return (max 10)

    Returns:
        List of MetaculusQuestion objects in fixed order
    """
    from forecasting_tools import MetaculusApi

    urls_to_fetch = EVALUATION_QUESTION_URLS[:num_questions]
    print(f"Fetching {len(urls_to_fetch)} hardcoded evaluation questions...")

    questions = []
    for i, url in enumerate(urls_to_fetch, 1):
        try:
            # get_question_by_url is sync, not async
            q = MetaculusApi.get_question_by_url(url)
            questions.append(q)
            qtype = type(q).__name__.replace("Question", "").lower()
            print(f"  [{i}] {qtype}: {q.question_text[:50]}...")
        except Exception as e:
            print(f"  [{i}] Error fetching {url}: {e}")

    print(f"Total fetched: {len(questions)} questions")
    return questions


async def get_resolved_minibench_questions(
    tournament_slug: str = "minibench-2025-11-24",
    num_questions: int = 10,
    question_types: list[str] = None,
    random_sample: bool = True,
) -> list[MetaculusQuestion]:
    """
    Fetch resolved questions from a minibench tournament (dynamic fetching).

    NOTE: For standard evaluation, use get_evaluation_questions() instead
    which uses hardcoded URLs for reproducibility.

    Args:
        tournament_slug: Tournament slug (e.g., "minibench-2025-11-24")
        num_questions: Number of questions to return
        question_types: List of types to include (default: all types)
        random_sample: If True, randomly sample from resolved questions

    Returns:
        List of resolved MetaculusQuestion objects
    """
    if question_types is None:
        question_types = ["binary", "numeric", "multiple_choice"]  # All types by default

    print(f"Fetching resolved questions from tournament: {tournament_slug}")
    print(f"Question types: {question_types}")

    api_filter = ApiFilter(
        allowed_statuses=["resolved"],
        allowed_tournaments=[tournament_slug],
        allowed_types=question_types,
    )

    questions = await MetaculusApi.get_questions_matching_filter(
        api_filter,
        error_if_question_target_missed=False,
    )

    # Filter out cancelled/ambiguous resolutions
    valid_questions = []
    for q in questions:
        if q.resolution_string in ["annulled", "ambiguous"]:
            continue
        valid_questions.append(q)

    print(f"Found {len(valid_questions)} valid resolved questions")

    # Sample if needed
    if num_questions and len(valid_questions) > num_questions:
        if random_sample:
            valid_questions = random.sample(valid_questions, num_questions)
        else:
            valid_questions = valid_questions[:num_questions]

    return valid_questions


# =============================================================================
# Community Prediction Extraction (for all question types)
# =============================================================================

def get_mc_community_prediction(question: MultipleChoiceQuestion) -> Optional[dict[str, float]]:
    """
    Extract community prediction probabilities for each option.

    For Multiple Choice questions, the community prediction is stored as
    a dict mapping option names to their predicted probabilities.

    Args:
        question: Resolved MultipleChoiceQuestion

    Returns:
        Dict mapping option names to probabilities, or None if not available
    """
    try:
        aggregations = question.api_json.get("question", {}).get("aggregations", {})

        # Try recency_weighted first (Metaculus's preferred weighting)
        latest = aggregations.get("recency_weighted", {}).get("latest")
        if latest is None:
            # Fall back to unweighted
            latest = aggregations.get("unweighted", {}).get("latest")

        if latest is None:
            return None

        # For MC, latest contains option probabilities in "centers" array
        # Options come from question.options (list of strings)
        if isinstance(latest, dict) and "centers" in latest:
            # Get option labels from question
            options = question.api_json.get("question", {}).get("options", [])
            centers = latest.get("centers", [])

            if options and len(centers) == len(options):
                # Options can be list of strings or list of dicts with "label"
                result = {}
                for i, opt in enumerate(options):
                    if isinstance(opt, dict):
                        label = opt.get("label", str(opt))
                    else:
                        label = str(opt)
                    result[label] = centers[i]
                return result

        return None

    except (KeyError, TypeError, AttributeError) as e:
        print(f"  Warning: Error extracting MC community prediction: {e}")
        return None


def get_numeric_community_cdf(question: NumericQuestion) -> Optional[list[tuple[float, float]]]:
    """
    Extract community CDF for numeric/discrete questions.

    For numeric questions, the community prediction is stored as a CDF
    (cumulative distribution function) with values at specific percentiles.

    Args:
        question: Resolved NumericQuestion (includes DiscreteQuestion)

    Returns:
        List of (value, cumulative_probability) tuples, or None if not available
    """
    try:
        q_data = question.api_json.get("question", {})
        aggregations = q_data.get("aggregations", {})

        # Try recency_weighted first
        latest = aggregations.get("recency_weighted", {}).get("latest")
        if latest is None:
            latest = aggregations.get("unweighted", {}).get("latest")

        if latest is None:
            return None

        # Get the CDF values (forecast_values) and corresponding x-axis values
        # The format is typically: latest = [cdf_value_1, cdf_value_2, ...]
        # with x-axis from scaling.continuous_range

        scaling = q_data.get("scaling", {})
        continuous_range = scaling.get("continuous_range")

        if continuous_range is None:
            # Try to build range from bounds
            range_min = scaling.get("range_min", question.lower_bound)
            range_max = scaling.get("range_max", question.upper_bound)
            if range_min is None or range_max is None:
                return None
            # Standard 201 points for continuous
            continuous_range = np.linspace(range_min, range_max, 201).tolist()

        # Handle different formats of latest
        if isinstance(latest, dict):
            # May have forecast_values key
            cdf_values = latest.get("forecast_values", latest.get("values"))
            if cdf_values is None and "centers" in latest:
                # For discrete, may use centers differently
                return None
        elif isinstance(latest, list):
            cdf_values = latest
        else:
            return None

        if cdf_values is None or len(cdf_values) == 0:
            return None

        # Ensure lengths match
        if len(continuous_range) != len(cdf_values):
            print(f"  Warning: CDF length mismatch: {len(continuous_range)} vs {len(cdf_values)}")
            return None

        # Return as (value, cumulative_probability) tuples
        return list(zip(continuous_range, cdf_values))

    except (KeyError, TypeError, AttributeError) as e:
        print(f"  Warning: Error extracting numeric community CDF: {e}")
        return None


# =============================================================================
# Scoring Functions
# =============================================================================

def get_question_type(question: MetaculusQuestion) -> str:
    """Get question type string."""
    if isinstance(question, BinaryQuestion):
        return "binary"
    elif isinstance(question, NumericQuestion):
        return "numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        return "multiple_choice"
    else:
        return "unknown"


def score_bot_prediction(
    question: MetaculusQuestion,
    prediction: Union[float, dict, None],
    submission_metadata: Optional[dict] = None,
) -> Optional[float]:
    """
    Score a bot's prediction against the actual resolution.

    Args:
        question: The resolved question
        prediction: Bot's prediction (float for binary, dict for MC)
        submission_metadata: Full submission data including percentiles for numeric

    Returns:
        Baseline score (higher is better, 0 = random)
    """
    if prediction is None:
        return None

    try:
        if isinstance(question, BinaryQuestion):
            resolution = question.binary_resolution
            if resolution is None or not isinstance(resolution, bool):
                return None
            return binary_baseline_score(float(prediction), resolution)

        elif isinstance(question, MultipleChoiceQuestion):
            resolution = question.mc_resolution
            if resolution is None:
                return None
            # Use options dict from submission metadata if available
            options_dict = None
            if submission_metadata and "options" in submission_metadata:
                options_dict = submission_metadata["options"]
            elif isinstance(prediction, dict):
                options_dict = prediction
            if options_dict is None:
                return None
            return multiple_choice_baseline_score(options_dict, str(resolution))

        elif isinstance(question, NumericQuestion):
            # Get resolution
            resolution = getattr(question, 'numeric_resolution', None)
            if resolution is None:
                resolution = question.typed_resolution
            if resolution is None or not isinstance(resolution, (int, float)):
                return None

            # Get bounds
            lower_bound = question.lower_bound
            upper_bound = question.upper_bound
            if lower_bound is None or upper_bound is None:
                print(f"  Warning: Missing bounds for numeric question")
                return None

            # Build CDF from bot's percentiles
            if submission_metadata and "percentiles" in submission_metadata:
                percentiles = submission_metadata["percentiles"]
                # Convert percentile dict to CDF format: list of (value, cumulative_prob)
                # Percentile keys are "1", "5", "10", etc.
                cdf = []
                for pct_key in sorted(percentiles.keys(), key=lambda x: int(x)):
                    pct = int(pct_key)
                    value = float(percentiles[pct_key])
                    cdf.append((value, pct / 100.0))

                try:
                    return numeric_baseline_score(
                        cdf,
                        float(resolution),
                        lower_bound,
                        upper_bound,
                    )
                except Exception as e:
                    print(f"  Warning: Numeric scoring error: {e}")
                    return None
            else:
                print(f"  Warning: No percentiles in submission for numeric question")
                return None

        return None

    except Exception as e:
        print(f"  Warning: Error scoring bot prediction: {e}")
        return None


def score_community_prediction(question: MetaculusQuestion) -> Optional[float]:
    """
    Score the community prediction against the actual resolution.

    First tries to extract the official score from the Metaculus API (spot_baseline_score),
    then falls back to formula-based computation for binary/MC.

    Args:
        question: The resolved question

    Returns:
        Baseline score for community prediction
    """
    try:
        # First, try to get official score from Metaculus API
        # This is the most accurate for all question types, especially numeric
        aggregations = question.api_json.get("question", {}).get("aggregations", {})
        for agg_type in ["recency_weighted", "unweighted"]:
            score_data = aggregations.get(agg_type, {}).get("score_data", {})
            if score_data:
                spot_score = score_data.get("spot_baseline_score")
                if spot_score is not None:
                    return float(spot_score)

        # Fallback to formula-based computation if API score not available
        if isinstance(question, BinaryQuestion):
            # Get community prediction at close time
            cp = question.community_prediction_at_access_time
            if question.close_time:
                try:
                    cp_at_close = question.get_cp_at_time(question.close_time)
                    if cp_at_close is not None:
                        cp = cp_at_close
                except (KeyError, TypeError):
                    # Some questions don't have aggregation history
                    pass

            if cp is None:
                return None

            resolution = question.binary_resolution
            if resolution is None or not isinstance(resolution, bool):
                return None

            return binary_baseline_score(cp, resolution)

        elif isinstance(question, MultipleChoiceQuestion):
            # Get community prediction probabilities for each option
            cp_dict = get_mc_community_prediction(question)
            if cp_dict is None:
                return None

            resolution = question.mc_resolution
            if resolution is None:
                return None

            # Convert resolution to string for matching
            try:
                return multiple_choice_baseline_score(cp_dict, str(resolution))
            except ValueError as e:
                print(f"  Warning: MC scoring error: {e}")
                return None

        elif isinstance(question, NumericQuestion):
            # Get community CDF
            cdf = get_numeric_community_cdf(question)
            if cdf is None:
                return None

            # Get resolution - could be numeric_resolution or typed_resolution
            resolution = getattr(question, 'numeric_resolution', None)
            if resolution is None:
                resolution = question.typed_resolution

            if resolution is None or not isinstance(resolution, (int, float)):
                return None

            # Get bounds
            lower_bound = question.lower_bound
            upper_bound = question.upper_bound

            if lower_bound is None or upper_bound is None:
                print(f"  Warning: Missing bounds for numeric question")
                return None

            try:
                return numeric_baseline_score(
                    cdf,
                    float(resolution),
                    lower_bound,
                    upper_bound,
                )
            except Exception as e:
                print(f"  Warning: Numeric scoring error: {e}")
                return None

        return None

    except Exception as e:
        print(f"  Warning: Error scoring community prediction: {e}")
        return None


# =============================================================================
# Artifact Copying (conversation logs, checkpoints)
# =============================================================================

def _copy_agent_artifacts_to_scores(
    agent_output_dir: Path,
    scores_dir: Path,
    question_id: int,
    qtype: str,
) -> None:
    """
    Copy conversation logs, monitor logs, and checkpoints from agent output to scores folder.

    Creates a subfolder for each question with:
    - conversation_logs/ (main_agent.md, subagent_*.md)
    - monitor_logs/ (iter_01_critique.md, iter_02_critique.md, ...)
    - checkpoints/ (if any were saved)

    Args:
        agent_output_dir: The agent's research/questions/<slug>/<timestamp> folder
        scores_dir: The scores/<timestamp>_agent-*_monitor-* folder
        question_id: Question ID for naming
        qtype: Question type (binary, numeric, multiple_choice)
    """
    import shutil

    # Create question-specific folder in scores
    question_folder = scores_dir / f"q{question_id}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    # Copy conversation_logs if they exist
    conv_logs_src = agent_output_dir / "conversation_logs"
    if conv_logs_src.exists():
        conv_logs_dst = question_folder / "conversation_logs"
        if conv_logs_dst.exists():
            shutil.rmtree(conv_logs_dst)
        shutil.copytree(conv_logs_src, conv_logs_dst)
        print(f"  📝 Copied conversation logs to {conv_logs_dst}")

    # Copy monitor_logs if they exist
    monitor_logs_src = agent_output_dir / "monitor_logs"
    if monitor_logs_src.exists():
        monitor_logs_dst = question_folder / "monitor_logs"
        if monitor_logs_dst.exists():
            shutil.rmtree(monitor_logs_dst)
        shutil.copytree(monitor_logs_src, monitor_logs_dst)
        print(f"  🔍 Copied monitor logs to {monitor_logs_dst}")

    # Copy checkpoints if they exist
    checkpoints_src = agent_output_dir / "checkpoints"
    if checkpoints_src.exists():
        checkpoints_dst = question_folder / "checkpoints"
        if checkpoints_dst.exists():
            shutil.rmtree(checkpoints_dst)
        shutil.copytree(checkpoints_src, checkpoints_dst)
        print(f"  📸 Copied checkpoints to {checkpoints_dst}")

    # Also copy key files for quick reference
    for filename in ["result.json", "forecast_report.md", "submission.json"]:
        src = agent_output_dir / filename
        if src.exists():
            dst = question_folder / filename
            shutil.copy(src, dst)


# =============================================================================
# Report Generation
# =============================================================================

def _generate_question_report(
    scores_dir: Path,
    question_id: int,
    qtype: str,
    question_text: str,
    resolution_string: str,
    result: EvaluationResult,
    agent_output_dir: Optional[str],
    critique_logs: list[dict],
    langsmith_url: Optional[str],
) -> Path:
    """
    Generate report.md with all links and monitor iteration table.

    Args:
        scores_dir: The scores/<timestamp>_agent-*_monitor-* folder
        question_id: Question ID
        qtype: Question type (binary, numeric, multiple_choice)
        question_text: The question text
        resolution_string: Resolution as string
        result: EvaluationResult with scores
        agent_output_dir: Path to agent's research folder
        critique_logs: List of critique log dicts from monitor
        langsmith_url: Optional LangSmith trajectory URL

    Returns:
        Path to the generated report.md
    """
    question_folder = scores_dir / f"q{question_id}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    # Calculate score difference
    score_diff = (result.bot_score or 0) - (result.community_score or 0)

    # Build monitor iterations table
    iter_rows = []
    total_in_tokens = 0
    total_out_tokens = 0
    total_time = 0.0

    for log in critique_logs:
        # Extract prediction value for display
        pred_display = "N/A"
        forecast = log.get("proposed_forecast", {})
        if "probability" in forecast:
            pred_display = f"{forecast['probability']:.1%}"
        elif "percentiles" in forecast:
            pcts = forecast["percentiles"]
            if isinstance(pcts, str):
                try:
                    pcts = json.loads(pcts)
                except:
                    pcts = {}
            median = pcts.get("50") or pcts.get(50)
            if median is not None:
                pred_display = f"{float(median):.2f}"
        elif "options" in forecast:
            opts = forecast["options"]
            if isinstance(opts, str):
                try:
                    opts = json.loads(opts)
                except:
                    opts = {}
            if opts:
                top_opt = max(opts, key=opts.get)
                pred_display = f"{top_opt[:10]}({opts[top_opt]:.0%})"

        in_toks = log.get("input_tokens", 0)
        out_toks = log.get("output_tokens", 0)
        duration = log.get("duration_seconds", 0)

        total_in_tokens += in_toks
        total_out_tokens += out_toks
        total_time += duration

        iter_num = log.get("iteration", 0)
        decision = log.get("decision", "UNKNOWN")
        iter_rows.append(
            f"| {iter_num} | {pred_display} | {decision} | {in_toks:,} / {out_toks:,} | "
            f"{duration:.1f} | [Details](monitor_logs/iter_{iter_num:02d}_critique.md) |"
        )

    # Build links section
    links = []
    if langsmith_url:
        links.append(f"- [LangSmith Trajectory]({langsmith_url})")
    if agent_output_dir:
        links.append(f"- [Research Folder]({agent_output_dir})")

    # Build conversation logs section - use local paths (copied to scores folder)
    conv_logs_section = ""
    conv_logs_local = question_folder / "conversation_logs"
    if conv_logs_local.exists():
        conv_files = sorted(conv_logs_local.glob("*.md"))
        if conv_files:
            conv_logs_section = "\n## Conversation Logs\n"
            for f in conv_files:
                conv_logs_section += f"- [{f.stem}](conversation_logs/{f.name})\n"
    elif agent_output_dir:
        # Fallback to research folder if not copied yet
        conv_logs_dir = Path(agent_output_dir) / "conversation_logs"
        if conv_logs_dir.exists():
            conv_files = sorted(conv_logs_dir.glob("*.md"))
            if conv_files:
                conv_logs_section = "\n## Conversation Logs (in research folder)\n"
                for f in conv_files:
                    conv_logs_section += f"- [{f.stem}]({f})\n"

    # Build monitor logs section - use local paths (copied to scores folder)
    monitor_logs_section = ""
    monitor_logs_local = question_folder / "monitor_logs"
    if monitor_logs_local.exists():
        monitor_files = sorted(monitor_logs_local.glob("iter_*.md"))
        if monitor_files:
            monitor_logs_section = "\n## Monitor Critique Logs\n"
            for f in monitor_files:
                monitor_logs_section += f"- [{f.stem}](monitor_logs/{f.name})\n"
    elif agent_output_dir:
        # Fallback to research folder if not copied yet
        monitor_logs_dir = Path(agent_output_dir) / "monitor_logs"
        if monitor_logs_dir.exists():
            monitor_files = sorted(monitor_logs_dir.glob("iter_*.md"))
            if monitor_files:
                monitor_logs_section = "\n## Monitor Critique Logs (in research folder)\n"
                for f in monitor_files:
                    monitor_logs_section += f"- [{f.stem}]({f})\n"

    # Build checkpoints section - use local paths (copied to scores folder)
    checkpoints_section = ""
    checkpoints_local = question_folder / "checkpoints"
    if checkpoints_local.exists():
        checkpoint_dirs = sorted(checkpoints_local.glob("iter_*"))
        if checkpoint_dirs:
            checkpoints_section = "\n## Checkpoints\n"
            for d in checkpoint_dirs:
                checkpoints_section += f"- [{d.name}](checkpoints/{d.name})\n"
    elif agent_output_dir:
        # Fallback to research folder if not copied yet
        checkpoints_dir = Path(agent_output_dir) / "checkpoints"
        if checkpoints_dir.exists():
            checkpoint_dirs = sorted(checkpoints_dir.glob("iter_*"))
            if checkpoint_dirs:
                checkpoints_section = "\n## Checkpoints (in research folder)\n"
                for d in checkpoint_dirs:
                    checkpoints_section += f"- [{d.name}]({d})\n"

    # Format bot prediction
    bot_pred_str = str(result.bot_prediction) if result.bot_prediction is not None else "N/A"
    if qtype == "binary" and isinstance(result.bot_prediction, float):
        bot_pred_str = f"{result.bot_prediction:.1%}"
    elif qtype == "numeric" and isinstance(result.bot_prediction, float):
        bot_pred_str = f"{result.bot_prediction:.2f}"

    # Pre-format scores (can't use conditionals with format specifiers in f-strings)
    bot_score_str = f"{result.bot_score:.1f}" if result.bot_score is not None else "N/A"
    community_score_str = f"{result.community_score:.1f}" if result.community_score is not None else "N/A"
    score_diff_str = f"{score_diff:+.1f}"

    report = f"""# Question {question_id} - {qtype.title()}

**Question:** {question_text}
**Resolution:** {resolution_string}
**Bot Prediction:** {bot_pred_str}
**Bot Score:** {bot_score_str}
**Community Score:** {community_score_str}
**Score Diff:** {score_diff_str}

## Links
{chr(10).join(links) if links else '(No links available)'}
{conv_logs_section}
{monitor_logs_section}
{checkpoints_section}
## Monitor Iterations
| Iter | Prediction | Decision | Tokens (in/out) | Time (s) | Details |
|------|------------|----------|-----------------|----------|---------|
{chr(10).join(iter_rows) if iter_rows else '| - | - | - | - | - | No iterations |'}

**Total Monitor Tokens:** {total_in_tokens:,} in / {total_out_tokens:,} out
**Total Monitor Time:** {total_time:.1f}s
**Forecast Time:** {result.forecast_time_seconds:.1f}s
"""
    report_path = question_folder / "report.md"
    report_path.write_text(report)
    return report_path


def _generate_evaluation_readme(
    scores_dir: Path,
    results: list[EvaluationResult],
    model: str,
    monitor_model: str,
    timestamp: str,
) -> Path:
    """
    Generate README.md with evaluation summary.

    Args:
        scores_dir: The scores/<timestamp>_agent-*_monitor-* folder
        results: List of EvaluationResult objects
        model: Agent model name
        monitor_model: Monitor model name
        timestamp: Evaluation timestamp string

    Returns:
        Path to the generated README.md
    """
    # Calculate totals
    total_bot_score = sum(r.bot_score or 0 for r in results if r.bot_score is not None)
    total_community_score = sum(r.community_score or 0 for r in results if r.community_score is not None)
    total_diff = total_bot_score - total_community_score

    # Build summary table
    rows = []
    for r in results:
        status = "✅" if (r.bot_score or 0) > (r.community_score or 0) else "❌"
        diff = (r.bot_score or 0) - (r.community_score or 0)

        # Format tokens
        total_toks = r.monitor_input_tokens + r.monitor_output_tokens
        if total_toks > 1000:
            toks_str = f"{total_toks/1000:.1f}k"
        else:
            toks_str = str(total_toks)

        # Pre-format scores (can't use conditionals with format specifiers in f-strings)
        bot_score_str = f"{r.bot_score:.1f}" if r.bot_score is not None else "N/A"
        cp_score_str = f"{r.community_score:.1f}" if r.community_score is not None else "N/A"
        diff_str = f"{diff:+.1f}"

        rows.append(
            f"| [{r.question_id}](q{r.question_id}_{r.question_type}/) | {r.question_type[:3]} | "
            f"{bot_score_str} | {cp_score_str} | {diff_str} | {r.iteration_count} | {toks_str} | "
            f"{r.forecast_time_seconds:.0f}s | {status} |"
        )

    readme = f"""# Evaluation Run: {timestamp}

**Agent Model:** {model}
**Monitor Model:** {monitor_model}
**Questions:** {len(results)}
**Total Score Diff:** {total_diff:+.1f} vs community

## Summary
| Q# | Type | Bot | CP | Diff | Iters | Tokens | Time | Status |
|----|------|-----|-----|------|-------|--------|------|--------|
{chr(10).join(rows)}

## Replay from Checkpoint
```bash
python replay_checkpoint.py \\
    --checkpoint-dir research/questions/<slug>/checkpoints/iter_1 \\
    --prompt-variant adversarial
```

## Charts
- [Bar Comparison](bar_comparison.png)
- [Aggregate Progression](aggregate_progression.png)
"""
    readme_path = scores_dir / "README.md"
    readme_path.write_text(readme)
    return readme_path


# =============================================================================
# Evaluation Loop
# =============================================================================

async def evaluate_single_question(
    question: MetaculusQuestion,
    agent: ForecasterAgent,
    question_num: int,
    total: int,
    log_dir: Optional[Path] = None,
) -> EvaluationResult:
    """
    Evaluate forecaster on a single resolved question.

    Args:
        question: The MetaculusQuestion to evaluate
        agent: ForecasterAgent instance
        question_num: Question number for display (1-indexed)
        total: Total number of questions being evaluated
        log_dir: Optional directory to save per-question log files

    Returns:
        EvaluationResult with scores and metadata
    """
    import time
    from contextlib import redirect_stdout
    start_time = time.time()

    qtype = get_question_type(question)
    qtext = question.question_text[:50] if question.question_text else "Unknown"
    question_id = question.id_of_question or 0

    # Set up per-question logging if log_dir is provided
    question_log_buffer = io.StringIO() if log_dir else None

    def log_print(*args, **kwargs):
        """Print to both console and question log buffer."""
        text = " ".join(str(a) for a in args)
        print(text, **kwargs)
        if question_log_buffer:
            question_log_buffer.write(text + "\n")

    # Log header with timestamp and question metadata
    if question_log_buffer:
        question_log_buffer.write("=" * 80 + "\n")
        question_log_buffer.write(f"EVALUATION LOG - Question {question_id}\n")
        question_log_buffer.write(f"Timestamp: {datetime.now().isoformat()}\n")
        question_log_buffer.write("=" * 80 + "\n\n")
        question_log_buffer.write(f"Question: {question.question_text}\n")
        question_log_buffer.write(f"URL: {question.page_url}\n")
        question_log_buffer.write(f"Type: {qtype}\n")
        question_log_buffer.write(f"Resolution: {question.resolution_string}\n")
        question_log_buffer.write("\n" + "-" * 80 + "\n\n")

    log_print(f"\n[{question_num}/{total}] Evaluating [{qtype}] {qtext}...")
    log_print(f"  URL: {question.page_url}")
    log_print(f"  Resolution: {question.resolution_string}")

    # Get community prediction and score based on question type
    if isinstance(question, BinaryQuestion):
        cp = question.community_prediction_at_access_time
        if question.close_time:
            try:
                cp_at_close = question.get_cp_at_time(question.close_time)
                if cp_at_close is not None:
                    cp = cp_at_close
            except (KeyError, TypeError):
                pass
        log_print(f"  Community Prediction: {cp:.1%}" if cp else "  Community Prediction: N/A")
    elif isinstance(question, MultipleChoiceQuestion):
        cp = get_mc_community_prediction(question)
        if cp:
            top_opt = max(cp, key=cp.get)
            log_print(f"  Community Prediction: {top_opt} ({cp[top_opt]:.1%})")
        else:
            log_print(f"  Community Prediction: N/A")
    elif isinstance(question, NumericQuestion):
        # For numeric, get median from CDF
        cdf = get_numeric_community_cdf(question)
        if cdf:
            # Find median (value at 50% cumulative probability)
            for val, cum_prob in cdf:
                if cum_prob >= 0.5:
                    cp = val
                    break
            else:
                cp = cdf[len(cdf)//2][0] if cdf else None
            log_print(f"  Community Prediction: {cp:.2f}" if cp else "  Community Prediction: N/A")
        else:
            cp = None
            log_print(f"  Community Prediction: N/A")
    else:
        cp = None
        log_print(f"  Community Prediction: N/A")

    community_score = score_community_prediction(question)
    log_print(f"  Community Score: {community_score:.2f}" if community_score else "  Community Score: N/A")

    # Run forecaster
    agent_output_dir = None
    try:
        log_print(f"  Running forecaster...")

        # Capture agent stdout to buffer for per-question logging
        agent_stdout_buffer = io.StringIO()
        original_stdout = None
        if question_log_buffer:
            # Use a tee to capture agent output while still printing to console
            class TeeWriter:
                def __init__(self, *writers):
                    self.writers = writers
                def write(self, text):
                    for w in self.writers:
                        w.write(text)
                def flush(self):
                    for w in self.writers:
                        w.flush()

            original_stdout = sys.stdout
            sys.stdout = TeeWriter(original_stdout, agent_stdout_buffer)

        try:
            result = await agent.run(question, use_date_cutoff=True)  # Backtest mode
        finally:
            if original_stdout is not None:
                sys.stdout = original_stdout
                # Append captured agent output to question log
                question_log_buffer.write("\n--- AGENT OUTPUT ---\n")
                question_log_buffer.write(agent_stdout_buffer.getvalue())
                question_log_buffer.write("--- END AGENT OUTPUT ---\n\n")

        bot_prediction = result.probability
        # Get submission metadata for numeric/MC scoring (contains percentiles/options)
        submission_metadata = result.metadata.get("submission", {}) if result.metadata else {}
        bot_score = score_bot_prediction(question, bot_prediction, submission_metadata)

        # Get agent's output directory for linking in per-question log
        agent_output_dir = result.metadata.get("output_dir") if result.metadata else None

        # Copy conversation logs and checkpoints to scores folder if log_dir is set
        if log_dir and agent_output_dir:
            _copy_agent_artifacts_to_scores(
                agent_output_dir=Path(agent_output_dir),
                scores_dir=log_dir,
                question_id=question_id,
                qtype=qtype,
            )

        # Extract monitor iteration data
        iteration_count = result.metadata.get("iteration_count", 0) if result.metadata else 0
        iteration_history = result.metadata.get("iteration_history", []) if result.metadata else []
        submission_history = result.metadata.get("submission_history", []) if result.metadata else []

        # Extract LangSmith URL
        langsmith_url = result.metadata.get("langsmith_url") if result.metadata else None

        # Format bot prediction based on question type
        if qtype == "binary" and isinstance(bot_prediction, float):
            log_print(f"  Bot Prediction: {bot_prediction:.1%}")
        elif qtype == "numeric" and isinstance(bot_prediction, float):
            log_print(f"  Bot Prediction: {bot_prediction:.2f}")
        elif qtype == "multiple_choice" and isinstance(bot_prediction, dict):
            top_opt = max(bot_prediction, key=bot_prediction.get)
            log_print(f"  Bot Prediction: {top_opt} ({bot_prediction[top_opt]:.1%})")
        else:
            log_print(f"  Bot Prediction: {bot_prediction}")
        log_print(f"  Bot Score: {bot_score:.2f}" if bot_score else "  Bot Score: N/A")

        if bot_score is not None and community_score is not None:
            diff = bot_score - community_score
            log_print(f"  Score Difference (Bot - CP): {diff:+.2f}")

        # Time and iterations
        elapsed = result.metadata.get('elapsed_seconds', 0) if result else 0
        iterations = result.metadata.get('iteration_count', 0) if result else 0
        log_print(f"  Time: {elapsed:.1f}s ({iterations} iterations)")

        # Token usage (monitor critique calls only)
        input_toks = result.metadata.get('monitor_input_tokens', 0) if result else 0
        output_toks = result.metadata.get('monitor_output_tokens', 0) if result else 0
        if input_toks or output_toks:
            log_print(f"  Monitor Tokens: {input_toks:,} in / {output_toks:,} out")

        # Get correct resolution based on question type
        if isinstance(question, BinaryQuestion):
            resolution = question.binary_resolution
        elif isinstance(question, MultipleChoiceQuestion):
            resolution = question.mc_resolution
        elif isinstance(question, NumericQuestion):
            resolution = getattr(question, 'numeric_resolution', None) or question.typed_resolution
        else:
            resolution = question.typed_resolution

        # Log summary info
        if langsmith_url:
            log_print(f"  LangSmith: {langsmith_url}")
        if agent_output_dir:
            log_print(f"  Agent Output: {agent_output_dir}")

        # Save per-question log file
        if log_dir and question_log_buffer:
            # Add summary footer
            question_log_buffer.write("\n" + "=" * 80 + "\n")
            question_log_buffer.write("EVALUATION SUMMARY\n")
            question_log_buffer.write("=" * 80 + "\n")
            question_log_buffer.write(f"Question ID: {question_id}\n")
            question_log_buffer.write(f"Question Type: {qtype}\n")
            question_log_buffer.write(f"Resolution: {question.resolution_string}\n")
            question_log_buffer.write(f"Bot Prediction: {bot_prediction}\n")
            question_log_buffer.write(f"Bot Score: {bot_score}\n")
            question_log_buffer.write(f"Community Score: {community_score}\n")
            if bot_score is not None and community_score is not None:
                question_log_buffer.write(f"Score Difference: {bot_score - community_score:+.2f}\n")
            question_log_buffer.write(f"Iterations: {iteration_count}\n")
            if langsmith_url:
                question_log_buffer.write(f"LangSmith URL: {langsmith_url}\n")
            if agent_output_dir:
                question_log_buffer.write(f"Agent Output Dir: {agent_output_dir}\n")
            question_log_buffer.write(f"Elapsed Time: {time.time() - start_time:.1f}s\n")

            # Save log inside question folder (created by _copy_agent_artifacts_to_scores)
            question_folder = log_dir / f"q{question_id}_{qtype}"
            question_folder.mkdir(parents=True, exist_ok=True)
            log_path = question_folder / "log.txt"
            log_path.write_text(question_log_buffer.getvalue())
            log_file_str = str(log_path)
        else:
            log_file_str = None

        # Extract token usage from result metadata
        monitor_in_toks = result.metadata.get('monitor_input_tokens', 0) if result else 0
        monitor_out_toks = result.metadata.get('monitor_output_tokens', 0) if result else 0

        # Extract critique logs for report generation
        critique_logs = result.metadata.get('critique_logs', []) if result.metadata else []

        # Build the EvaluationResult first (needed for report generation)
        eval_result = EvaluationResult(
            question_id=question.id_of_question or 0,
            question_url=question.page_url or "",
            question_type=qtype,
            question_text=question.question_text,
            bot_prediction=bot_prediction,
            bot_score=bot_score,
            community_prediction=cp,
            community_score=community_score,
            resolution=resolution,
            resolution_string=question.resolution_string or "",
            forecast_time_seconds=time.time() - start_time,
            submission_metadata=submission_metadata,
            iteration_count=iteration_count,
            iteration_history=iteration_history,
            submission_history=submission_history,
            monitor_input_tokens=monitor_in_toks,
            monitor_output_tokens=monitor_out_toks,
            log_file_path=log_file_str,
            langsmith_url=langsmith_url,
        )

        # Generate question report with links and monitor iteration table
        if log_dir:
            try:
                report_path = _generate_question_report(
                    scores_dir=log_dir,
                    question_id=question_id,
                    qtype=qtype,
                    question_text=question.question_text,
                    resolution_string=question.resolution_string or "",
                    result=eval_result,
                    agent_output_dir=agent_output_dir,
                    critique_logs=critique_logs,
                    langsmith_url=langsmith_url,
                )
                log_print(f"  📄 Generated report: {report_path}")
            except Exception as e:
                log_print(f"  Warning: Failed to generate question report: {e}")

        return eval_result

    except Exception as e:
        log_print(f"  ERROR: {e}")
        import traceback
        log_print(f"  Traceback: {traceback.format_exc()}")

        # Get correct resolution based on question type
        if isinstance(question, BinaryQuestion):
            resolution = question.binary_resolution
        elif isinstance(question, MultipleChoiceQuestion):
            resolution = question.mc_resolution
        elif isinstance(question, NumericQuestion):
            resolution = getattr(question, 'numeric_resolution', None) or question.typed_resolution
        else:
            resolution = question.typed_resolution

        # Save per-question log file even on error
        if log_dir and question_log_buffer:
            question_folder = log_dir / f"q{question_id}_{qtype}"
            question_folder.mkdir(parents=True, exist_ok=True)
            log_path = question_folder / "ERROR_log.txt"
            log_path.write_text(question_log_buffer.getvalue())

        return EvaluationResult(
            question_id=question.id_of_question or 0,
            question_url=question.page_url or "",
            question_type=qtype,
            question_text=question.question_text,
            bot_prediction=None,
            bot_score=None,
            community_prediction=cp,
            community_score=community_score,
            resolution=resolution,
            resolution_string=question.resolution_string or "",
            forecast_time_seconds=time.time() - start_time,
            error=str(e),
        )


async def run_evaluation(
    model: str = "opus",
    num_questions: int = 10,
    tournament: str = "minibench-2025-11-24",
    monitor_model: str = "openrouter/openai/gpt-oss-120b",
    log_dir: Optional[Path] = None,
    max_turns: Optional[int] = None,
    search_mode: str = "websearch",
    checkpoint_enabled: bool = False,
    checkpoint_to_db: bool = False,
    max_monitor_retries: int = 5,
) -> EvaluationResults:
    """
    Run full evaluation with scoring comparison.

    Uses stratified random sampling to ensure at least 1 question of each type
    (binary, multiple_choice, numeric) is included.

    Historical backtesting uses use_date_cutoff=True which:
    - Sets search date cutoff to question's published_time
    - AskNews API filters results to before that date
    - Ensures bot doesn't see future information

    Args:
        model: Model to use ("haiku", "sonnet", "opus")
        num_questions: Number of questions to evaluate
        tournament: Tournament slug to fetch resolved questions from
        monitor_model: Model for reasoning monitor
        log_dir: Optional directory to save per-question log files
        max_turns: Maximum conversation turns before forcing submission
        search_mode: Search tool mode - "websearch" (default) or "mcp"
        checkpoint_enabled: Enable session checkpointing at each monitor iteration
        checkpoint_to_db: Also save checkpoints to database
        max_monitor_retries: Maximum monitor iterations before auto-approving (default: 5)

    Returns:
        EvaluationResults with scores and comparison
    """
    import time
    start_time = time.time()

    print("=" * 70)
    print("METACULUS FORECASTER EVALUATION")
    print("=" * 70)
    print(f"Model: {model}")
    print(f"Tournament: {tournament}")
    print(f"Questions: {num_questions}")
    if log_dir:
        print(f"Per-question logs: {log_dir}")
    print()

    # Fetch evaluation questions (hardcoded list for reproducibility)
    questions = await get_evaluation_questions(
        num_questions=num_questions,
    )

    if not questions:
        print("No questions found!")
        return EvaluationResults(
            tournament=tournament,
            model=model,
            num_questions=0,
        )

    print(f"\nEvaluating {len(questions)} questions in parallel...")

    # Create tasks for parallel evaluation
    async def evaluate_with_index(idx: int, question: MetaculusQuestion) -> EvaluationResult:
        agent = ForecasterAgent(
            model=model,
            monitor_model=monitor_model,
            max_turns=max_turns,
            checkpoint_enabled=checkpoint_enabled,
            checkpoint_to_db=checkpoint_to_db,
            monitor_max_iterations=max_monitor_retries,
        )
        return await evaluate_single_question(question, agent, idx, len(questions), log_dir=log_dir)

    # Run all evaluations in parallel
    tasks = [
        evaluate_with_index(i, q)
        for i, q in enumerate(questions, 1)
    ]
    results = await asyncio.gather(*tasks)

    total_time = time.time() - start_time

    # Create aggregated results
    eval_results = EvaluationResults(
        tournament=tournament,
        model=model,
        num_questions=len(questions),
        results=results,
        total_time_seconds=total_time,
    )

    # Generate evaluation README with summary table
    if log_dir:
        try:
            # Extract timestamp from log_dir name (e.g., "2025-12-11_10-41-59_agent-haiku_monitor-opus")
            timestamp = log_dir.name.split("_agent-")[0] if "_agent-" in log_dir.name else datetime.now().strftime("%Y-%m-%d %H:%M")
            readme_path = _generate_evaluation_readme(
                scores_dir=log_dir,
                results=results,
                model=model,
                monitor_model=monitor_model,
                timestamp=timestamp,
            )
            print(f"\n📋 Generated evaluation README: {readme_path}")
        except Exception as e:
            print(f"\nWarning: Failed to generate evaluation README: {e}")

    return eval_results


# =============================================================================
# Iteration Score Calculation
# =============================================================================

def calculate_iteration_scores(
    submission_history: list[dict],
    resolution: Any,
    question_type: str,
    lower_bound: float = 0,
    upper_bound: float = 100,
) -> list[float]:
    """
    Calculate scores at each iteration using the submission history.

    Args:
        submission_history: List of submission dicts from each iteration
        resolution: The question's resolution value
        question_type: "binary", "numeric", "discrete", or "multiple_choice"
        lower_bound: Lower bound for numeric questions (default: 0)
        upper_bound: Upper bound for numeric questions (default: 100)

    Returns:
        List of scores for each iteration
    """
    scores = []

    for submission in submission_history:
        try:
            # Parse JSON strings if stored as strings (common in saved history files)
            options = submission.get("options")
            if isinstance(options, str):
                try:
                    options = json.loads(options)
                except json.JSONDecodeError:
                    options = None

            percentiles = submission.get("percentiles")
            if isinstance(percentiles, str):
                try:
                    percentiles = json.loads(percentiles)
                except json.JSONDecodeError:
                    percentiles = None

            if question_type == "binary":
                prob = submission.get("probability")
                if prob is not None and isinstance(prob, (int, float)):
                    # Binary question: resolution is True/False
                    resolved_yes = bool(resolution)
                    score = binary_baseline_score(clamp_prediction(prob), resolved_yes)
                    scores.append(score)
                else:
                    scores.append(None)

            elif question_type in ["numeric", "discrete"]:
                # Use already-parsed percentiles from above
                if percentiles and isinstance(percentiles, dict):
                    # Convert percentiles to CDF and calculate score
                    # For now, use a simplified approach with just the point estimate
                    # Full CDF-based scoring would require more complex conversion
                    median = percentiles.get("50") or percentiles.get(50)
                    if median is not None and resolution is not None:
                        # Approximate score using distance from resolution
                        # This is a simplified version - full scoring needs CDF
                        range_size = upper_bound - lower_bound if upper_bound > lower_bound else 1

                        # Simple approximation: score based on relative distance
                        distance = abs(float(median) - float(resolution))
                        normalized_distance = distance / range_size
                        # Map to score: 0 distance = ~80, max distance = ~-100
                        approx_score = 80 - (normalized_distance * 180)
                        scores.append(approx_score)
                    else:
                        scores.append(None)
                else:
                    scores.append(None)

            elif question_type == "multiple_choice":
                # Use already-parsed options from above
                if options and isinstance(options, dict):
                    resolved_option = str(resolution) if resolution else None
                    if resolved_option:
                        # Try exact match first
                        if resolved_option in options:
                            score = multiple_choice_baseline_score(options, resolved_option)
                            scores.append(score)
                        else:
                            # Try case-insensitive match
                            matched_key = None
                            resolved_lower = resolved_option.lower()
                            for key in options:
                                if str(key).lower() == resolved_lower:
                                    matched_key = key
                                    break
                            if matched_key:
                                score = multiple_choice_baseline_score(options, matched_key)
                                scores.append(score)
                            else:
                                scores.append(None)
                    else:
                        scores.append(None)
                else:
                    scores.append(None)
            else:
                scores.append(None)

        except Exception:
            scores.append(None)

    return scores


# =============================================================================
# Graphing
# =============================================================================

def plot_iteration_progression(
    result: EvaluationResult,
    output_dir: Path,
    community_score: Optional[float] = None,
) -> bool:
    """
    Generate line chart showing score progression across iterations for a single question.

    Args:
        result: EvaluationResult with iteration data
        output_dir: Directory to save the chart
        community_score: Optional community score to show as horizontal line

    Returns:
        True if chart was generated, False otherwise
    """
    if not HAS_MATPLOTLIB:
        return False

    if not result.submission_history:
        return False

    # Calculate scores at each iteration using resolution from result
    scores = calculate_iteration_scores(
        result.submission_history,
        result.resolution,
        result.question_type,
    )

    if not scores or all(s is None for s in scores):
        return False

    # Filter out None values for plotting
    iterations = [i for i, s in enumerate(scores) if s is not None]
    valid_scores = [s for s in scores if s is not None]

    if not valid_scores:
        return False

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot iteration scores
    ax.plot(iterations, valid_scores, marker='o', linewidth=2, markersize=8,
            color='steelblue', label='Bot Score')

    # Add community score as horizontal line
    if community_score is not None:
        ax.axhline(y=community_score, color='coral', linestyle='--',
                   linewidth=2, label=f'Community: {community_score:.1f}')

    # Add zero line (random baseline)
    ax.axhline(y=0, color='gray', linestyle=':', linewidth=1, alpha=0.5)

    # Labels and title
    ax.set_xlabel('Iteration', fontsize=11)
    ax.set_ylabel('Baseline Score', fontsize=11)

    title = result.question_text[:60] + "..." if len(result.question_text) > 60 else result.question_text
    ax.set_title(f'Score Progression\n{title}', fontsize=11, fontweight='bold')

    # Set x-axis to show only integers
    ax.set_xticks(iterations)

    # Legend
    ax.legend(loc='best')

    # Add value labels on points
    for i, (x, y) in enumerate(zip(iterations, valid_scores)):
        ax.annotate(
            f'{y:.0f}',
            xy=(x, y),
            xytext=(0, 10),
            textcoords="offset points",
            ha='center', va='bottom',
            fontsize=9, color='steelblue'
        )

    # Grid
    ax.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save inside question folder
    question_folder = output_dir / f"q{result.question_id}_{result.question_type}"
    question_folder.mkdir(parents=True, exist_ok=True)
    output_path = question_folder / "progression.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return True


def plot_aggregate_progression(
    results: EvaluationResults,
    output_dir: Path,
) -> bool:
    """
    Generate aggregate chart showing score progression across all questions.

    Args:
        results: EvaluationResults with all question results
        output_dir: Directory to save the chart

    Returns:
        True if chart was generated, False otherwise
    """
    if not HAS_MATPLOTLIB:
        return False

    # Collect all iteration scores
    all_scores = []
    labels = []

    for r in results.results:
        if not r.submission_history or r.error:
            continue

        # Use resolution directly from EvaluationResult
        scores = calculate_iteration_scores(
            r.submission_history,
            r.resolution,
            r.question_type,
        )

        if scores and any(s is not None for s in scores):
            all_scores.append(scores)
            labels.append(f"Q{r.question_id} ({r.question_type[:3].upper()})")

    if not all_scores:
        return False

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))

    # Plot each question's progression
    colors = plt.cm.tab10(np.linspace(0, 1, len(all_scores)))

    for scores, label, color in zip(all_scores, labels, colors):
        iterations = [i for i, s in enumerate(scores) if s is not None]
        valid_scores = [s for s in scores if s is not None]
        if valid_scores:
            ax.plot(iterations, valid_scores, marker='o', linewidth=2, markersize=6,
                    color=color, label=label, alpha=0.8)

    # Calculate and plot average score at each iteration (running average)
    # For questions that stopped early, carry forward their last known score
    if all_scores:
        max_iterations = max(len(scores) for scores in all_scores)
        avg_scores = []
        for i in range(max_iterations):
            scores_at_i = []
            for scores in all_scores:
                if i < len(scores) and scores[i] is not None:
                    # Use score at this iteration
                    scores_at_i.append(scores[i])
                else:
                    # Carry forward last known score for questions that stopped early
                    last_valid = None
                    for j in range(min(i, len(scores)) - 1, -1, -1):
                        if scores[j] is not None:
                            last_valid = scores[j]
                            break
                    if last_valid is not None:
                        scores_at_i.append(last_valid)
            if scores_at_i:
                avg_scores.append(sum(scores_at_i) / len(scores_at_i))
            else:
                avg_scores.append(None)

        # Plot average line (bold, black)
        avg_iterations = [i for i, s in enumerate(avg_scores) if s is not None]
        avg_valid = [s for s in avg_scores if s is not None]
        if avg_valid:
            ax.plot(avg_iterations, avg_valid, marker='s', linewidth=3, markersize=8,
                    color='black', label=f'Average ({avg_valid[-1]:.1f})', zorder=10)

    # Add zero line
    ax.axhline(y=0, color='gray', linestyle=':', linewidth=1, alpha=0.5, label='Random baseline')

    # Add community average if available
    if results.community_avg_score is not None:
        ax.axhline(y=results.community_avg_score, color='coral', linestyle='--',
                   linewidth=2, label=f'Community Avg: {results.community_avg_score:.1f}')

    # Add bot average as horizontal line
    if results.bot_avg_score is not None:
        ax.axhline(y=results.bot_avg_score, color='steelblue', linestyle='--',
                   linewidth=2, label=f'Bot Final Avg: {results.bot_avg_score:.1f}')

    # Labels and title
    ax.set_xlabel('Iteration', fontsize=11)
    ax.set_ylabel('Baseline Score', fontsize=11)
    ax.set_title(f'Score Progression Across All Questions\n({results.model} on {results.tournament})',
                 fontsize=12, fontweight='bold')

    # Legend
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=9)

    # Grid
    ax.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save
    output_path = output_dir / "aggregate_progression.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return True


def plot_score_comparison(
    results: EvaluationResults,
    output_path: str = "evaluation_scores.png"
) -> bool:
    """
    Generate bar chart comparing bot vs community scores for each question.

    Args:
        results: EvaluationResults containing individual question results
        output_path: Path to save the graph image

    Returns:
        True if graph was saved successfully, False otherwise
    """
    if not HAS_MATPLOTLIB:
        print("Warning: matplotlib not installed. Cannot generate graph.")
        print("Install with: pip install matplotlib")
        return False

    # Collect questions with both bot and community scores
    questions = []
    bot_scores = []
    community_scores = []
    question_types = []

    for i, r in enumerate(results.results):
        if r.bot_score is not None and r.community_score is not None:
            questions.append(i + 1)
            bot_scores.append(r.bot_score)
            community_scores.append(r.community_score)
            question_types.append(r.question_type)

    if not questions:
        print("Warning: No questions have both bot and community scores. Cannot generate graph.")
        return False

    # Color mapping for question types
    type_colors = {
        "binary": "#4e79a7",        # Blue
        "multiple_choice": "#59a14f",  # Green
        "numeric": "#f28e2b",       # Orange
        "discrete": "#e15759",      # Red
    }

    # Create figure
    fig, ax = plt.subplots(figsize=(max(10, len(questions) * 0.8), 6))

    # Bar positions
    x = np.arange(len(questions))
    width = 0.35

    # Plot bars
    bot_bars = ax.bar(
        x - width/2, bot_scores, width,
        label='Bot', color='steelblue', edgecolor='black', linewidth=0.5
    )
    community_bars = ax.bar(
        x + width/2, community_scores, width,
        label='Community', color='coral', edgecolor='black', linewidth=0.5
    )

    # Note: Random baseline (0) removed per user request - community score serves as baseline

    # Labels and title
    ax.set_xlabel('Question #', fontsize=11)
    ax.set_ylabel('Baseline Score', fontsize=11)
    ax.set_title(
        f'Bot vs Community Scores\n({results.model} on {results.tournament})',
        fontsize=12, fontweight='bold'
    )

    # X-axis ticks
    ax.set_xticks(x)
    ax.set_xticklabels([f'{q}\n({qt[:3].upper()})' for q, qt in zip(questions, question_types)], fontsize=9)

    # Legend
    ax.legend(loc='upper right')

    # Add value labels on bars
    for bar in bot_bars:
        height = bar.get_height()
        ax.annotate(
            f'{height:.0f}',
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3 if height >= 0 else -10),
            textcoords="offset points",
            ha='center', va='bottom' if height >= 0 else 'top',
            fontsize=8, color='steelblue'
        )

    for bar in community_bars:
        height = bar.get_height()
        ax.annotate(
            f'{height:.0f}',
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3 if height >= 0 else -10),
            textcoords="offset points",
            ha='center', va='bottom' if height >= 0 else 'top',
            fontsize=8, color='coral'
        )

    # Summary statistics box
    if results.bot_avg_score is not None and results.community_avg_score is not None:
        diff = results.bot_avg_score - results.community_avg_score
        diff_str = f"+{diff:.1f}" if diff >= 0 else f"{diff:.1f}"
        stats_text = (
            f"Bot Avg: {results.bot_avg_score:.1f}\n"
            f"CP Avg: {results.community_avg_score:.1f}\n"
            f"Diff: {diff_str}"
        )
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
        ax.text(
            0.02, 0.98, stats_text,
            transform=ax.transAxes, fontsize=9,
            verticalalignment='top', bbox=props
        )

    # Adjust layout
    plt.tight_layout()

    # Save
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Graph saved to: {output_path}")
    return True


# =============================================================================
# Legacy: Single URL forecast (no scoring)
# =============================================================================

async def run_single_forecast(url: str, model: str, client: MetaculusClient, monitor_model: str = "openrouter/openai/gpt-oss-120b", max_turns: Optional[int] = None, search_mode: str = "websearch"):
    """Run a single forecast on a specific URL (legacy mode, no scoring)."""
    print("=" * 60)
    print("FETCHING QUESTION")
    print("=" * 60)
    print(f"URL: {url}")

    try:
        question = client.get_question_by_url(url)
    except Exception as e:
        print(f"Error fetching question: {e}")
        return None

    print(f"Question: {question.question_text}")
    print(f"Type: {type(question).__name__}")
    if isinstance(question, BinaryQuestion) and question.community_prediction_at_access_time:
        print(f"Community Prediction: {question.community_prediction_at_access_time:.1%}")
    if question.published_time:
        print(f"Published: {question.published_time.strftime('%Y-%m-%d')}")
    print()

    print("=" * 60)
    print("STARTING FORECASTER AGENT")
    print("=" * 60)
    print()

    agent = ForecasterAgent(model=model, monitor_model=monitor_model, max_turns=max_turns)
    result = await agent.run(question)

    print()
    print("=" * 60)
    print("FORECAST RESULT")
    print("=" * 60)
    print(f"Probability: {result.probability:.1%}")
    print(f"Reasoning: {result.reasoning}")
    print(f"Output Dir: {result.metadata.get('output_dir')}")
    if result.metadata.get('date_cutoff'):
        print(f"Date Cutoff: {result.metadata.get('date_cutoff')}")
    print()

    return result


# =============================================================================
# Main
# =============================================================================

async def main():
    parser = argparse.ArgumentParser(
        description="Evaluate the Metaculus Forecaster against community predictions"
    )
    parser.add_argument(
        "--url",
        help="Specific Metaculus question URL to test (legacy mode, no scoring)"
    )
    parser.add_argument(
        "-n", "--num-questions",
        type=int,
        default=10,
        help="Number of questions to evaluate (default: 10)"
    )
    parser.add_argument(
        "--model",
        default="opus",
        help="Model to use: opus, sonnet, haiku, or any OpenRouter model (e.g., openrouter/openai/gpt-oss-120b)"
    )
    parser.add_argument(
        "--tournament",
        default="minibench-2025-11-24",
        help="Tournament slug to fetch questions from (default: minibench-2025-11-24)"
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Generate score charts to scores/<timestamp>/ folder"
    )
    parser.add_argument(
        "--monitor",
        default="claude-opus-4-5",
        help="Model for reasoning monitor (default: claude-opus-4-5)"
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=None,
        help="Maximum conversation turns before forcing submission (optional, for testing)"
    )
    parser.add_argument(
        "--search-mode",
        choices=["mcp", "websearch"],
        default="websearch",
        help="Search tool mode: 'websearch' (default, uses built-in WebSearch tool) or 'mcp' (uses AskNews/Perplexity/Exa MCP tools)"
    )
    parser.add_argument(
        "--checkpoint",
        action="store_true",
        help="Enable session checkpointing at each monitor iteration (saves to local files)"
    )
    parser.add_argument(
        "--checkpoint-db",
        action="store_true",
        help="Also save checkpoints to database for cross-machine access (implies --checkpoint)"
    )
    parser.add_argument(
        "--max-monitor-retries",
        type=int,
        default=5,
        help="Maximum monitor critique iterations before auto-approving (default: 5)"
    )
    args = parser.parse_args()

    # Auto-detect OpenRouter models and start proxy if needed
    proxy_port = None
    model_for_agent = args.model
    is_openrouter = args.model.startswith("openrouter/")

    if is_openrouter:
        import os
        from src.proxy import start_proxy_server, reset_usage_stats
        proxy_port = start_proxy_server(model=args.model)
        os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{proxy_port}"
        reset_usage_stats()  # Reset stats for clean tracking
        print(f"Using OpenRouter model: {args.model}")
        print()
        # ForecasterAgent still needs a valid Claude model name for SDK init
        # but the proxy will intercept and use the OpenRouter model
        model_for_agent = "sonnet"

    if args.url:
        # Legacy mode: run single URL without scoring
        client = MetaculusClient()
        await run_single_forecast(args.url, model_for_agent, client, args.monitor, max_turns=args.max_turns, search_mode=args.search_mode)
        # Stop proxy server if it was started
        if proxy_port:
            from src.proxy import stop_proxy_server, get_usage_stats
            usage = get_usage_stats()
            print("-" * 60)
            print("USAGE STATS")
            print("-" * 60)
            print(f"Model: {args.model}")
            print(f"Requests: {usage['request_count']}")
            print(f"Tokens: {usage['input_tokens']:,} in / {usage['output_tokens']:,} out ({usage['total_tokens']:,} total)")
            print()
            stop_proxy_server()
        return 0

    # Create output folder and start logging BEFORE evaluation (so we capture all output)
    output_dir = None
    tee_logger = None
    if args.graph:
        # Sanitize model names for folder (replace / with _)
        agent_model_safe = args.model.replace("/", "_")
        monitor_model_safe = args.monitor.replace("/", "_")
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_dir = Path("scores") / "forecaster" / f"{timestamp}_agent-{agent_model_safe}_monitor-{monitor_model_safe}"
        output_dir.mkdir(parents=True, exist_ok=True)
        # Start capturing all stdout to file
        tee_logger = TeeLogger(output_dir / "evaluation_log.txt")
        tee_logger.start()
        print(f"Logging output to: {output_dir / 'evaluation_log.txt'}")

    # Determine checkpoint settings (--checkpoint-db implies --checkpoint)
    checkpoint_enabled = args.checkpoint or args.checkpoint_db
    checkpoint_to_db = args.checkpoint_db

    try:
        # Evaluation mode: fetch resolved questions and compare scores
        eval_results = await run_evaluation(
            model=model_for_agent,
            num_questions=args.num_questions,
            tournament=args.tournament,
            monitor_model=args.monitor,
            log_dir=output_dir,  # Save per-question logs if graphing is enabled
            max_turns=args.max_turns,
            search_mode=args.search_mode,
            checkpoint_enabled=checkpoint_enabled,
            checkpoint_to_db=checkpoint_to_db,
            max_monitor_retries=args.max_monitor_retries,
        )

        eval_results.print_summary()

        # Generate graphs if requested
        if args.graph and output_dir:
            print(f"\nSaving charts to: {output_dir}")

            # Debug: show iteration data
            for r in eval_results.results:
                print(f"DEBUG Q{r.question_id}: iteration_count={r.iteration_count}, history_len={len(r.submission_history)}")
                if r.submission_history:
                    print(f"  First submission keys: {list(r.submission_history[0].keys())[:5]}")

            # Generate per-question iteration progression charts
            charts_generated = 0
            for r in eval_results.results:
                if r.submission_history and not r.error:
                    success = plot_iteration_progression(
                        result=r,
                        output_dir=output_dir,
                        community_score=r.community_score,
                    )
                    if success:
                        charts_generated += 1
                    else:
                        print(f"  Warning: Could not generate chart for Q{r.question_id} ({r.question_type})")
                        print(f"    resolution={r.resolution}, submission_history_len={len(r.submission_history) if r.submission_history else 0}")

            print(f"Generated {charts_generated} individual progression charts")

            # Generate aggregate progression chart
            plot_aggregate_progression(eval_results, output_dir)

            # Generate bar comparison chart
            bar_chart_path = output_dir / "bar_comparison.png"
            plot_score_comparison(eval_results, str(bar_chart_path))

            print(f"All charts saved to: {output_dir}")

        # Display usage stats and stop proxy server if it was started
        if proxy_port:
            from src.proxy import stop_proxy_server, get_usage_stats
            usage = get_usage_stats()
            print("-" * 60)
            print("TOTAL USAGE STATS")
            print("-" * 60)
            print(f"Model: {args.model}")
            print(f"Requests: {usage['request_count']}")
            print(f"Tokens: {usage['input_tokens']:,} in / {usage['output_tokens']:,} out ({usage['total_tokens']:,} total)")
            print()
            stop_proxy_server()

    finally:
        # Stop the tee logger
        if tee_logger:
            tee_logger.stop()
            print(f"Full log saved to: {output_dir / 'evaluation_log.txt'}")

    # Return non-zero if there were errors
    return 1 if eval_results.num_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
