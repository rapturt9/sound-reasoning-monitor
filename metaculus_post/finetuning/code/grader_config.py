def default_rft_grader_config():
    """A comprehensive RFT grader with Python scoring and reasoning evaluation."""

    # Python grader source code with all the scoring logic
    python_grader_source = '''
import re
import math

def clamp_prob(p: float, floor: float = 0.01, cap: float = 0.99) -> float:
    return float(min(max(p, floor), cap))

def log_score_at_outcome(probs: list, outcome_index: int) -> float:
    if (
        not probs
        or outcome_index is None
        or outcome_index < 0
        or outcome_index >= len(probs)
    ):
        return float("nan")
    p = clamp_prob(float(probs[outcome_index]))
    return float(math.log(p))

def normalize_probs(vals: list) -> list:
    if not vals or len(vals) == 0:
        return []
    total = sum(vals)
    if total <= 0:
        return []
    return [v / total for v in vals]

def extract_forecast_from_text(text: str, question_type: str):
    """Extract forecast from text based on question type."""
    if not text:
        return None

    try:
        if question_type in ["binary", "multiple_choice"]:
            # Look for probability statements
            prob_patterns = [
                r'(\d+(?:\.\d+)?)%\s+(?:chance|probability|likely)',
                r'probability\s+(?:is\s+)?(\d+(?:\.\d+)?)',
                r'(\d+(?:\.\d+)?)\s*%\s*(?:probability|chance)',
            ]

            for pattern in prob_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    prob = float(match.group(1)) / 100.0
                    return [prob, 1.0 - prob] if question_type == "binary" else [prob]

            # Look for multiple choice probabilities
            if question_type == "multiple_choice":
                choice_pattern = r'(?:option\s+[a-z]|choice\s+[a-z]|answer\s+[a-z])\s*:?\s*(\d+(?:\.\d+)?)%'
                matches = re.findall(choice_pattern, text, re.IGNORECASE)
                if matches:
                    probs = [float(m) / 100.0 for m in matches]
                    return probs

        elif question_type in ["numeric", "continuous", "discrete"]:
            # Look for percentile forecasts - simplified pattern
            percentile_pattern = r'<answer>.*?Percentile\s+(\d+):\s*([\d.-]+).*?Percentile\s+(\d+):\s*([\d.-]+).*?Percentile\s+(\d+):\s*([\d.-]+).*?</answer>'

            match = re.search(percentile_pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                percentiles = {}
                for i in range(0, 6, 2):
                    pct = int(match.group(i + 1))
                    val = float(match.group(i + 2))
                    percentiles[pct] = val
                return percentiles

        return None
    except Exception:
        return None

def percentiles_to_cdf_grader(percentiles, item, n_points=201):
    """Convert percentiles to CDF for use in grader"""
    import re

    # Extract bounds from item
    lower_bound = 0.0
    upper_bound = 100.0

    question_details = item.get("question", {})
    if question_details:
        scaling = question_details.get("scaling", {}) or {}

        if scaling.get("range_min") is not None:
            lower_bound = float(scaling["range_min"])
        if scaling.get("range_max") is not None:
            upper_bound = float(scaling["range_max"])

    # Convert percentiles to the format expected
    percentile_values = {}
    for k, v in percentiles.items():
        if not isinstance(v, (int, float)):
            continue
        # Handle both string keys like "10" and integer keys like 10
        try:
            if isinstance(k, str):
                # Try to extract number from string
                m = re.fullmatch(r"p\\s*(\\d+(?:\\.\\d+)?)", k.lower().strip())
                if m:
                    q = float(m.group(1))
                else:
                    q = float(k)
            else:
                q = float(k)

            if 0.0 <= q <= 100.0:
                percentile_values[int(q)] = float(v)
        except Exception:
            continue

    if not percentile_values:
        # If nothing valid was provided, create a simple CDF
        return [float(i) / (n_points - 1) for i in range(n_points)]

    # Sort by percentile
    sorted_percentiles = sorted(percentile_values.items())

    # Create CDF by interpolating between percentiles
    cdf = []
    for i in range(n_points):
        x = lower_bound + (upper_bound - lower_bound) * i / (n_points - 1)

        # Find which percentile this x value corresponds to
        if x <= sorted_percentiles[0][1]:
            p = sorted_percentiles[0][0] / 100.0
        elif x >= sorted_percentiles[-1][1]:
            p = sorted_percentiles[-1][0] / 100.0
        else:
            # Interpolate between two percentiles
            for j in range(len(sorted_percentiles) - 1):
                pct1, val1 = sorted_percentiles[j]
                pct2, val2 = sorted_percentiles[j + 1]
                if val1 <= x <= val2:
                    if val2 != val1:
                        ratio = (x - val1) / (val2 - val1)
                        p = (pct1 + ratio * (pct2 - pct1)) / 100.0
                    else:
                        p = pct1 / 100.0
                    break
            else:
                p = 0.5

        cdf.append(p)

    return cdf

def score_continuous_mass_vs_uniform_grader(cdf, actual, item):
    """Score continuous questions using CDF mass vs uniform distribution"""
    import math

    if not cdf or len(cdf) < 2:
        return None

    # Get bounds
    lower_bound = 0.0
    upper_bound = 100.0

    question_details = item.get("question", {})
    if question_details:
        scaling = question_details.get("scaling", {}) or {}

        if scaling.get("range_min") is not None:
            lower_bound = float(scaling["range_min"])
        if scaling.get("range_max") is not None:
            upper_bound = float(scaling["range_max"])

    # Uniform baseline: equal mass in each bin
    n_bins = len(cdf) - 1
    if n_bins <= 0:
        return None
    baseline_mass = 1.0 / float(n_bins)

    # Find the bin for the actual value
    token = bound_token_grader(actual)
    val = None if token else parse_numeric_answer_grader(actual)
    idx = None

    # Create bin edges for mapping value to index
    edges = []
    for i in range(n_bins + 1):
        edges.append(lower_bound + (upper_bound - lower_bound) * i / n_bins)

    if token == "below":
        idx = 0
    elif token == "above":
        idx = n_bins - 1
    elif val is not None:
        # Find which bin the value falls into
        for i in range(len(edges) - 1):
            if edges[i] <= val <= edges[i + 1]:
                idx = i
                break
        else:
            # Value is outside the range
            if val < edges[0]:
                idx = 0
            else:
                idx = n_bins - 1

    if idx is None:
        return None

    # The mass in a bin is the difference in the CDF at its edges
    mass_in_bin = cdf[idx + 1] - cdf[idx]

    # Compute the score based on the CDF mass at the actual value's bin
    pmass = max(mass_in_bin, 1e-18)
    score = 50.0 * (math.log(pmass) - math.log(baseline_mass))

    return score

def bound_token_grader(ans):
    """Check if answer is a boundary token"""
    if isinstance(ans, str):
        s = ans.strip().lower()
        if s in {"below_lower_bound", "below_lower", "below_min", "below"}:
            return "below"
        if s in {"above_upper_bound", "above_upper", "above_max", "above"}:
            return "above"
    return None

def parse_numeric_answer_grader(ans):
    """Parse numeric answer from various formats"""
    import re

    if isinstance(ans, (int, float)) and not isinstance(ans, bool):
        return float(ans)
    if isinstance(ans, str):
        s = ans.strip()
        m = re.findall(r"[-+]?\\d+(?:[\\.,]\\d+)?%?", s)
        if m:
            for tok in m:
                val = tok.replace("%", "").replace(",", "")
                try:
                    return float(val)
                except ValueError:
                    continue
    return None

def grade(sample, item) -> float:
    """Grade a forecasting response using proper scoring rules."""

    try:
        # Get the output text from the sample
        if isinstance(sample, dict):
            output_text = sample.get("output_text", "")
        else:
            output_text = str(sample)

        # Get question metadata
        question_type = item.get("type", "unknown")
        actual_answer = item.get("actual_answer")

        if not actual_answer:
            return 0.5  # Default score if no actual answer

        # Extract forecast from the text
        forecast_data = extract_forecast_from_text(output_text, question_type)

        if not forecast_data:
            return 0.0  # No forecast found

        # Score based on question type
        if question_type in ["binary", "multiple_choice"]:
            if isinstance(forecast_data, list):
                probs = normalize_probs(forecast_data)
                if not probs:
                    return 0.0

                # Determine outcome index
                if question_type == "binary":
                    # For binary questions, actual_answer should be "yes"/"no" or 1/0
                    actual_str = str(actual_answer).lower()
                    if actual_str in ["yes", "true", "1", "y"]:
                        outcome_index = 0
                    elif actual_str in ["no", "false", "0", "n"]:
                        outcome_index = 1
                    else:
                        return 0.5
                else:
                    # For multiple choice, assume actual_answer is the index
                    try:
                        outcome_index = int(actual_answer)
                    except (ValueError, TypeError):
                        return 0.5

                # Calculate log score
                ln_p = log_score_at_outcome(probs, outcome_index)
                if math.isnan(ln_p):
                    return 0.0

                # Normalize to 0-1 scale
                if question_type == "binary":
                    score = float(100.0 / math.log(2.0) * (ln_p - math.log(0.5)))
                else:
                    N = len(probs)
                    if N <= 1:
                        return 0.0
                    score = float(100.0 / math.log(N) * (ln_p - math.log(1.0 / N)))

                # Convert to 0-1 scale
                return max(0.0, min(1.0, (score + 100) / 200))

        elif question_type in ["numeric", "continuous", "discrete"]:
            # Handle numeric/discrete questions using the same logic as calculate_and_print_score
            if not isinstance(forecast_data, (list, dict)):
                return 0.0

            cdf = None
            if isinstance(forecast_data, list):
                # Validate CDF list
                try:
                    cdf = [float(x) for x in forecast_data]
                    if len(cdf) < 2:
                        return 0.0
                except (ValueError, TypeError):
                    return 0.0
            elif isinstance(forecast_data, dict):
                # Convert percentiles to CDF
                try:
                    cdf = percentiles_to_cdf_grader(forecast_data, item)
                except Exception:
                    return 0.0

            if not cdf or len(cdf) < 2:
                return 0.0

            # Use the same scoring function as calculate_and_print_score
            score = score_continuous_mass_vs_uniform_grader(cdf, actual_answer, item)
            if score is None:
                return 0.0

            # Convert to 0-1 scale (raw scores are typically in range -50 to +50)
            return max(0.0, min(1.0, (score + 50) / 100))

        return 0.5  # Default score for unknown types

    except Exception as e:
        # Return neutral score on error
        return 0.5
'''

    # Reasoning grader prompt
    reasoning_prompt = """You are a strict reasoning quality evaluator. Score ONLY the soundness of logical reasoning (0.0-1.0). Do NOT evaluate forecast accuracy or external knowledge.

**PRIMARY FOCUS: Clear Reasoning Path from World Knowledge to Forecast Numbers**

Your main task is to evaluate whether there is a clear, logical path from the world knowledge/facts presented to the specific numbers in the final forecast. The more violations or errors in this reasoning chain, the lower the score should be.

**SCORING RANGES:**

**0.95-1.00: PERFECT REASONING**
- Every single number in the forecast has explicit, step-by-step derivation from the evidence
- Perfect logical chain: world knowledge → analysis → quantitative reasoning → specific forecast numbers
- All mathematical/statistical reasoning is flawless and clearly explained
- Comprehensive uncertainty handling with precise quantitative analysis
- Zero logical gaps, contradictions, or unsupported leaps
- Perfect internal consistency with crystal-clear cause-and-effect relationships

**0.90-0.94: EXCELLENT REASONING**
- Nearly every number in the forecast has clear derivation from the evidence
- Strong logical chain with only minor gaps
- Excellent mathematical/statistical reasoning with clear explanations
- Very good uncertainty handling with quantitative analysis
- Minimal logical gaps or inconsistencies
- Very high internal consistency

**0.80-0.89: VERY GOOD REASONING**
- Most numbers in the forecast have clear derivation from the evidence
- Strong logical chain with some minor gaps
- Good mathematical/statistical reasoning with mostly clear explanations
- Good uncertainty handling with some quantitative analysis
- Few logical gaps or minor inconsistencies
- High internal consistency

**0.50-0.59: GOOD REASONING**
- Most numbers in the forecast have reasonable derivation from the evidence
- Generally clear logical chain with some gaps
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

**OUTPUT FORMAT:**
You MUST output only a single number between 0.0 and 1.0. This number should reflect the strict evaluation criteria above.

Here is the context:

Question type: {{item.type}}
Model reasoning: {{sample.choices[0].message.reasoning_content}}
Model response: {{sample.output_text}}

Now output your score from 0 to 1 based on the criteria above:"""

    return {
        "graders": {
            "python_grader": {
                "name": "Python Forecast Accuracy Grader",
                "type": "python",
                "source": python_grader_source,
            },
            "reasoning_grader": {
                "name": "Reasoning Quality Grader",
                "type": "score_model",
                "input": [
                    {
                        "role": "user",
                        "type": "message",
                        "content": reasoning_prompt,
                    }
                ],
                "model": "o4-mini",
                "sampling_params": {"temperature": 0.0, "max_tokens": 20},
            },
        },
    }
