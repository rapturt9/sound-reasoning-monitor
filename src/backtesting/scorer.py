"""
Actual score computation based on resolution outcomes.

Unlike forecasting-tools' expected_baseline_score (which uses community prediction
as a proxy for truth), these functions compute the ACTUAL score using real
resolution outcomes.

Scoring formulas follow Metaculus baseline score:
https://www.metaculus.com/help/scores-faq/#baseline-score

Key rules from Metaculus:
- Predictions are restricted to 0.1% - 99.9% (0.001 - 0.999)
- Baseline score = 100 * (log2(p) + 1) for the probability of the correct outcome
- Best possible score: +99.9 (at 99.9% for correct outcome)
- Worst possible score: -897 (at 0.1% for correct outcome)
- Random prediction (50%): 0
"""

import numpy as np
from typing import Union, Dict, Any
from enum import Enum


# Metaculus prediction limits
METACULUS_MIN_PROBABILITY = 0.001  # 0.1%
METACULUS_MAX_PROBABILITY = 0.999  # 99.9%


class ResolutionOutcome(Enum):
    """Possible resolution outcomes."""
    YES = "yes"
    NO = "no"
    ANNULLED = "annulled"
    AMBIGUOUS = "ambiguous"


def clamp_prediction(prediction: float) -> float:
    """
    Clamp prediction to Metaculus valid range [0.001, 0.999].

    Args:
        prediction: Raw prediction probability

    Returns:
        Clamped prediction within valid range
    """
    return max(METACULUS_MIN_PROBABILITY, min(METACULUS_MAX_PROBABILITY, prediction))


def binary_baseline_score(
    prediction: float,
    resolved_yes: bool,
    clamp: bool = True
) -> float:
    """
    Compute actual baseline score for a binary question.

    Formula (from Metaculus FAQ):
        If resolved YES: score = 100 * (log2(p) + 1)
        If resolved NO:  score = 100 * (log2(1-p) + 1)

    Score ranges (with Metaculus limits 0.1% - 99.9%):
        - Best possible: +99.9 (predicting 99.9% on correct outcome)
        - Random (50%): 0
        - Worst possible: -897 (predicting 0.1% on correct outcome)

    Args:
        prediction: Predicted probability of YES (0 < p < 1)
        resolved_yes: True if question resolved YES, False if NO
        clamp: If True, clamp prediction to Metaculus valid range

    Returns:
        Baseline score (higher is better)

    Raises:
        ValueError: If prediction is outside valid range and clamp=False
    """
    if clamp:
        prediction = clamp_prediction(prediction)
    else:
        if prediction <= 0 or prediction >= 1:
            raise ValueError(f"Prediction must be in (0, 1), got {prediction}")

    if resolved_yes:
        return 100.0 * (np.log2(prediction) + 1.0)
    else:
        return 100.0 * (np.log2(1.0 - prediction) + 1.0)


def multiple_choice_baseline_score(
    predictions: Dict[str, float],
    resolved_option: str
) -> float:
    """
    Compute actual baseline score for a multiple choice question.

    From Metaculus FAQ:
    - Baseline is 1/N for all options (uniform gets score 0)
    - Perfect prediction (1.0) gets score +100

    Formula:
        score = (100 / log2(N)) * log2(N * p_correct)

    This ensures:
    - At uniform (1/N): score = 0
    - At perfect (1.0): score = +100

    Args:
        predictions: Dict mapping option names to predicted probabilities
        resolved_option: The option that resolved as correct

    Returns:
        Baseline score (higher is better)

    Raises:
        ValueError: If resolved_option not in predictions
    """
    if resolved_option not in predictions:
        raise ValueError(
            f"Resolved option '{resolved_option}' not in predictions: {list(predictions.keys())}"
        )

    p_correct = predictions[resolved_option]
    num_options = len(predictions)

    if p_correct <= 0:
        raise ValueError(f"Probability for correct option must be > 0, got {p_correct}")
    if p_correct > 1:
        raise ValueError(f"Probability for correct option must be <= 1, got {p_correct}")

    # Clamp to valid range
    p_correct = max(0.001, min(0.999, p_correct))

    # Scale factor so that uniform=0 and perfect=100
    scale = 100.0 / np.log2(num_options)

    # Score relative to uniform baseline (1/N)
    return scale * np.log2(num_options * p_correct)


def numeric_baseline_score(
    cdf_values: list[tuple[float, float]],
    resolved_value: float,
    lower_bound: float,
    upper_bound: float,
) -> float:
    """
    Compute actual baseline score for a CONTINUOUS numeric question from CDF values.

    Uses Metaculus continuous scoring formula:
        raw_log_score = ln(pdf(outcome))
        baseline_score = scale * (raw_log_score - uniform_log_score)

    Where uniform_log_score = ln(1/range) is the baseline for a uniform distribution.
    This ensures uniform distribution scores 0.

    Score ranges (from Metaculus FAQ):
        - Best possible: +183
        - Worst possible: -230
        - Uniform distribution: 0

    NOTE: For DISCRETE questions (integer counts), Metaculus uses PMF instead of PDF:
        - min_pmf = 0.01 / inbound_outcome_count
        - Score uses probability mass at the exact outcome
    This function does NOT handle discrete questions - they would need separate logic.

    Args:
        cdf_values: List of (value, cumulative_probability) pairs, sorted by value
        resolved_value: The actual resolved numeric value
        lower_bound: Question's lower bound
        upper_bound: Question's upper bound

    Returns:
        Baseline score (higher is better, 0 = uniform performance)
    """
    # Sort by value to ensure proper interpolation
    sorted_cdf = sorted(cdf_values, key=lambda x: x[0])
    values = [v[0] for v in sorted_cdf]
    probs = [v[1] for v in sorted_cdf]

    # Compute PDF via finite differences (derivative of CDF)
    range_size = upper_bound - lower_bound
    epsilon = range_size / 10000  # Smaller epsilon for better accuracy

    cdf_plus = np.interp(resolved_value + epsilon, values, probs)
    cdf_minus = np.interp(resolved_value - epsilon, values, probs)
    pdf_at_resolution = (cdf_plus - cdf_minus) / (2 * epsilon)

    # Metaculus adds uniform 0.01 distribution to all PDFs to prevent extreme scores
    # This means minimum PDF height is approximately 0.01 / range_size
    min_pdf = 0.01 / range_size
    pdf_at_resolution = max(pdf_at_resolution, min_pdf)

    # Uniform distribution PDF = 1 / range_size
    uniform_pdf = 1.0 / range_size

    # Baseline score: difference from uniform, scaled
    # Using natural log to match Metaculus formula
    raw_log_score = np.log(pdf_at_resolution)
    uniform_log_score = np.log(uniform_pdf)

    # Scale so that uniform = 0, and continuous scores roughly match binary scores
    # Empirically calibrated to match Metaculus API spot_baseline_score values
    # (Metaculus uses a proprietary scaling that differs from simple log2 conversion)
    scale_factor = 55.0
    baseline_score = scale_factor * (raw_log_score - uniform_log_score)

    return baseline_score


def numeric_baseline_score_from_distribution(
    distribution: Any,  # NumericDistribution from forecasting-tools
    resolved_value: float,
) -> float:
    """
    Compute actual baseline score using forecasting-tools NumericDistribution.

    This leverages the full CDF interpolation from forecasting-tools,
    which handles both linear and log-scaled questions correctly.

    Args:
        distribution: NumericDistribution from forecasting-tools
        resolved_value: The actual resolved numeric value

    Returns:
        Baseline score (higher is better)
    """
    # Get the full CDF (201 points for numeric, fewer for discrete)
    cdf_percentiles = distribution.get_cdf()

    # Convert to (value, probability) tuples
    cdf_values = [(p.value, p.percentile) for p in cdf_percentiles]

    return numeric_baseline_score(
        cdf_values,
        resolved_value,
        distribution.lower_bound,
        distribution.upper_bound,
    )


def compute_score(
    question_type: str,
    prediction: Union[float, Dict[str, float], list],
    resolution: Any,
) -> float:
    """
    Compute the actual baseline score based on question type.

    Args:
        question_type: One of "binary", "multiple_choice", "numeric"
        prediction: The forecast prediction (format depends on question type)
        resolution: The actual resolution outcome

    Returns:
        Baseline score (higher is better)
    """
    if question_type == "binary":
        # For binary, resolution should be bool
        if isinstance(resolution, str):
            resolved_yes = resolution.lower() == "yes"
        else:
            resolved_yes = bool(resolution)
        return binary_baseline_score(float(prediction), resolved_yes)

    elif question_type == "multiple_choice":
        # For MC, prediction is dict, resolution is the correct option string
        return multiple_choice_baseline_score(prediction, str(resolution))

    elif question_type == "numeric":
        # For numeric, prediction is CDF, resolution is the value
        raise NotImplementedError(
            "Numeric scoring requires CDF data. Use numeric_baseline_score directly."
        )

    else:
        raise ValueError(f"Unknown question type: {question_type}")


def score_interpretation(score: float) -> str:
    """
    Provide human-readable interpretation of a baseline score.

    Args:
        score: Baseline score

    Returns:
        Interpretation string
    """
    if score >= 80:
        return "Excellent - near perfect prediction"
    elif score >= 50:
        return "Very good - significantly better than random"
    elif score >= 20:
        return "Good - better than random"
    elif score >= 0:
        return "Okay - roughly random performance"
    elif score >= -50:
        return "Poor - worse than random"
    else:
        return "Very poor - highly miscalibrated"
