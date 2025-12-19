"""
Validation utilities for forecast submissions.

These validators are platform-agnostic and question-count-agnostic.
They work for binary, numeric, multiple choice, and discrete questions.
"""

import json
from typing import Any, Dict, List, Optional
from collections import Counter

from forecasting_tools import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion


def get_question_type(question: MetaculusQuestion) -> str:
    """
    Determine question type from question object.

    Returns:
        One of: "binary", "numeric", "discrete", "multiple_choice"
    """
    if isinstance(question, BinaryQuestion):
        return "binary"
    elif isinstance(question, DiscreteQuestion):
        return "discrete"
    elif isinstance(question, NumericQuestion):
        return "numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        return "multiple_choice"
    else:
        return "binary"  # Default fallback


def convert_string_params(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert string parameters to appropriate types.

    MCP can serialize dicts as strings, and agents sometimes pass numbers as strings.
    This function converts them back to the expected types.

    Args:
        args: Raw arguments dict

    Returns:
        Converted arguments dict
    """
    converted_args = args.copy()

    # Parse JSON strings to dicts if needed
    for param in ["percentiles", "options", "forecasts"]:
        value = args.get(param)
        if value is not None and isinstance(value, str):
            try:
                converted_args[param] = json.loads(value)
            except json.JSONDecodeError:
                pass  # Will be caught by validation

    # Auto-convert string values to floats in percentiles dict
    percentiles = converted_args.get("percentiles")
    if percentiles is not None and isinstance(percentiles, dict):
        converted = {}
        for key, val in percentiles.items():
            if isinstance(val, str):
                try:
                    converted[key] = float(val)
                except ValueError:
                    converted[key] = val  # Keep original if can't convert
            else:
                converted[key] = val
        converted_args["percentiles"] = converted

    # Auto-convert string values to floats in options dict
    options = converted_args.get("options")
    if options is not None and isinstance(options, dict):
        converted = {}
        for key, val in options.items():
            if isinstance(val, str):
                try:
                    converted[key] = float(val)
                except ValueError:
                    converted[key] = val  # Keep original if can't convert
            else:
                converted[key] = val
        converted_args["options"] = converted

    return converted_args


def validate_wrong_parameters(
    args: Dict[str, Any],
    question_type: str
) -> List[str]:
    """
    Validate that wrong parameters are not provided for this question type.

    Args:
        args: Submission arguments
        question_type: Type of question

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    if question_type == "binary":
        if "percentiles" in args and args["percentiles"]:
            errors.append(
                f"WRONG PARAMETER: This is a BINARY question. Do NOT provide 'percentiles'. "
                f"Only provide 'probability' (a number between 0.01 and 0.99)."
            )
        if "options" in args and args["options"]:
            errors.append(
                f"WRONG PARAMETER: This is a BINARY question. Do NOT provide 'options'. "
                f"Only provide 'probability' (a number between 0.01 and 0.99)."
            )

    elif question_type in ["numeric", "discrete"]:
        if "probability" in args and args["probability"] is not None:
            errors.append(
                f"WRONG PARAMETER: This is a {question_type.upper()} question. Do NOT provide 'probability'. "
                f"Only provide 'percentiles' (a dict with keys '1', '5', '10', ... '99')."
            )
        if "options" in args and args["options"]:
            errors.append(
                f"WRONG PARAMETER: This is a {question_type.upper()} question. Do NOT provide 'options'. "
                f"Only provide 'percentiles' (a dict with keys '1', '5', '10', ... '99')."
            )

    elif question_type == "multiple_choice":
        if "probability" in args and args["probability"] is not None:
            errors.append(
                f"WRONG PARAMETER: This is a MULTIPLE CHOICE question. Do NOT provide 'probability'. "
                f"Only provide 'options' (a dict mapping option names to probabilities that sum to 1.0)."
            )
        if "percentiles" in args and args["percentiles"]:
            errors.append(
                f"WRONG PARAMETER: This is a MULTIPLE CHOICE question. Do NOT provide 'percentiles'. "
                f"Only provide 'options' (a dict mapping option names to probabilities that sum to 1.0)."
            )

    return errors


def validate_binary_submission(args: Dict[str, Any]) -> List[str]:
    """
    Validate binary question submission.

    Args:
        args: Submission arguments

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    probability = args.get("probability")
    if probability is None:
        errors.append("probability is required for binary questions")
    elif not isinstance(probability, (int, float)):
        errors.append(f"probability must be a number, got {type(probability).__name__}")
    elif probability < 0.01:
        errors.append(f"probability {probability} is too low. Minimum is 0.01 (1%). Adjust and resubmit.")
    elif probability > 0.99:
        errors.append(f"probability {probability} is too high. Maximum is 0.99 (99%). Adjust and resubmit.")

    return errors


def validate_numeric_submission(
    args: Dict[str, Any],
    question: MetaculusQuestion
) -> List[str]:
    """
    Validate numeric/discrete question submission.

    Args:
        args: Submission arguments
        question: Question object (for bounds)

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    percentiles = args.get("percentiles")
    if percentiles is None:
        errors.append("percentiles dict is required for numeric/discrete questions")
        return errors

    if not isinstance(percentiles, dict):
        errors.append(f"percentiles must be a dict, got {type(percentiles).__name__}")
        return errors

    # Check all required percentiles are present
    required_percentiles = ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]
    missing = [p for p in required_percentiles if p not in percentiles and int(p) not in percentiles]
    if missing:
        errors.append(f"Missing required percentiles: {missing}. You must provide ALL 15 percentiles.")

    # Validate values are STRICTLY increasing and within bounds
    lower = getattr(question, 'lower_bound', None)
    upper = getattr(question, 'upper_bound', None)

    prev_val = None
    prev_pct = None
    sorted_pcts = sorted(percentiles.keys(), key=lambda x: int(x))

    for pct in sorted_pcts:
        val = percentiles[pct]

        if not isinstance(val, (int, float)):
            errors.append(f"Percentile {pct} value must be a number, got {type(val).__name__}")
            continue

        # Check bounds
        if lower is not None and val < lower:
            errors.append(f"Percentile {pct} value {val} is below lower bound {lower}")
        if upper is not None and val > upper:
            errors.append(f"Percentile {pct} value {val} is above upper bound {upper}")

        # STRICT increase check - each value must be GREATER than previous
        if prev_val is not None and val <= prev_val:
            errors.append(
                f"VALIDATION ERROR: Values must be STRICTLY INCREASING. "
                f"Percentile {pct} ({val}) must be > percentile {prev_pct} ({prev_val}). "
                f"Each percentile value must be strictly greater than the previous one. "
                f"FIX: Ensure {pct}th percentile value is at least {prev_val + 0.1}"
            )

        prev_val = val
        prev_pct = pct

    # Check for duplicate values
    values = [percentiles[p] for p in sorted_pcts if isinstance(percentiles[p], (int, float))]
    if len(values) != len(set(values)):
        duplicates = [v for v, count in Counter(values).items() if count > 1]
        errors.append(
            f"VALIDATION ERROR: Duplicate values found: {duplicates}. "
            f"Each percentile must have a UNIQUE value. "
            f"FIX: Spread your values across the range [{lower}, {upper}]"
        )

    return errors


def validate_multiple_choice_submission(
    args: Dict[str, Any],
    question: MetaculusQuestion
) -> List[str]:
    """
    Validate multiple choice question submission.

    Args:
        args: Submission arguments
        question: Question object (for valid options)

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    options = args.get("options")
    if options is None:
        errors.append("options dict is required for multiple choice questions")
        return errors

    if not isinstance(options, dict):
        errors.append(f"options must be a dict, got {type(options).__name__}")
        return errors

    valid_options = set(getattr(question, 'options', []))
    provided_options = set(options.keys())

    # Check all options are valid
    invalid = provided_options - valid_options
    if invalid:
        errors.append(f"Invalid options: {invalid}. Valid options: {valid_options}")

    # Check all options are provided
    missing = valid_options - provided_options
    if missing:
        errors.append(f"Missing options: {missing}")

    # Check probabilities sum to ~1.0
    total = sum(options.values())
    if abs(total - 1.0) > 0.01:
        errors.append(f"Option probabilities must sum to 1.0, got {total:.3f}")

    # Check all values are valid probabilities (Metaculus requires 0.001-0.999)
    for opt, prob in options.items():
        if not isinstance(prob, (int, float)):
            errors.append(f"Option '{opt}' probability must be a number")
        elif prob < 0.001:
            errors.append(
                f"VALIDATION ERROR: Option '{opt}' probability {prob} is below minimum 0.001. "
                f"Metaculus requires all probabilities to be at least 0.001 (0.1%). "
                f"FIX: Set this to at least 0.001 and adjust other probabilities so they still sum to 1.0"
            )
        elif prob > 0.999:
            errors.append(
                f"VALIDATION ERROR: Option '{opt}' probability {prob} is above maximum 0.999. "
                f"Metaculus requires all probabilities to be at most 0.999 (99.9%). "
                f"FIX: Set this to at most 0.999 and adjust other probabilities so they still sum to 1.0"
            )

    return errors


def validate_reasoning_and_confidence(args: Dict[str, Any]) -> List[str]:
    """
    Validate reasoning_summary field.

    Note: Confidence is optional and not validated.

    Args:
        args: Submission arguments

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    # Validate reasoning
    reasoning_summary = args.get("reasoning_summary", "")
    if not reasoning_summary or len(reasoning_summary.strip()) < 10:
        errors.append("reasoning_summary must be at least 10 characters explaining your forecast")

    # Confidence is optional - no validation needed

    return errors


def validate_submission(
    question: MetaculusQuestion,
    args: Dict[str, Any]
) -> List[str]:
    """
    Unified validation for all question types.

    This is the main validation entry point. It:
    1. Determines question type
    2. Converts string parameters
    3. Validates wrong parameters aren't used
    4. Validates type-specific requirements
    5. Validates reasoning and confidence

    Args:
        question: The question being forecasted
        args: Submission arguments (probability, percentiles, options, etc.)

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    # Determine question type
    question_type = get_question_type(question)

    # Convert string parameters
    args = convert_string_params(args)

    # Validate wrong parameters
    errors.extend(validate_wrong_parameters(args, question_type))
    if errors:
        return errors  # Return early if wrong parameters

    # Validate type-specific requirements
    if question_type == "binary":
        errors.extend(validate_binary_submission(args))
    elif question_type in ["numeric", "discrete"]:
        errors.extend(validate_numeric_submission(args, question))
    elif question_type == "multiple_choice":
        errors.extend(validate_multiple_choice_submission(args, question))

    # Validate reasoning and confidence
    errors.extend(validate_reasoning_and_confidence(args))

    return errors


def format_validation_errors(errors: List[str], question_type: str) -> Dict[str, Any]:
    """
    Format validation errors into tool result format.

    Args:
        errors: List of error messages
        question_type: Type of question

    Returns:
        Tool result dict with formatted errors
    """
    return {
        "content": [{
            "type": "text",
            "text": f"VALIDATION ERROR - Wrong parameters for {question_type.upper()} question:\n\n" +
                   "\n".join(f"- {e}" for e in errors)
        }]
    }
