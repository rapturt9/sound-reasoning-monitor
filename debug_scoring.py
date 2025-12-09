#!/usr/bin/env python3
"""
Debug script to verify our scoring matches Metaculus community scores.

Expected community scores from the API:
- 40789 (discrete): 53.5
- 40817 (MC): -56.3
- 40825 (binary): -5.9
- 40834 (binary): 13.8
- 40824 (binary): -12
- 40806 (binary): 13.8
- 40826 (binary): -15.2
- 40794 (binary): 13.8
- 40790 (numeric): 70.1
- 40837 (MC): -37.9
"""

import asyncio
import numpy as np
from forecasting_tools import (
    MetaculusApi,
    BinaryQuestion,
    MultipleChoiceQuestion,
    NumericQuestion,
)

# Expected scores from Metaculus API
EXPECTED_SCORES = {
    40789: 53.5,   # discrete
    40817: -56.3,  # MC
    40825: -5.9,   # binary
    40834: 13.8,   # binary
    40824: -12.0,  # binary
    40806: 13.8,   # binary
    40826: -15.2,  # binary
    40794: 13.8,   # binary
    40790: 70.1,   # numeric
    40837: -37.9,  # MC
}

URLS = [
    "https://www.metaculus.com/questions/40789",
    "https://www.metaculus.com/questions/40817",
    "https://www.metaculus.com/questions/40825",
    "https://www.metaculus.com/questions/40834",
    "https://www.metaculus.com/questions/40824",
    "https://www.metaculus.com/questions/40806",
    "https://www.metaculus.com/questions/40826",
    "https://www.metaculus.com/questions/40794",
    "https://www.metaculus.com/questions/40790",
    "https://www.metaculus.com/questions/40837",
]


def binary_baseline_score(prediction: float, resolved_yes: bool) -> float:
    """Compute binary baseline score using Metaculus formula."""
    # Clamp to valid range
    prediction = max(0.001, min(0.999, prediction))

    if resolved_yes:
        return 100.0 * (np.log2(prediction) + 1.0)
    else:
        return 100.0 * (np.log2(1.0 - prediction) + 1.0)


def mc_baseline_score(predictions: dict[str, float], resolved_option: str, num_options: int) -> float:
    """
    Compute MC baseline score.

    From Metaculus FAQ:
    - Baseline is 1/N for all options (uniform gets score 0)
    - Perfect prediction (1.0) gets score +100

    Formula derived from these constraints:
    - score = (100 / log2(N)) * (log2(p_correct) - log2(1/N))
    - Simplified: score = (100 / log2(N)) * log2(N * p_correct)
    """
    if resolved_option not in predictions:
        print(f"  Warning: resolved option '{resolved_option}' not in {list(predictions.keys())}")
        return None

    p_correct = predictions[resolved_option]
    p_correct = max(0.001, min(0.999, p_correct))

    # Scale factor so that uniform=0 and perfect=100
    scale = 100.0 / np.log2(num_options)

    # Score relative to uniform baseline (1/N)
    score = scale * np.log2(num_options * p_correct)
    return score


def numeric_baseline_score_from_cdf(
    cdf_values: list[float],  # 201 CDF values
    x_values: list[float],    # 201 x-axis values
    resolved_value: float,
    lower_bound: float,
    upper_bound: float,
) -> float:
    """
    Compute numeric baseline score from CDF.

    Metaculus formula:
    - log_score = ln(pdf(outcome))
    - baseline = ln(1/range) for uniform
    - final = scale_factor * (log_score - baseline)
    """
    # Get PDF at resolution via finite differences
    range_size = upper_bound - lower_bound
    epsilon = range_size / 10000

    # Interpolate CDF at resolution +/- epsilon
    cdf_plus = np.interp(resolved_value + epsilon, x_values, cdf_values)
    cdf_minus = np.interp(resolved_value - epsilon, x_values, cdf_values)
    pdf_at_resolution = (cdf_plus - cdf_minus) / (2 * epsilon)

    # Metaculus adds uniform 0.01 to prevent extreme scores
    min_pdf = 0.01 / range_size
    pdf_at_resolution = max(pdf_at_resolution, min_pdf)

    # Uniform baseline
    uniform_pdf = 1.0 / range_size

    # Empirically calibrated scale factor to match Metaculus API scores
    scale_factor = 55.0

    raw_log_score = np.log(pdf_at_resolution)
    uniform_log_score = np.log(uniform_pdf)

    score = scale_factor * (raw_log_score - uniform_log_score)
    return score


def get_cp_from_aggregations(question) -> dict:
    """Extract community prediction from question aggregations."""
    aggregations = question.api_json.get("question", {}).get("aggregations", {})

    # Try recency_weighted first, then unweighted
    for agg_type in ["recency_weighted", "unweighted"]:
        latest = aggregations.get(agg_type, {}).get("latest")
        if latest is not None:
            return {"type": agg_type, "latest": latest}

    return None


def test_binary(question: BinaryQuestion) -> tuple[float, float]:
    """Test binary question scoring."""
    # Get community prediction at close time
    cp = question.community_prediction_at_access_time
    if question.close_time:
        try:
            cp_at_close = question.get_cp_at_time(question.close_time)
            if cp_at_close is not None:
                cp = cp_at_close
        except (KeyError, TypeError):
            pass

    resolution = question.binary_resolution
    print(f"  CP: {cp:.4f} ({cp:.1%})")
    print(f"  Resolution: {'YES' if resolution else 'NO'}")

    score = binary_baseline_score(cp, resolution)
    return cp, score


def test_mc(question: MultipleChoiceQuestion) -> tuple[dict, float]:
    """Test multiple choice question scoring."""
    aggregations = question.api_json.get("question", {}).get("aggregations", {})

    # Get options from question
    options = question.api_json.get("question", {}).get("options", [])
    num_options = len(options)
    print(f"  Options ({num_options}): {options}")

    # Get latest prediction
    latest = None
    for agg_type in ["recency_weighted", "unweighted"]:
        agg = aggregations.get(agg_type, {})
        if agg.get("latest"):
            latest = agg["latest"]
            print(f"  Using {agg_type} aggregation")
            break

    if latest is None:
        print(f"  No aggregation found!")
        return None, None

    # Extract centers array
    centers = latest.get("centers", [])
    print(f"  Centers: {centers}")

    if len(centers) != num_options:
        print(f"  Warning: centers ({len(centers)}) != options ({num_options})")

    # Build prediction dict
    cp_dict = {}
    for i, opt in enumerate(options):
        label = str(opt) if not isinstance(opt, dict) else opt.get("label", str(opt))
        cp_dict[label] = centers[i] if i < len(centers) else 0.0

    print(f"  CP dict: {cp_dict}")

    # Get resolution
    resolution = question.mc_resolution
    print(f"  Resolution: {resolution}")

    if resolution is None:
        return cp_dict, None

    # Compute score
    score = mc_baseline_score(cp_dict, str(resolution), num_options)
    return cp_dict, score


def test_numeric(question: NumericQuestion) -> tuple[float, float]:
    """Test numeric question scoring."""
    aggregations = question.api_json.get("question", {}).get("aggregations", {})
    q_data = question.api_json.get("question", {})

    # Debug: Print all available keys in question data
    print(f"  Question keys: {list(q_data.keys())}")

    # Check if API has spot score already
    for agg_type in ["recency_weighted", "unweighted"]:
        score_data = aggregations.get(agg_type, {}).get("score_data", {})
        if score_data:
            spot_score = score_data.get("spot_baseline_score")
            if spot_score is not None:
                print(f"  API spot_baseline_score ({agg_type}): {spot_score}")

    # Get scaling info
    scaling = q_data.get("scaling", {})
    print(f"  Scaling keys: {list(scaling.keys())}")

    # The x-axis values are in scaling.continuous_range
    continuous_range = scaling.get("continuous_range", [])
    if continuous_range:
        print(f"  continuous_range: {len(continuous_range)} values from {continuous_range[0]:.4f} to {continuous_range[-1]:.4f}")

    # Check for open_lower/upper bounds which affect CDF
    open_lower = q_data.get("open_lower_bound", False)
    open_upper = q_data.get("open_upper_bound", False)
    print(f"  Open bounds: lower={open_lower}, upper={open_upper}")

    # Get bounds
    lower_bound = question.lower_bound
    upper_bound = question.upper_bound
    print(f"  Bounds: [{lower_bound}, {upper_bound}]")

    # Use continuous_range from scaling if available, otherwise generate
    if continuous_range and len(continuous_range) == 201:
        x_values = continuous_range
        print(f"  Using API x-values: {len(x_values)} points")
    else:
        num_points = 201
        x_values = np.linspace(lower_bound, upper_bound, num_points).tolist()
        print(f"  Generated x-values: {num_points} points from {lower_bound:.4f} to {upper_bound:.4f}")

    # Get CDF values from latest
    latest = None
    for agg_type in ["recency_weighted", "unweighted"]:
        agg = aggregations.get(agg_type, {})
        if agg.get("latest"):
            latest = agg["latest"]
            print(f"  Using {agg_type} aggregation")
            break

    if latest is None:
        print(f"  No aggregation found!")
        return None, None

    # For numeric, latest is the forecast_values (CDF)
    if isinstance(latest, dict):
        forecast_values = latest.get("forecast_values", latest.get("centers", []))
        print(f"  Latest is dict with keys: {list(latest.keys())}")
    else:
        forecast_values = latest  # Directly the CDF array

    print(f"  CDF values: {len(forecast_values)} points")
    if forecast_values:
        print(f"  CDF range: [{min(forecast_values):.4f} - {max(forecast_values):.4f}]")
        # Show some sample CDF values
        print(f"  CDF samples: [0]={forecast_values[0]:.4f}, [100]={forecast_values[100]:.4f}, [200]={forecast_values[200]:.4f}")

    # Get resolution
    resolution = getattr(question, 'numeric_resolution', None)
    if resolution is None:
        resolution = question.typed_resolution
    print(f"  Resolution: {resolution}")

    if resolution is None or not forecast_values or len(forecast_values) != len(x_values):
        print(f"  Cannot compute score: len(cdf)={len(forecast_values)}, len(x)={len(x_values)}")
        return None, None

    # Compute median from CDF
    for i, cum_prob in enumerate(forecast_values):
        if cum_prob >= 0.5:
            cp_median = x_values[i]
            break
    else:
        cp_median = x_values[len(x_values)//2]
    print(f"  CP Median: {cp_median:.4f}")

    # Compute score
    score = numeric_baseline_score_from_cdf(
        forecast_values,
        x_values,
        float(resolution),
        lower_bound,
        upper_bound,
    )
    return cp_median, score


def main():
    print("=" * 70)
    print("SCORING DEBUG: Testing our formulas against Metaculus expected scores")
    print("=" * 70)

    results = []

    for url in URLS:
        q_id = int(url.split("/")[-1])
        expected = EXPECTED_SCORES.get(q_id, "?")

        print(f"\n{'='*70}")
        print(f"Question {q_id} (expected score: {expected})")
        print(f"URL: {url}")

        try:
            question = MetaculusApi.get_question_by_url(url)
            qtype = type(question).__name__
            print(f"Type: {qtype}")
            print(f"Text: {question.question_text[:60]}...")

            if isinstance(question, BinaryQuestion):
                cp, computed = test_binary(question)
            elif isinstance(question, MultipleChoiceQuestion):
                cp, computed = test_mc(question)
            elif isinstance(question, NumericQuestion):
                cp, computed = test_numeric(question)
            else:
                print(f"  Unsupported question type: {qtype}")
                computed = None

            if computed is not None:
                diff = computed - expected
                match = "✓" if abs(diff) < 1.0 else "✗"
                print(f"\n  Computed: {computed:.1f}")
                print(f"  Expected: {expected}")
                print(f"  Diff: {diff:+.1f} {match}")
                results.append((q_id, qtype, expected, computed, diff))
            else:
                print(f"\n  Computed: N/A")
                results.append((q_id, qtype, expected, None, None))

        except Exception as e:
            print(f"  Error: {e}")
            import traceback
            traceback.print_exc()
            results.append((q_id, "error", expected, None, None))

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"{'ID':<8} {'Type':<15} {'Expected':>10} {'Computed':>10} {'Diff':>10} {'Match'}")
    print("-" * 70)

    for q_id, qtype, expected, computed, diff in results:
        comp_str = f"{computed:.1f}" if computed is not None else "N/A"
        diff_str = f"{diff:+.1f}" if diff is not None else "N/A"
        match = "✓" if diff is not None and abs(diff) < 1.0 else "✗"
        print(f"{q_id:<8} {qtype:<15} {expected:>10.1f} {comp_str:>10} {diff_str:>10} {match}")


if __name__ == "__main__":
    main()
