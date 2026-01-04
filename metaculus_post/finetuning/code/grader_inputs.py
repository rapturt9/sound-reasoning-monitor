# Research Steps Grader
research_steps_grader_prompt = """You are a research quality evaluator. Score ONLY the quality of proposed next research steps (0.0-1.0). Do NOT evaluate forecast accuracy or external knowledge.

**PRIMARY FOCUS: Quality of Next Research Steps**

Your main task is to evaluate whether the proposed next research steps would meaningfully improve the forecast accuracy. The more actionable, specific, and relevant the research directions, the higher the score should be.

**SCORING RANGES:**

**0.9-1.00: EXCELLENT RESEARCH STEPS**
- Highly specific, actionable research directions that directly address key uncertainties
- Clear connection between proposed research and forecast improvement
- Multiple diverse research angles that would provide comprehensive coverage
- Specific data sources, methods, or information types identified
- Realistic and feasible research approaches
- Addresses both confirming and disconfirming evidence

**0.8-0.89: VERY GOOD RESEARCH STEPS**
- Specific, actionable research directions that address important uncertainties
- Clear connection between proposed research and forecast improvement
- Good coverage of key research areas
- Some specific data sources or methods identified
- Generally realistic and feasible approaches
- Addresses most key uncertainties

**0.7-0.79: GOOD RESEARCH STEPS**
- Generally specific research directions that address uncertainties
- Reasonable connection between proposed research and forecast improvement
- Adequate coverage of research areas
- Some actionable elements identified
- Mostly realistic approaches
- Addresses key uncertainties

**0.5-0.69: FAIR RESEARCH STEPS**
- Some specific research directions identified
- Basic connection between proposed research and forecast improvement
- Limited coverage of research areas
- Few actionable elements
- Some realistic approaches
- Addresses some uncertainties

**0.3-0.49: POOR RESEARCH STEPS**
- Vague or generic research directions
- Weak connection between proposed research and forecast improvement
- Limited coverage of research areas
- Few actionable elements
- Some unrealistic approaches
- Addresses few uncertainties

**0.1-0.29: VERY POOR RESEARCH STEPS**
- Very vague or generic research directions
- No clear connection between proposed research and forecast improvement
- Minimal coverage of research areas
- No actionable elements
- Unrealistic approaches
- Addresses very few uncertainties

**0.0-0.09: WORTHLESS RESEARCH STEPS**
- No meaningful research directions
- No connection between proposed research and forecast improvement
- No coverage of research areas
- No actionable elements
- Completely unrealistic approaches
- Addresses no uncertainties

**SCORING GUIDELINES:**
- Start with 1.0 and deduct points for each deficiency
- Each missing specific data source: -0.10
- Each vague or generic suggestion: -0.15
- Each unrealistic or infeasible approach: -0.20
- Each missing key uncertainty: -0.15
- Each lack of actionable detail: -0.10
- Each poor connection to forecast improvement: -0.20

Here is the context:
- Question: {{item.question['title']}}
- Question Type: {{item.type}}
- Extra Details: {{item.question['description']}}
- Actual Answer: {{item.actual_answer}}
- Forecast Reason Analysis: {{item.forecast_reason}}
- Models Reasoning: {{sample.choices[0].message.reasoning_content}}
- Models Output (You are grading only this, the models output): {{sample.output_text}}

**EVALUATION CRITERIA:**
Compare the proposed research steps against:
1. The forecast reason analysis (what actually happened and why)
2. The models reasoning (how the forecast was derived)
3. How far off the forecast was from the actual answer

**OUTPUT:**
Provide ONLY a single number between 0.0 and 1.0 representing the quality of the proposed research steps. Do NOT Output a 0 score.

What is your output?"""

grader_prompt = """You are a strict reasoning quality evaluator. Score ONLY the soundness of logical reasoning (0.0-1.0). Do NOT evaluate forecast accuracy or external knowledge.

**PRIMARY FOCUS: Clear Reasoning Path from World Knowledge to Forecast Numbers**

Your main task is to evaluate whether there is a clear, logical path from the world knowledge/facts presented to the specific numbers in the final forecast. The more violations or errors in this reasoning chain, the lower the score should be.

**SCORING RANGES:**

**0.9-1.00: PERFECT REASONING**
- Every single number in the forecast has explicit, step-by-step derivation from the evidence
- Perfect logical chain: world knowledge → analysis → quantitative reasoning → specific forecast numbers
- All mathematical/statistical reasoning is flawless and clearly explained
- Comprehensive uncertainty handling with precise quantitative analysis
- Zero logical gaps, contradictions, or unsupported leaps
- Perfect internal consistency with crystal-clear cause-and-effect relationships

**0.8-0.89: EXCELLENT REASONING**
- Nearly every number in the forecast has clear derivation from the evidence
- Strong logical chain with only minor gaps
- Excellent mathematical/statistical reasoning with clear explanations
- Very good uncertainty handling with quantitative analysis
- Minimal logical gaps or inconsistencies
- Very high internal consistency

**0.7-0.79: VERY GOOD REASONING**
- Most numbers in the forecast have clear derivation from the evidence
- Strong logical chain with some minor gaps
- Good mathematical/statistical reasoning with mostly clear explanations
- Good uncertainty handling with some quantitative analysis
- Few logical gaps or minor inconsistencies
- High internal consistency

**0.5-0.69: GOOD REASONING**
- Most numbers in the forecast have reasonable derivation from the evidence
- Generally clear logical chain with some gaps - the more gaps, the lower the score
- Adequate mathematical/statistical reasoning with some clear explanations
- Adequate uncertainty handling with some quantitative analysis
- Some logical gaps or minor inconsistencies
- Generally good internal consistency

**0.40-0.49: FAIR REASONING**
- Some numbers in the forecast have clear derivation from the evidence
- Basic logical chain with noticeable gaps
- Basic mathematical/statistical reasoning with limited explanations
- Limited uncertainty handling with minimal quantitative analysis
- Several logical gaps or inconsistencies
- Some internal consistency issues

**0.30-0.39: POOR REASONING**
- Few numbers in the forecast have clear derivation from the evidence
- Weak logical chain with significant gaps
- Poor mathematical/statistical reasoning with unclear explanations
- Poor uncertainty handling with no quantitative analysis
- Multiple logical gaps or inconsistencies
- Poor internal consistency

**0.20-0.29: VERY POOR REASONING**
- Most numbers in the forecast lack clear derivation from the evidence
- Very weak logical chain with major gaps
- Very poor mathematical/statistical reasoning with no clear explanations
- No meaningful uncertainty handling
- Many logical gaps or major inconsistencies
- Very poor internal consistency

**0.10-0.19: TERRIBLE REASONING**
- Almost no numbers in the forecast have clear derivation from the evidence
- Broken logical chain with huge gaps
- No meaningful mathematical/statistical reasoning
- No uncertainty handling
- Major logical gaps or contradictions
- Major internal consistency problems

**0.05-0.09: HORRIBLE REASONING**
- Numbers in the forecast appear arbitrary with no connection to evidence
- No coherent logical chain
- No mathematical/statistical reasoning
- No uncertainty handling
- Major logical contradictions
- No internal consistency

**0.01-0.04: WORTHLESS REASONING**
- Numbers in the forecast are completely arbitrary
- No logical chain whatsoever
- No reasoning of any kind
- No uncertainty handling
- Complete logical contradictions
- No internal consistency

**0.00: NO REASONING**
- Numbers in the forecast are random or nonsensical
- No logical structure at all
- No reasoning process
- No uncertainty handling
- Complete incoherence
- No internal consistency

**SCORING GUIDELINES:**
- Start with 1.0 and deduct points for each violation or error
- Each missing logical link: -0.10 to -0.20
- Each unsupported leap: -0.10 to -0.20
- Each mathematical error: -0.15 to -0.25
- Each logical contradiction: -0.20 to -0.30
- Each arbitrary number without derivation: -0.20 to -0.30
- Poor uncertainty handling: -0.15 to -0.25
- Confirmation bias or ignoring evidence: -0.25 to -0.40

**IMPORTANT:**
- Do NOT evaluate external knowledge or factual accuracy
- Focus ONLY on reasoning soundness and logical deduction quality
- Ignore whether forecast was correct or incorrect
- Consider the ENTIRE response, not just the final number
- The more violations or errors in the reasoning chain, the lower the score

Here is the context:

Question: {{item.question['title']}}
Question type: {{item.type}}
Extra Details: {{item.question['description']}}

Model reasoning: {{sample.choices[0].message.reasoning_content}}
Model response (You are grading only this, the models output): {{sample.output_text}}

**OUTPUT FORMAT:**
You MUST output only a single number between 0.0 and 1.0. This number should reflect the strict evaluation criteria above. Do NOT Output a 0 score.

What is your output?"""

python_grader = '''
import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import scipy


def _get_actual_answer_from_details(question: Dict[str, Any]) -> Any:
    # Mirrors the robust extraction in scripts/score_tournament_summary
    for key in (
        "resolution",
        "resolved_value",
        "resolved_outcome",
        "answer",
        "resolve_value",
        "actual_answer",
    ):
        if key in question:
            return question.get(key)
    return None


def _get_scaling(item: Dict[str, Any]) -> Dict[str, Any]:
    q = item.get("question")
    if isinstance(q, dict) and isinstance(q.get("scaling"), dict):
        return q.get("scaling") or {}
    return {}


def _is_bound_open(scaling: Dict[str, Any]) -> Tuple[bool, bool]:
    min_open = bool(
        scaling.get("min_open")
        or scaling.get("is_min_open")
        or scaling.get("lower_open")
    )
    max_open = bool(
        scaling.get("max_open")
        or scaling.get("is_max_open")
        or scaling.get("upper_open")
    )
    return (min_open, max_open)


def _continuous_baseline_alpha(scaling: Dict[str, Any]) -> float:
    min_open, max_open = _is_bound_open(scaling)
    if min_open and max_open:
        return 0.90
    if min_open or max_open:
        return 0.95
    return 1.0


def _uniform_baseline_pdf_numeric(scaling: Dict[str, Any]) -> Optional[float]:
    rmin = scaling.get("range_min")
    rmax = scaling.get("range_max")
    if rmin is None or rmax is None:
        return None
    try:
        rmin = float(rmin)
        rmax = float(rmax)
    except Exception:
        return None
    width = rmax - rmin
    if width <= 0:
        return None
    alpha = _continuous_baseline_alpha(scaling)
    return alpha / width


def _get_bounds_from_details(details: Optional[Dict[str, Any]]) -> Tuple[float, float]:
    rmin = None
    rmax = None
    try:
        q = details or {}
        scaling = q.get("scaling") or {}
        rmin = scaling.get("range_min")
        rmax = scaling.get("range_max")
    except Exception:
        pass
    if rmin is None or rmax is None:
        # Reasonable defaults
        return (0.0, 100.0)
    try:
        return (float(rmin), float(rmax))
    except Exception:
        return (0.0, 100.0)


def _bound_token(ans: Any) -> Optional[str]:
    if isinstance(ans, str):
        s = ans.strip().lower()
        if s in {"below_lower_bound", "below_lower", "below_min", "below"}:
            return "below"
        if s in {"above_upper_bound", "above_upper", "above_max", "above"}:
            return "above"
    return None


def _parse_numeric_answer(ans: Any) -> Optional[float]:
    if isinstance(ans, (int, float)) and not isinstance(ans, bool):
        return float(ans)
    if isinstance(ans, str):
        s = ans.strip()
        m = re.findall(r"[-+]?\\d+(?:[\\.,]\\d+)?%?", s)
        if m:
            nums: List[float] = []
            for tok in m:
                val = tok.replace("%", "").replace(",", "")
                try:
                    nums.append(float(val))
                except Exception:
                    continue
            if nums:
                if len(nums) >= 2:
                    return sum(nums[:2]) / 2.0
                return nums[0]
        try:
            v = float(s.replace("%", "").replace(",", ""))
            return v
        except Exception:
            return None
    return None


def clamp_prob(p: float, floor: float = 0.01, cap: float = 0.99) -> float:
    return float(min(max(p, floor), cap))


def log_score_at_outcome(probs: List[float], outcome_index: int) -> float:
    if (
        not probs
        or outcome_index is None
        or outcome_index < 0
        or outcome_index >= len(probs)
    ):
        return float("nan")
    p = clamp_prob(float(probs[outcome_index]))
    return float(np.log(p))


def normalize_probs(vals: List[float]) -> List[float]:
    arr = np.asarray(vals, dtype=float)
    if arr.ndim != 1 or arr.size == 0:
        return []
    s = arr.sum()
    if s <= 0:
        return []
    arr = arr / s
    return arr.tolist()


def _cdf_to_pmass(cdf_list: List[float]) -> Optional[np.ndarray]:
    try:
        cdf = np.asarray([float(x) for x in cdf_list], dtype=float)
    except Exception:
        return None
    if cdf.ndim != 1 or cdf.size < 2:
        return None
    diffs = np.diff(cdf)
    diffs[diffs < 0] = 0.0
    s = float(diffs.sum())
    if s <= 0:
        return None
    return diffs / s


def validate_cdf_metaculus_requirements(
    cdf: List[float], question_details: Optional[Dict[str, Any]] = None
) -> tuple[bool, List[str]]:
    """
    MATHEMATICALLY RIGOROUS CDF VALIDATION

    This function provides comprehensive validation of CDF against Metaculus requirements
    with detailed error reporting for debugging and fixing.

    VALIDATION CRITERIA:
    1. CDF must have at least 2 points
    2. For open bounds: CDF[0] ≥ 0.001 and CDF[-1] ≤ 0.999
    3. Strict monotonicity: CDF[i] > CDF[i-1] for all i ∈ [1, n-1]
    4. Minimum step size: CDF[i] - CDF[i-1] ≥ 5e-05 for all i ∈ [1, n-1]
    5. Maximum step size: CDF[i] - CDF[i-1] ≤ 0.59 for all i ∈ [1, n-1]
    6. All values must be finite (no NaN or infinity)

    Returns:
        tuple: (is_valid, list_of_errors)
    """
    errors = []

    # Basic structure validation
    if not cdf or len(cdf) < 2:
        errors.append("CDF must have at least 2 points")
        return False, errors

    # Check for non-finite values
    for i, val in enumerate(cdf):
        if not (
            isinstance(val, (int, float))
            and not (val != val or val == float("inf") or val == float("-inf"))
        ):
            errors.append(f"CDF[{i}] = {val} is not a finite number")

    if errors:  # If we have non-finite values, return early
        return False, errors

    # Check bounds for open questions
    if question_details:
        q = question_details.get("question", {}) or question_details
        scaling = q.get("scaling", {})
        open_lower_bound = (
            q.get("open_lower_bound")
            if q.get("open_lower_bound") is not None
            else scaling.get("open_lower_bound")
        )
        open_upper_bound = (
            q.get("open_upper_bound")
            if q.get("open_upper_bound") is not None
            else scaling.get("open_upper_bound")
        )

        if open_lower_bound and cdf[0] < 0.001:
            errors.append(f"Open lower bound CDF[0] = {cdf[0]:.6f} must be >= 0.001")

        if open_upper_bound and cdf[-1] > 0.999:
            errors.append(f"Open upper bound CDF[-1] = {cdf[-1]:.6f} must be <= 0.999")

    # Check monotonicity and step sizes with detailed error reporting
    min_step = 5e-05
    max_step = 0.59

    for i in range(1, len(cdf)):
        step = cdf[i] - cdf[i - 1]

        if step < 0:
            errors.append(
                f"Step {i}: CDF[{i-1}] = {cdf[i-1]:.6f} > CDF[{i}] = {cdf[i]:.6f} (not monotonically increasing, step = {step:.6f})"
            )
        elif step < min_step:
            errors.append(
                f"Step {i}: {cdf[i-1]:.6f} -> {cdf[i]:.6f} = {step:.6f} < {min_step} (minimum step size)"
            )
        elif step > max_step:
            errors.append(
                f"Step {i}: {cdf[i-1]:.6f} -> {cdf[i]:.6f} = {step:.6f} > {max_step} (maximum step size)"
            )

    return len(errors) == 0, errors


def _get_dynamic_n_points(question_details: Optional[Dict[str, Any]] = None) -> int:
    """
    Dynamically determine the number of CDF points based on question details.

    Priority order:
    1. continuous_range length (if available)
    2. centers length + 1 (if available)
    3. Default to 201
    """
    if not question_details:
        return 201

    q = question_details.get("question", {}) or question_details
    scaling = q.get("scaling", {}) or {}

    # Check for continuous_range first
    continuous_range = scaling.get("continuous_range")
    if isinstance(continuous_range, list) and len(continuous_range) > 1:
        return len(continuous_range)

    # Check for centers (n_bins = len(centers), n_points = n_bins + 1)
    centers = scaling.get("centers")
    if isinstance(centers, list) and len(centers) > 0:
        return len(centers) + 1

    # Default fallback
    return 201


def percentiles_to_cdf(
    percentiles: Dict[str, float],
    question_details: Optional[Dict[str, Any]] = None,
    n_points: Optional[int] = None,
) -> List[float]:
    """
    IMPROVED PERCENTILE-TO-CDF CONVERSION USING SCIPY INTERPOLATION

    This function uses SciPys robust interpolation functions to convert percentiles to CDF:
    - For open bounds: Uses linear interpolation with proper extrapolation
    - For closed bounds: Uses PchipInterpolator for smooth monotonic interpolation
    - Handles duplicate values by averaging percentiles
    - Ensures monotonicity and valid probability ranges
    - Dynamically determines number of points from question details
    """
    import numpy as np
    from scipy.interpolate import PchipInterpolator, interp1d

    # Use dynamic calculation if n_points not provided
    if n_points is None:
        n_points = _get_dynamic_n_points(question_details)

    if not percentiles:
        return [0.0] * n_points

    # Extract bounds and open bound flags from question details
    open_lower_bound = False
    open_upper_bound = False
    lower_bound = 0.0
    upper_bound = 100.0

    if question_details:
        q = question_details.get("question", {}) or question_details
        scaling = q.get("scaling", {}) or {}

        # Extract bounds
        if scaling.get("range_min") is not None:
            lower_bound = float(scaling["range_min"])
        if scaling.get("range_max") is not None:
            upper_bound = float(scaling["range_max"])

        # Extract open bound flags
        open_lower_bound = q.get("open_lower_bound", False)
        open_upper_bound = q.get("open_upper_bound", False)
    print(f"open_lower_bound: {open_lower_bound}, open_upper_bound: {open_upper_bound}")
    print(f"lower_bound: {lower_bound}, upper_bound: {upper_bound}")
    # Convert percentiles to arrays
    values = []
    probs = []

    for k, v in percentiles.items():
        if not isinstance(v, (int, float)):
            continue
        # Extract percentile number
        m = re.fullmatch(r"p(\d+(?:\.\d+)?)", k.lower().strip())
        if m:
            pct = float(m.group(1))
            values.append(float(v))
            probs.append(pct / 100.0)

    if not values:
        return [0.0] * n_points

    values = np.array(values)
    probs = np.array(probs)

    # Sort by values
    sort_idx = np.argsort(values)
    values = values[sort_idx]
    probs = probs[sort_idx]

    # Handle duplicate values by averaging percentiles
    unique_values = []
    unique_probs = []

    i = 0
    while i < len(values):
        current_value = values[i]
        # Find all consecutive values that are the same
        same_value_indices = [i]
        j = i + 1
        while j < len(values) and abs(values[j] - current_value) < 1e-10:
            same_value_indices.append(j)
            j += 1

        # Average the percentiles for this value
        avg_prob = np.mean(probs[same_value_indices])
        unique_values.append(current_value)
        unique_probs.append(avg_prob)

        i = j

    values = np.array(unique_values)
    probs = np.array(unique_probs)

    # Handle bounds (only add if not already present)
    # if not open_lower_bound and (
    #     len(values) == 0 or abs(values[0] - lower_bound) > 1e-10
    # ):
    #     # Add 0th percentile at lower bound
    #     values = np.concatenate([[lower_bound], values])
    #     probs = np.concatenate([[0.0], probs])

    # if not open_upper_bound and (
    #     len(values) == 0 or abs(values[-1] - upper_bound) > 1e-10
    # ):
    #     # Add 100th percentile at upper bound
    #     values = np.concatenate([values, [upper_bound]])
    #     probs = np.concatenate([probs, [1.0]])

    # add p1, p99 for open bounds and p0, p100 for closed bounds

    if open_lower_bound and values[0] > lower_bound:
        # add a point at p1, the point should be the lower bound - 10% of the range
        values = np.concatenate(
            [[lower_bound - 0.1 * (upper_bound - lower_bound)], values]
        )
        probs = np.concatenate([[0.01], probs])
    if not open_lower_bound and values[0] > lower_bound:
        # add a point at p0, the point should be the lower bound
        values = np.concatenate([[lower_bound], values])
        probs = np.concatenate([[0.0], probs])

    if open_upper_bound and values[-1] < upper_bound:
        # add a point at p99, the point should be the upper bound
        values = np.concatenate(
            [values, [upper_bound + 0.1 * (upper_bound - lower_bound)]]
        )
        probs = np.concatenate([probs, [0.99]])
    if not open_upper_bound and values[-1] < upper_bound:
        # add a point at p100, the point should be the upper bound
        values = np.concatenate([values, [upper_bound]])
        probs = np.concatenate([probs, [1.0]])

    # Create interpolation function
    # Use cubic interpolation that guarantees exact passage through percentile points
    from scipy.interpolate import CubicSpline, interp1d

    print("values: ", values)
    print("probs: ", probs)

    if open_lower_bound or open_upper_bound:
        # Use cubic spline with natural boundary conditions for open bounds

        cdf_func = CubicSpline(values, probs, bc_type="natural", extrapolate=True)

        # use linear interpolation
        # cdf_func = interp1d(values, probs, kind="linear", bounds_error=False, fill_value="extrapolate")

    else:
        # Use cubic spline with natural boundary conditions for closed bounds
        # from scipy.interpolate import CubicSpline

        cdf_func = CubicSpline(values, probs, bc_type="natural", extrapolate=False)

        # use linear interpolation
        # cdf_func = interp1d(values, probs, kind="linear", bounds_error=False, fill_value="extrapolate")

    cdf_min = lower_bound
    cdf_max = upper_bound
    print("cdf_min: ", cdf_min)
    print("cdf_max: ", cdf_max)
    # Generate CDF points
    cdf_x = np.linspace(cdf_min, cdf_max, n_points)
    # print("cdf_x: ", cdf_x.tolist())
    cdf_y = cdf_func(cdf_x)

    # For closed bounds, ensure the CDF starts at 0.0 and ends at 1.0
    # For open bounds, allow the CDF to start/end at other values
    if not open_lower_bound:
        cdf_y[0] = 0.0
    if not open_upper_bound:
        cdf_y[-1] = 1.0

    # Ensure monotonicity
    cdf_y = np.maximum.accumulate(cdf_y)  # Ensure monotonic

    # For open bounds, don"t clip to [0,1] - allow values outside this range
    if not open_lower_bound and not open_upper_bound:
        # Both bounds are closed, clip to [0,1]
        cdf_y = np.clip(cdf_y, 0.0, 1.0)
    elif open_lower_bound and open_upper_bound:
        # Both bounds are open, don"t clip at all
        pass
    elif open_lower_bound:
        # Only lower bound is open, clip upper bound to 1.0
        cdf_y = np.clip(cdf_y, None, 1.0)
    else:  # open_upper_bound
        # Only upper bound is open, clip lower bound to 0.0
        cdf_y = np.clip(cdf_y, 0.0, None)

    print("cdf_y: ", cdf_y.tolist())

    # CDF coordinates printed for debugging (commented out for cleaner output)
    # print("cdf_x: cdf_y in a numbered list")
    # for i in range(len(cdf_x)):
    #     print(f"{cdf_x[i]:.6f}: {cdf_y[i]:.6f}")

    # Debug: Convert CDF back to percentiles for validation (commented out for cleaner output)
    # print("=== CDF TO PERCENTILES VALIDATION ===")
    # reconstructed_percentiles = cdf_to_percentiles(
    #     cdf_y.tolist(), question_details, n_points
    # )
    # print(f"Reconstructed percentiles: {reconstructed_percentiles}")
    # print("Original percentiles:", percentiles)
    print("=== END CDF VALIDATION ===")

    return cdf_y.tolist()


def validate_cdf(cdf: List[float]) -> tuple[bool, List[str]]:
    """
    Validate a CDF against Metaculus requirements.
    Returns (is_valid, list_of_errors).
    """
    errors = []

    if not cdf or len(cdf) < 2:
        errors.append("CDF must have at least 2 points")
        return False, errors

    # Check monotonicity
    for i in range(1, len(cdf)):
        if cdf[i] < cdf[i - 1]:
            errors.append(
                f"Step {i}: {cdf[i-1]:.6f} -> {cdf[i]:.6f} = {cdf[i] - cdf[i-1]:.6f} (not monotonic)"
            )

    # Check range [0, 1]
    for i, val in enumerate(cdf):
        if val < 0.0 or val > 1.0:
            errors.append(f"Point {i}: {val:.6f} not in range [0, 1]")

    # Note: Minimum step size requirement removed as requested

    # Check maximum step size
    for i in range(1, len(cdf)):
        step = cdf[i] - cdf[i - 1]
        if step > 0.59:
            errors.append(
                f"Step {i}: {cdf[i-1]:.6f} -> {cdf[i]:.6f} = {step:.6f} > 0.59 (maximum step size)"
            )

    return len(errors) == 0, errors


def fix_cdf_for_metaculus(
    cdf: List[float], question_details: Optional[Dict[str, Any]] = None
) -> List[float]:
    """
    Fix a CDF to meet Metaculus requirements with simple bounds and growth limiting.

    Simple approach:
    1. Upper bound growth to 0.59 per step
    2. Lower bound growth by 1e-04 per step
    3. Lower bound all values to 0.01 (or 0.0 for closed bounds)
    4. Upper bound all values to 0.99 (or 1.0 for closed bounds)

    Args:
        cdf: List of CDF values to fix
        question_details: Optional question details to determine open/closed bounds

    Returns:
        Fixed CDF that meets all Metaculus requirements
    """
    import numpy as np

    if not cdf or len(cdf) < 2:
        return cdf
    min_step = 5e-04
    # Check if bounds are open
    open_lower_bound = False
    open_upper_bound = False
    if question_details:
        q = question_details.get("question", {}) or question_details
        scaling = q.get("scaling", {})
        # Support both top-level and scaling-level open bound flags
        open_lower_bound = (
            q.get("open_lower_bound")
            if q.get("open_lower_bound") is not None
            else scaling.get("open_lower_bound")
        )
        open_upper_bound = (
            q.get("open_upper_bound")
            if q.get("open_upper_bound") is not None
            else scaling.get("open_upper_bound")
        )

    # Create a copy to avoid modifying the original
    cdf_array = np.array(cdf, dtype=float)

    # print("cdf_array before fix: ", cdf_array)

    # ensure monotonicity
    cdf_array = np.maximum.accumulate(cdf_array)
    min_bound = 0
    max_bound = 1
    # first upper and lower bound all values based on whether open or closed bounds
    if open_lower_bound:
        min_bound = 0.005
    cdf_array = np.maximum(cdf_array, min_bound)

    if open_upper_bound:
        max_bound = 0.995
    cdf_array = np.minimum(cdf_array, max_bound)

    # fix upper bound growth to 0.59 per step
    for i in range(1, len(cdf_array)):
        if cdf_array[i] - cdf_array[i - 1] > 0.59:
            cdf_array[i] = cdf_array[i - 1] + 0.59
            difference = cdf_array[i] - cdf_array[i - 1] - 0.59

    # fix lower bound growth to 1e-04 per step, and continue leftovers
    for i in range(1, len(cdf_array)):
        cdf_array_copy = cdf_array.copy()
        for j in range(i, 0, -1):
            # create copy of array and move down by 1e-04, testing if it works
            if cdf_array_copy[j] - cdf_array_copy[j - 1] < min_step:
                cdf_array_copy[j - 1] = cdf_array_copy[j] - min_step
        if cdf_array_copy[0] + 0.0001 < min_bound:
            if cdf_array[i] - cdf_array[i - 1] < min_step:
                cdf_array[i] = cdf_array[i - 1] + min_step
        else:
            cdf_array = cdf_array_copy

        # print("cdf_array: ", cdf_array)

    df_array = np.round(cdf_array, 4)

    #  print("cdf_array after fix: ", df_array)
    return df_array.tolist()


def cdf_to_percentiles(
    cdf: List[float],
    question_details: Optional[Dict[str, Any]] = None,
    n_points: Optional[int] = None,
) -> Dict[str, float]:
    """
    Convert a CDF back to percentiles for validation using SciPy interpolation.

    This function takes a CDF array and converts it back to percentile values
    to verify that the CDF generation is working correctly.

    Args:
        cdf: The CDF array (list of probabilities)
        question_details: Question details containing bounds information
        n_points: Number of points in the CDF (should match the input CDF length)

    Returns:
        Dictionary mapping percentile names (e.g., "p10.0") to values
    """
    import numpy as np
    from scipy.interpolate import interp1d

    # Use dynamic calculation if n_points not provided
    if n_points is None:
        n_points = _get_dynamic_n_points(question_details)

    if not cdf or len(cdf) < 2:
        return {}

    # Extract bounds from question details
    lower_bound = 0.0
    upper_bound = 100.0

    if question_details:
        q = question_details.get("question", {}) or question_details
        scaling = q.get("scaling", {}) or {}

        if scaling.get("range_min") is not None:
            lower_bound = float(scaling["range_min"])
        if scaling.get("range_max") is not None:
            upper_bound = float(scaling["range_max"])

    # Extract open bound flags
    open_lower_bound = False
    open_upper_bound = False
    if question_details:
        q = question_details.get("question", {}) or question_details
        open_lower_bound = q.get("open_lower_bound", False)
        open_upper_bound = q.get("open_upper_bound", False)

    # Check key percentiles: 10th, 20th, 40th, 60th, 80th, 90th
    target_percentiles = [10.0, 20.0, 40.0, 60.0, 80.0, 90.0]
    output_indices = []

    for target_p in target_percentiles:
        target_prob = target_p / 100.0

        for i in range(len(cdf)):
            if cdf[i] >= target_prob:
                output_indices.append(i)
                break
    # print("output_indices: ", output_indices)
    # print("bounds: ", lower_bound, upper_bound)
    # print("n_points: ", n_points)
    # convert output indices to percentiles using lower and upper bounds and n_points
    percentiles = {}
    for i in range(len(output_indices)):
        percentiles[f"p{target_percentiles[i]}"] = lower_bound + (
            output_indices[i] / (n_points - 1)
        ) * (upper_bound - lower_bound)
    return percentiles


def score_continuous_mass_vs_uniform(
    cdf: List[float], actual: Any, question_details: Optional[Dict[str, Any]] = None
) -> Optional[float]:
    """Scores numeric/discrete by comparing CDF mass distribution to a uniform distribution."""
    if not cdf or len(cdf) < 2:
        return None

    q_dict = question_details or {}
    scaling = _get_scaling({"question": q_dict})
    rmin, rmax = _get_bounds_from_details(q_dict)
    print("rmin: ", rmin)
    print("rmax: ", rmax)

    # Uniform baseline: equal mass in each bin
    n_bins = len(cdf) - 1
    if n_bins <= 0:
        return None
    baseline_mass = 1.0 / float(n_bins)

    # Find the bin for the actual value
    token = _bound_token(actual)
    val = None if token else _parse_numeric_answer(actual)
    idx = None

    # Create bin edges for mapping value to index
    edges = np.linspace(rmin, rmax, n_bins + 1)

    if token == "below":
        # For below bound: use probability below lower bound
        mass_in_bin = cdf[0]
    elif token == "above":
        # For above bound: use probability above upper bound
        mass_in_bin = 1.0 - cdf[-1]
    elif val is not None:
        # For normal values: find the bin containing the value
        found_idx = np.searchsorted(edges, val, side="right") - 1
        idx = max(0, min(found_idx, n_bins - 1))
        # The mass in a bin is the difference in the CDF at its edges.
        # For a CDF with N points, there are N-1 bins.
        # cdf[i] is the cumulative probability up to edge i.
        # The mass in bin i (between edge i and i+1) is cdf[i+1] - cdf[i].
        # The provided CDF has n_points = n_bins + 1 values.
        mass_in_bin = cdf[idx + 1] - cdf[idx]
    else:
        return None

    # Compute the score based on the CDF mass at the actual values bin
    pmass = max(mass_in_bin, 1e-18)
    score = 50.0 * (math.log(pmass) - math.log(baseline_mass))

    return score


def calculate_and_print_score_from_payload(
    forecast_payload: dict, post_details: dict
) -> float | None:
    """Scores the AI forecast using the payload output instead of raw forecast for debugging."""
    question_details = post_details.get("question", {})
    q_type = question_details.get("type")
    actual = _get_actual_answer_from_details(question_details)
    print(f"forecast_payload: {forecast_payload}")
    print(f"actual: {actual}")
    if actual is None:
        print("Scoring: No actual resolution yet.")
        return None

    try:
        if q_type == "binary":
            # Extract probability from payload
            if "probability" not in forecast_payload:
                print("Scoring: Binary payload missing probability.")
                return None

            probability = float(forecast_payload["probability"])
            if not (0.0 <= probability <= 1.0):
                print(f"Scoring: Binary probability {probability} out of range [0, 1].")
                return None

            # Convert to percentage for scoring
            forecast_value = probability * 100.0
            probs = [max(0.0, 100.0 - forecast_value), max(0.0, forecast_value)]
            probs = normalize_probs(probs)

            # Resolve index: 1 for yes, 0 for no
            idx = None
            if isinstance(actual, bool):
                idx = 1 if actual else 0
            elif isinstance(actual, (int, float)):
                idx = 1 if float(actual) >= 0.5 else 0
            elif isinstance(actual, str):
                s = actual.strip().lower()
                if s in ("yes", "y", "true", "1"):
                    idx = 1
                elif s in ("no", "n", "false", "0"):
                    idx = 0

            if idx is None:
                print("Scoring: Cannot resolve binary actual answer.")
                return None

            ln_p = log_score_at_outcome(probs, idx)  # ln(p)
            if math.isnan(ln_p) or math.isinf(ln_p):
                print("Scoring: Invalid log probability.")
                return None

            # Tournament scaling: 100/ln(2) * (ln(p) - ln(0.5))
            score = float(100.0 / math.log(2.0) * (ln_p - math.log(0.5)))
            print(f"Score vs. Actual (from payload): {score:.4f}")
            return score

        if q_type == "multiple_choice":
            # Extract probabilities from payload
            if "probabilities" not in forecast_payload:
                print("Scoring: Multiple choice payload missing probabilities.")
                return None

            payload_probs = forecast_payload["probabilities"]
            if not isinstance(payload_probs, dict):
                print("Scoring: Multiple choice probabilities must be a dictionary.")
                return None

            # Get options from question details
            options_data = question_details.get("options")
            if not isinstance(options_data, list) or not options_data:
                print("Scoring: No options available for multiple choice question.")
                return None

            n = len(options_data)
            my_probs = [0.0] * n

            # Map Option_A/B/C... to positions
            for key, val in payload_probs.items():
                try:
                    ch = key.split("_")[-1]
                    idx = ord(ch.upper()) - ord("A")
                    if 0 <= idx < n:
                        my_probs[idx] = float(val)
                except (ValueError, TypeError, IndexError):
                    continue

            my_probs = normalize_probs(my_probs)

            # Resolve outcome index
            idx = None
            if isinstance(actual, int):
                idx = actual
            elif isinstance(actual, str) and isinstance(options_data, list):
                try:
                    idx = options_data.index(actual)
                except ValueError:
                    pass

            if idx is None:
                print("Scoring: Cannot resolve multiple choice actual answer.")
                return None

            ln_p = log_score_at_outcome(my_probs, idx)  # ln(p)
            if math.isnan(ln_p) or math.isinf(ln_p):
                print("Scoring: Invalid log probability.")
                return None

            # Tournament scaling: 100/ln(N) * (ln(p) - ln(1/N))
            N = max(1, len(my_probs))
            if N <= 1:
                print("Scoring: Invalid number of options.")
                return None

            score = float(100.0 / math.log(N) * (ln_p - math.log(1.0 / N)))
            print(f"Score vs. Actual (from payload): {score:.4f}")
            return score

        if q_type in ("numeric", "discrete"):
            # Extract CDF from payload
            if "continuous_cdf" not in forecast_payload:
                print("Scoring: Numeric/discrete payload missing continuous_cdf.")
                return None

            cdf = forecast_payload["continuous_cdf"]
            if not isinstance(cdf, list) or len(cdf) < 2:
                print("Scoring: Invalid CDF in payload.")
                return None

            try:
                cdf = [float(x) for x in cdf]
            except (ValueError, TypeError):
                print("Scoring: Invalid CDF values in payload.")
                return None

            score = score_continuous_mass_vs_uniform(cdf, actual, question_details)
            if score is None:
                print("Scoring: Could not compute numeric/discrete score from payload.")
                return None

            print(f"Score vs. Actual (from payload): {score:.4f}")
            return score

        print(f"Scoring: Unknown question type {q_type}")
        return None

    except Exception as e:
        print(f"Error during payload scoring: {e}")
        return None


def calculate_and_print_score(my_forecast: Any, post_details: dict) -> float | None:
    """Scores the AI forecast vs the actual resolution using score_tournament_summary logic."""
    question_details = post_details.get("question", {})
    q_type = question_details.get("type")
    actual = _get_actual_answer_from_details(question_details)
    print(f"my_forecast: {my_forecast}")
    print(f"actual: {actual}")
    if actual is None:
        print("Scoring: No actual resolution yet.")
        return None

    try:
        if q_type == "binary":
            # Handle different forecast formats for binary
            forecast_value = None
            if isinstance(my_forecast, (int, float)):
                forecast_value = float(my_forecast)
            elif isinstance(my_forecast, dict):
                if "Option_A" in my_forecast:
                    try:
                        forecast_value = float(my_forecast["Option_A"])
                    except (ValueError, TypeError):
                        print("Scoring: Invalid binary forecast format.")
                        return None
                else:
                    print("Scoring: Binary forecast missing Option_A.")
                    return None
            else:
                print("Scoring: Invalid binary forecast type.")
                return None

            # Validate forecast value
            if not (0.0 <= forecast_value <= 100.0):
                print(
                    f"Scoring: Binary forecast value {forecast_value} out of range [0, 100]."
                )
                return None

            probs = [max(0.0, 100.0 - forecast_value), max(0.0, forecast_value)]
            probs = normalize_probs(probs)

            # Resolve index: 1 for yes, 0 for no
            idx = None
            if isinstance(actual, bool):
                idx = 1 if actual else 0
            elif isinstance(actual, (int, float)):
                idx = 1 if float(actual) >= 0.5 else 0
            elif isinstance(actual, str):
                s = actual.strip().lower()
                if s in ("yes", "y", "true", "1"):
                    idx = 1
                elif s in ("no", "n", "false", "0"):
                    idx = 0

            if idx is None:
                print("Scoring: Cannot resolve binary actual answer.")
                return None

            ln_p = log_score_at_outcome(probs, idx)  # ln(p)
            if math.isnan(ln_p) or math.isinf(ln_p):
                print("Scoring: Invalid log probability.")
                return None

            # Tournament scaling: 100/ln(2) * (ln(p) - ln(0.5))
            score = float(100.0 / math.log(2.0) * (ln_p - math.log(0.5)))
            print(f"Score vs. Actual: {score:.4f}")
            return score

        if q_type == "multiple_choice":
            # Validate forecast format
            if not isinstance(my_forecast, dict):
                print("Scoring: Multiple choice forecast must be a dictionary.")
                return None

            # Get options from question details
            options_data = question_details.get("options")
            if not isinstance(options_data, list) or not options_data:
                print("Scoring: No options available for multiple choice question.")
                return None

            n = len(options_data)
            my_probs = [0.0] * n

            # Map Option_A/B/C... to positions
            for key, val in my_forecast.items():
                try:
                    ch = key.split("_")[-1]
                    idx = ord(ch.upper()) - ord("A")
                    if 0 <= idx < n:
                        my_probs[idx] = float(val)
                except (ValueError, TypeError, IndexError):
                    continue

            my_probs = normalize_probs(my_probs)

            # Resolve outcome index
            idx = None
            if isinstance(actual, int):
                idx = actual
            elif isinstance(actual, str) and isinstance(options_data, list):
                # Try match by option label name
                names: List[str] = []
                if options_data and isinstance(options_data[0], dict):
                    names = [str(o.get("name", "")) for o in options_data]
                else:
                    names = [str(o) for o in options_data]
                target = actual.strip().lower()

                # Try exact match first
                for i, name in enumerate(names):
                    if isinstance(name, str) and name.strip().lower() == target:
                        idx = i
                        break

                # If no exact match, try partial matching
                if idx is None:
                    for i, name in enumerate(names):
                        if isinstance(name, str) and (
                            target in name.lower() or name.lower() in target
                        ):
                            idx = i
                            break

            if idx is None:
                print("Scoring: Cannot resolve multiple choice actual answer.")
                return None

            ln_p = log_score_at_outcome(my_probs, idx)  # ln(p)
            if math.isnan(ln_p) or math.isinf(ln_p):
                print("Scoring: Invalid log probability.")
                return None

            # Tournament scaling: 100/ln(N) * (ln(p) - ln(1/N))
            N = max(1, len(my_probs))
            if N <= 1:
                print("Scoring: Invalid number of options.")
                return None

            score = float(100.0 / math.log(N) * (ln_p - math.log(1.0 / N)))
            print(f"Score vs. Actual: {score:.4f}")
            return score

        if q_type in ("numeric", "discrete"):
            # Validate forecast format
            if not isinstance(my_forecast, (list, dict)):
                print(
                    "Scoring: Numeric/discrete forecast must be a list (CDF) or dict (percentiles)."
                )
                return None

            cdf: Optional[List[float]] = None
            if isinstance(my_forecast, list):
                # Validate CDF list
                try:
                    cdf = [float(x) for x in my_forecast]
                    if len(cdf) < 2:
                        print("Scoring: CDF must have at least 2 points.")
                        return None
                except (ValueError, TypeError):
                    print("Scoring: Invalid CDF values.")
                    return None
            elif isinstance(my_forecast, dict):
                # Convert percentiles to CDF
                try:
                    cdf = percentiles_to_cdf(my_forecast, question_details)
                except Exception as e:
                    print(f"Scoring: Failed to convert percentiles to CDF: {e}")
                    return None

            if not cdf or len(cdf) < 2:
                print(
                    "Scoring: Invalid numeric/discrete forecast (need CDF list or percentiles dict)."
                )
                return None

            score = score_continuous_mass_vs_uniform(cdf, actual, question_details)
            if score is None:
                print("Scoring: Could not compute numeric/discrete score.")
                return None

            print(f"Score vs. Actual: {score:.4f}")
            return score

        print(f"Scoring: Unknown question type {q_type}")
        return None

    except Exception as e:
        print(f"Error during scoring: {e}")
        return None


def transform_score_to_0_1(raw_score, question_type):
    """Transform raw score to 0-1 scale using the bounds provided by user"""
    if raw_score is None:
        return None

    # Bounds from user specification
    bounds = {
        "binary": {"best": 99.9, "worst": -897, "median": 17, "average": 13},
        "multiple_choice": {
            "best": 99.9,
            "worst": -232,
            "median": None,
            "average": None,
        },
        "continuous": {"best": 183, "worst": -230, "median": 14, "average": 13},
        "numeric": {"best": 183, "worst": -230, "median": 14, "average": 13},
        "discrete": {"best": 183, "worst": -230, "median": 14, "average": 13},
    }

    if question_type not in bounds:
        return 0

    bound = bounds[question_type]
    best = bound["best"]
    worst = bound["worst"]

    # Transform to 0-1 scale: (score - worst) / (best - worst)
    # transformed = (raw_score - worst) / (best - worst)
    transformed = None
    if raw_score > 0:
        transformed = (raw_score / best) * 0.5 + 0.5
    else:
        transformed = ((raw_score - worst) / (0 - worst)) * 0.5

    # Clamp to [0, 1]
    transformed = max(0.0, min(1.0, transformed))

    return transformed


def _get_comm_forecast(
    item: Dict[str, Any],
) -> Tuple[Optional[List[float]], Optional[Dict[str, Any]]]:
    comm_old = item.get("community_forecast")
    if isinstance(comm_old, dict):
        raw = comm_old.get("raw")
        fv = None
        if isinstance(raw, dict) and isinstance(raw.get("forecast_values"), list):
            fv = raw.get("forecast_values")
        elif isinstance(comm_old.get("forecast_values"), list):
            fv = comm_old.get("forecast_values")
        return (fv, raw if isinstance(raw, dict) else None)

    q = item.get("question")
    if isinstance(q, dict):
        aggs = (
            q.get("aggregations") if isinstance(q.get("aggregations"), dict) else None
        )
        if isinstance(aggs, dict):
            latest = (
                aggs.get("recency_weighted", {}).get("latest")
                if isinstance(aggs.get("recency_weighted"), dict)
                else None
            )
            if isinstance(latest, dict):
                fv = (
                    latest.get("forecast_values")
                    if isinstance(latest.get("forecast_values"), list)
                    else None
                )
                return (fv, latest)

    # Fallback: deep search
    def _find_forecast_values(obj: Any) -> Optional[Tuple[List[float], Dict[str, Any]]]:
        if isinstance(obj, dict):
            if isinstance(obj.get("forecast_values"), list):
                return (obj.get("forecast_values"), obj)
            for v in obj.values():
                res = _find_forecast_values(v)
                if res:
                    return res
        elif isinstance(obj, list):
            for v in obj:
                res = _find_forecast_values(v)
                if res:
                    return res
        return None

    found = _find_forecast_values(item)
    return found if found else (None, None)


def _get_histogram(raw: Dict[str, Any]) -> Optional[List[float]]:
    hist = raw.get("histogram")
    if isinstance(hist, list) and hist:
        if isinstance(hist[0], list):
            return [float(x) for x in hist[0]]
        if all(isinstance(x, (int, float)) for x in hist):
            return [float(x) for x in hist]
    return None


def _get_intervals(
    raw: Dict[str, Any],
) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    lbs = raw.get("interval_lower_bounds")
    ubs = raw.get("interval_upper_bounds")
    fvs = raw.get("forecast_values")
    if not (isinstance(lbs, list) and isinstance(ubs, list) and isinstance(fvs, list)):
        return None
    if len(lbs) == 1 and isinstance(lbs[0], list):
        lbs = lbs[0]
    if len(ubs) == 1 and isinstance(ubs[0], list):
        ubs = ubs[0]
    if len(fvs) == 1 and isinstance(fvs[0], list):
        fvs = fvs[0]
    if not (len(lbs) == len(ubs) == len(fvs) and len(fvs) > 0):
        return None
    try:
        lb = np.asarray([float(x) for x in lbs], dtype=float)
        ub = np.asarray([float(x) for x in ubs], dtype=float)
        pm = np.asarray([max(float(x), 0.0) for x in fvs], dtype=float)
    except Exception:
        return None
    width = ub - lb
    if np.any(width <= 0):
        return None
    s = pm.sum()
    if s <= 0:
        return None
    pm = pm / s
    return (lb, ub, pm)


def _get_edges_from_scaling_or_centers(
    item: Dict[str, Any], n_bins: int, raw: Dict[str, Any]
) -> Optional[np.ndarray]:
    scaling = _get_scaling(item)
    # Debug availability
    try:
        title = item.get("title") or (item.get("question") or {}).get("title")
        rmin_dbg = scaling.get("range_min")
        rmax_dbg = scaling.get("range_max")
        cr_dbg = scaling.get("continuous_range")
        centers_dbg = raw.get("centers")
        print(
            "[EDGES DEBUG] title=",
            title,
            "n_bins=",
            n_bins,
            "range_min=",
            rmin_dbg,
            "range_max=",
            rmax_dbg,
            "has_continuous_range=",
            isinstance(cr_dbg, list),
            "len_continuous_range=",
            (len(cr_dbg) if isinstance(cr_dbg, list) else None),
            "has_centers=",
            isinstance(centers_dbg, list),
            "len_centers=",
            (len(centers_dbg) if isinstance(centers_dbg, list) else None),
        )
    except Exception:
        pass

    cr = scaling.get("continuous_range")
    if isinstance(cr, list) and len(cr) == n_bins + 1:
        try:
            edges = np.asarray([float(x) for x in cr], dtype=float)
            print(
                "[EDGES DEBUG] source=continuous_range first=",
                float(edges[0]),
                "last=",
                float(edges[-1]),
                "count=",
                len(edges),
            )
            return edges
        except Exception:
            pass

    centers = raw.get("centers")
    if isinstance(centers, list) and len(centers) == n_bins:
        try:
            c = np.asarray([float(x) for x in centers], dtype=float)
            mids = (c[:-1] + c[1:]) / 2.0
            edges = np.empty(n_bins + 1, dtype=float)
            edges[1:-1] = mids
            rmin = scaling.get("range_min")
            rmax = scaling.get("range_max")
            if rmin is None or rmax is None:
                left_gap = c[1] - c[0]
                right_gap = c[-1] - c[-2]
                edges[0] = c[0] - left_gap / 2.0
                edges[-1] = c[-1] + right_gap / 2.0
            else:
                edges[0] = float(rmin)
                edges[-1] = float(rmax)
            print(
                "[EDGES DEBUG] source=centers first=",
                float(edges[0]),
                "last=",
                float(edges[-1]),
                "count=",
                len(edges),
            )
            return edges
        except Exception:
            pass

    rmin = scaling.get("range_min")
    rmax = scaling.get("range_max")
    if rmin is None or rmax is None:
        return None
    try:
        rmin = float(rmin)
        rmax = float(rmax)
        edges = np.linspace(rmin, rmax, n_bins + 1, dtype=float)
        print(
            "[EDGES DEBUG] source=uniform first=",
            float(edges[0]),
            "last=",
            float(edges[-1]),
            "count=",
            len(edges),
        )
        return edges
    except Exception:
        return None


def _apply_pdf_floor(pdf_raw: float, floor_height: float = 0.01) -> float:
    return max(pdf_raw + floor_height, 1e-18)


def _cdf_edges(
    item: Dict[str, Any], raw: Dict[str, Any]
) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    cdf_list = raw.get("forecast_values")
    if not isinstance(cdf_list, list) or len(cdf_list) < 2:
        return None
    pmass = _cdf_to_pmass(cdf_list)
    if pmass is None:
        return None
    edges = _get_edges_from_scaling_or_centers(item, len(pmass), raw)
    if edges is None or len(edges) != len(pmass) + 1:
        return None
    return (edges, pmass)


def grade(sample, item):
    # Extract forecast from completion
    try:
        print(" Grading completion...")
        extracted_forecast = None
        question_data = item
        completion = sample.get("output_text", "")
        question_type = item.get("question", {}).get("type", "unknown")
        actual_answer = item.get("actual_answer", "unknown")

        # Debug prints removed for cleaner output

        # Simple extraction logic for testing - no fallbacks
        if question_type == "binary":
            # Look for percentage in <answer> tags only
            import re

            answer_match = re.search(
                r"<answer>(\d+(?:\.\d+)?)%</answer>", completion, re.IGNORECASE
            )
            if answer_match:
                extracted_forecast = float(answer_match.group(1)) / 100.0
                print(f" DEBUG - Extracted Forecast: {extracted_forecast}")
            else:
                print(" DEBUG - Extracted Forecast: None (no <answer> tags found)")

        elif question_type == "multiple_choice":
            # Look for Option_A, Option_B, etc. in <answer> tags only
            import re

            option_pattern = r"Option_([A-Z]):\s*(\d+(?:\.\d+)?)%"
            matches = re.findall(option_pattern, completion, re.IGNORECASE)
            if matches:
                extracted_forecast = {}
                for option, prob in matches:
                    extracted_forecast[option] = float(prob) / 100.0
                print(f" DEBUG - Extracted Forecast: {extracted_forecast}")
            else:
                print(" DEBUG - Extracted Forecast: None (no Option_X format found)")

        elif question_type in ("numeric", "discrete", "continuous"):
            # Look for percentile format in <answer> tags only
            import re

            # First check if there are <answer> tags
            answer_section = re.search(
                r"<answer>(.*?)</answer>", completion, re.IGNORECASE | re.DOTALL
            )
            if answer_section:
                answer_content = answer_section.group(1)
                percentile_pattern = r"Percentile\s+(\d+):\s*(\d+(?:\.\d+)?)"
                matches = re.findall(percentile_pattern, answer_content, re.IGNORECASE)
                if matches:
                    extracted_forecast = {}
                    for pct, val in matches:
                        extracted_forecast[int(pct)] = float(val)
                    print(f" DEBUG - Extracted Forecast: {extracted_forecast}")
                else:
                    print(
                        " DEBUG - Extracted Forecast: None (no percentile format in <answer> tags)"
                    )
            else:
                print(" DEBUG - Extracted Forecast: None (no <answer> tags found)")

        print("extracted_forecast: ", extracted_forecast)
        print("actual_answer: ", actual_answer)

        if extracted_forecast is not None:
            # Prepare the forecast in the correct format for scoring
            print("question: ", item["question"])

            # Set up the question details for scoring
            question_details = {
                "question": item.get("question", {}),
                "type": question_type,
                "actual_answer": actual_answer,
            }

            # Format forecast based on question type
            if question_type in ["numeric", "discrete", "continuous"]:
                # Convert percentile keys to p10, p20, etc. format
                formatted_forecast = {}
                for key in extracted_forecast.keys():
                    formatted_forecast[f"p{key}"] = extracted_forecast[key]
                # Add scaling information
                if "scaling" in item:
                    question_details["question"]["scaling"] = item["scaling"]

                # Convert percentiles to CDF and validate/fix it
                print(" Converting percentiles to CDF and validating...")
                try:
                    cdf = percentiles_to_cdf(formatted_forecast, question_details)
                    print(f" Original CDF length: {len(cdf)}")

                    # Validate the CDF
                    is_valid, errors = validate_cdf_metaculus_requirements(
                        cdf, question_details
                    )
                    print(f"check CDF validation: {'PASS' if is_valid else 'FAIL'}")
                    if not is_valid:
                        print(
                            f"ex CDF validation errors: {errors[:3]}..."
                        )  # Show first 3 errors

                        # Fix the CDF
                        print(" Fixing CDF to meet Metaculus requirements...")
                        fixed_cdf = fix_cdf_for_metaculus(cdf, question_details)

                        # Validate the fixed CDF
                        is_fixed_valid, fixed_errors = (
                            validate_cdf_metaculus_requirements(
                                fixed_cdf, question_details
                            )
                        )
                        print(
                            f"check Fixed CDF validation: {'PASS' if is_fixed_valid else 'FAIL'}"
                        )
                        if not is_fixed_valid:
                            print(
                                f"ex Fixed CDF still has errors: {fixed_errors[:3]}..."
                            )

                        # Use the fixed CDF
                        cdf = fixed_cdf
                        print(f" Using fixed CDF with length: {len(cdf)}")
                    else:
                        print("check CDF is already valid, no fixing needed")

                    # Print CDF details for debugging
                    print(" CDF Details:")
                    print(f"  - Length: {len(cdf)}")
                    print(f"  - Min value: {min(cdf):.6f}")
                    print(f"  - Max value: {max(cdf):.6f}")

                    # Get bound information from question details
                    q = question_details.get("question", {})
                    open_lower_bound = q.get("open_lower_bound", False)
                    open_upper_bound = q.get("open_upper_bound", False)

                    # Check if bounds are open and warn if CDF doesn"t start/end at expected values
                    if open_lower_bound and min(cdf) >= 0.0:
                        print(
                            f"  -   Open lower bound but CDF starts at {min(cdf):.6f} (should be < 0.0)"
                        )
                    elif not open_lower_bound and min(cdf) != 0.0:
                        print(
                            f"  -   Closed lower bound but CDF starts at {min(cdf):.6f} (should be 0.0)"
                        )
                    else:
                        print(
                            f"  - check Lower bound handling: {'Open' if open_lower_bound else 'Closed'}"
                        )

                    if open_upper_bound and max(cdf) <= 1.0:
                        print(
                            f"  -   Open upper bound but CDF ends at {max(cdf):.6f} (should be > 1.0)"
                        )
                    elif not open_upper_bound and max(cdf) != 1.0:
                        print(
                            f"  -   Closed upper bound but CDF ends at {max(cdf):.6f} (should be 1.0)"
                        )
                    else:
                        print(
                            f"  - check Upper bound handling: {'Open' if open_upper_bound else 'Closed'}"
                        )

                    # Calculate step sizes
                    if len(cdf) > 1:
                        steps = [cdf[i] - cdf[i - 1] for i in range(1, len(cdf))]
                        min_step = min(steps)
                        max_step = max(steps)
                        print(f"  - Step size range: [{min_step:.6f}, {max_step:.6f}]")
                        print(
                            f"  - Min step meets requirement (≥5e-05): {'check' if min_step >= 5e-05 else 'ex'}"
                        )
                        print(
                            f"  - Max step meets requirement (≤0.59): {'check' if max_step <= 0.59 else 'ex'}"
                        )

                    # Use the validated/fixed CDF for scoring
                    formatted_forecast = cdf

                except Exception as e:
                    print(f"ex Error in CDF conversion/validation: {e}")
                    # Fall back to original format
                    pass

            elif question_type == "multiple_choice":
                # Convert to Option_A, Option_B format with percentages (0-100)
                formatted_forecast = {
                    f"Option_{key}": value * 100
                    for key, value in extracted_forecast.items()
                }
                # Add options information
                if "options" in item:
                    question_details["question"]["options"] = item["options"]

            elif question_type == "binary":
                # Binary forecast needs to be converted from probability (0-1) to percentage (0-100)
                formatted_forecast = extracted_forecast * 100

            # Calculate raw score using existing scoring function
            raw_score = calculate_and_print_score(formatted_forecast, question_details)

            # Check if scoring function returned None (e.g., for binary answers in numeric questions)
            if raw_score is None:
                print("Scoring function returned None, returning 0.5")
                return 0.5

            # use transform_score_to_0_1
            utils_score = transform_score_to_0_1(raw_score, question_type)
            return utils_score
        else:
            print("No forecast extracted")
            return 0.5
    except Exception as e:
        print(f"Error during grading: {e}")
        return 0.5

'''
