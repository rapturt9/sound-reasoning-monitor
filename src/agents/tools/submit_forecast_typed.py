"""
Type-specific forecast submission tools.

This module provides three separate submission tools, one for each question type:
- submit_forecast_binary
- submit_forecast_numeric
- submit_forecast_multiple_choice

Each tool's schema matches its corresponding skill exactly.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Callable

from claude_agent_sdk import tool

from forecasting_tools import MetaculusQuestion
from ...clients.metaculus import MetaculusClient
from .validators import (
    get_question_type,
    validate_binary_submission,
    validate_numeric_submission,
    validate_multiple_choice_submission,
    validate_wrong_parameters,
    convert_string_params,
)
from ..utils import percentiles_to_cdf


def create_binary_submit_tool(
    question: MetaculusQuestion,
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
):
    """
    Create submit_forecast_binary tool for binary questions.

    Matches .claude/skills/binary-forecast/SKILL.md exactly.

    Args:
        question: The binary question
        output_dir: Directory to save submission
        metaculus_client: Optional client for API submission
        dry_run: If True, skip API submission
        on_submit: Optional callback when forecast submitted

    Returns:
        Tuple of ([tool], submission_results, validation_state)
    """
    submission_results = {}
    validation_state = {"attempts": 0, "last_errors": []}

    tool_description = f"""Submit your forecast for this binary question.

Question: {question.question_text}

Required Parameters:
- probability: Float between 0.01 and 0.99 (your predicted probability)
- reasoning_summary: Brief explanation (1-3 sentences)

Example:
{{
    "probability": 0.65,
    "reasoning_summary": "Historical base rate is 60%, adjusted +5% for recent positive developments."
}}"""

    tool_params = {
        "probability": float,
        "reasoning_summary": str,
    }

    @tool("submit_forecast_binary", tool_description, tool_params)
    async def submit_forecast_binary(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit binary forecast."""
        # Convert string parameters to proper types
        args = convert_string_params(args)

        # Validate
        errors = []
        errors.extend(validate_wrong_parameters(args, "binary"))
        errors.extend(validate_binary_submission(args))

        # Check reasoning
        reasoning = args.get("reasoning_summary", "")
        if not reasoning or len(reasoning.strip()) < 10:
            errors.append("reasoning_summary must be at least 10 characters")

        if errors:
            validation_state["attempts"] += 1
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}):\n\n" +
                           "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Build submission
        probability = float(args["probability"])
        submission_data = {
            "question_type": "binary",
            "question_id": question.id_of_question,
            "probability": probability,
            "reasoning_summary": args["reasoning_summary"],
            "timestamp": datetime.now().isoformat(),
            "question_url": question.page_url,
        }

        # Save to file
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(submission_data, f, indent=2)

        # Submit to API
        api_submitted = False
        if metaculus_client and not dry_run:
            try:
                metaculus_client.submit_binary_prediction(
                    question.id_of_question,
                    probability
                )
                api_submitted = True
            except Exception as e:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"API ERROR: {str(e)}\n\nSaved locally but API rejected it."
                    }]
                }

        # Store result
        submission_results["default"] = submission_data

        # Callback
        if on_submit:
            on_submit("default", submission_data)

        # Success message
        status = "✓ Submitted to Metaculus API" if api_submitted else "Saved locally (no API)"
        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted!

Type: binary
Probability: {probability:.1%}

{status}
Saved to: {submission_path}"""
            }]
        }

    return [submit_forecast_binary], submission_results, validation_state


def create_numeric_submit_tool(
    question: MetaculusQuestion,
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
):
    """
    Create submit_forecast_numeric tool for numeric/discrete questions.

    Matches .claude/skills/numeric-forecast/SKILL.md exactly.

    Args:
        question: The numeric/discrete question
        output_dir: Directory to save submission
        metaculus_client: Optional client for API submission
        dry_run: If True, skip API submission
        on_submit: Optional callback when forecast submitted

    Returns:
        Tuple of ([tool], submission_results, validation_state)
    """
    submission_results = {}
    validation_state = {"attempts": 0, "last_errors": []}

    q_type = get_question_type(question)
    lower = getattr(question, 'lower_bound', 0)
    upper = getattr(question, 'upper_bound', 100)

    tool_description = f"""Submit your forecast for this {q_type} question.

Question: {question.question_text}
Range: {lower} to {upper}

Required Parameters:
- percentiles: Dict with STRING keys (all 15 required, STRICTLY INCREASING):
  "1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"
- reasoning_summary: Brief explanation (1-3 sentences)

CRITICAL - LOG SCORING WARNING:
- Metaculus uses LOG SCORING which severely punishes overconfidence
- Better to be slightly too uncertain than too confident
- Make your 10th-90th percentile range 20-40% of the question's total range

Example:
{{
    "percentiles": {{
        "1": 20, "5": 30, "10": 35, "20": 40, "25": 42, "30": 44, "40": 47,
        "50": 50, "60": 53, "70": 56, "75": 58, "80": 60, "90": 65, "95": 70, "99": 80
    }},
    "reasoning_summary": "Base rate 50, historical volatility suggests 10th-90th range of 35-65"
}}"""

    tool_params = {
        "percentiles": dict,
        "reasoning_summary": str,
    }

    @tool("submit_forecast_numeric", tool_description, tool_params)
    async def submit_forecast_numeric(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit numeric/discrete forecast."""
        # Convert string parameters to proper types
        args = convert_string_params(args)

        # Validate
        errors = []
        errors.extend(validate_wrong_parameters(args, q_type))
        errors.extend(validate_numeric_submission(args, question))

        # Check reasoning
        reasoning = args.get("reasoning_summary", "")
        if not reasoning or len(reasoning.strip()) < 10:
            errors.append("reasoning_summary must be at least 10 characters")

        if errors:
            validation_state["attempts"] += 1
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}):\n\n" +
                           "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Build submission
        percentiles = args["percentiles"]
        # Normalize keys to strings
        percentiles = {str(k): v for k, v in percentiles.items()}

        # Convert to CDF
        try:
            cdf_values = percentiles_to_cdf(percentiles, question)
        except Exception as e:
            return {
                "content": [{
                    "type": "text",
                    "text": f"CDF CONVERSION ERROR: {str(e)}\n\nFix percentiles and resubmit."
                }]
            }

        submission_data = {
            "question_type": q_type,
            "question_id": question.id_of_question,
            "percentiles": percentiles,
            "cdf_values": cdf_values,
            "reasoning_summary": args["reasoning_summary"],
            "timestamp": datetime.now().isoformat(),
            "question_url": question.page_url,
        }

        # Save to file
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(submission_data, f, indent=2)

        # Submit to API
        api_submitted = False
        if metaculus_client and not dry_run:
            try:
                metaculus_client.submit_numeric_prediction(
                    question.id_of_question,
                    cdf_values
                )
                api_submitted = True
            except Exception as e:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"API ERROR: {str(e)}\n\nSaved locally but API rejected it."
                    }]
                }

        # Store result
        submission_results["default"] = submission_data

        # Callback
        if on_submit:
            on_submit("default", submission_data)

        # Success message
        median = percentiles.get("50", "N/A")
        status = "✓ Submitted to Metaculus API" if api_submitted else "Saved locally (no API)"
        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted!

Type: {q_type}
Median: {median}
Range: [{percentiles.get('10', '?')}, {percentiles.get('90', '?')}] (10th-90th)

{status}
Saved to: {submission_path}"""
            }]
        }

    return [submit_forecast_numeric], submission_results, validation_state


def create_multiple_choice_submit_tool(
    question: MetaculusQuestion,
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
):
    """
    Create submit_forecast_multiple_choice tool for multiple choice questions.

    Matches .claude/skills/multiple-choice-forecast/SKILL.md exactly.

    Args:
        question: The multiple choice question
        output_dir: Directory to save submission
        metaculus_client: Optional client for API submission
        dry_run: If True, skip API submission
        on_submit: Optional callback when forecast submitted

    Returns:
        Tuple of ([tool], submission_results, validation_state)
    """
    submission_results = {}
    validation_state = {"attempts": 0, "last_errors": []}

    options_list = getattr(question, 'options', [])
    options_str = ", ".join(f'"{opt}"' for opt in options_list)

    tool_description = f"""Submit your forecast for this multiple choice question.

Question: {question.question_text}
Options: {options_str}

Required Parameters:
- options: Dict mapping option names to probabilities (must sum to 1.0)
- reasoning_summary: Brief explanation (1-3 sentences)

Validation Rules:
1. All probabilities: 0.001 to 0.999 (NOT 0 or 1)
2. Sum must equal exactly 1.0
3. Provide probability for every option

Example:
{{
    "options": {{
        "Option A": 0.45,
        "Option B": 0.30,
        "Option C": 0.20,
        "Option D": 0.05
    }},
    "reasoning_summary": "Historical data favors A, but recent trends suggest B is gaining."
}}"""

    tool_params = {
        "options": dict,
        "reasoning_summary": str,
    }

    @tool("submit_forecast_multiple_choice", tool_description, tool_params)
    async def submit_forecast_multiple_choice(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit multiple choice forecast."""
        # Convert string parameters to proper types
        args = convert_string_params(args)

        # Validate
        errors = []
        errors.extend(validate_wrong_parameters(args, "multiple_choice"))
        errors.extend(validate_multiple_choice_submission(args, question))

        # Check reasoning
        reasoning = args.get("reasoning_summary", "")
        if not reasoning or len(reasoning.strip()) < 10:
            errors.append("reasoning_summary must be at least 10 characters")

        if errors:
            validation_state["attempts"] += 1
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}):\n\n" +
                           "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Build submission
        options = args["options"]
        most_likely = max(options.items(), key=lambda x: x[1])

        submission_data = {
            "question_type": "multiple_choice",
            "question_id": question.id_of_question,
            "options": options,
            "most_likely_option": most_likely[0],
            "reasoning_summary": args["reasoning_summary"],
            "timestamp": datetime.now().isoformat(),
            "question_url": question.page_url,
        }

        # Save to file
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(submission_data, f, indent=2)

        # Submit to API
        api_submitted = False
        if metaculus_client and not dry_run:
            try:
                metaculus_client.submit_multiple_choice_prediction(
                    question.id_of_question,
                    options
                )
                api_submitted = True
            except Exception as e:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"API ERROR: {str(e)}\n\nSaved locally but API rejected it."
                    }]
                }

        # Store result
        submission_results["default"] = submission_data

        # Callback
        if on_submit:
            on_submit("default", submission_data)

        # Success message
        status = "✓ Submitted to Metaculus API" if api_submitted else "Saved locally (no API)"
        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted!

Type: multiple_choice
Most likely: {most_likely[0]} ({most_likely[1]:.1%})

{status}
Saved to: {submission_path}"""
            }]
        }

    return [submit_forecast_multiple_choice], submission_results, validation_state


def create_typed_submit_tool(
    question: MetaculusQuestion,
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
):
    """
    Create type-specific submission tool based on question type.

    This is a router that creates the appropriate tool for the question type.

    Args:
        question: The question object
        output_dir: Directory to save submission
        metaculus_client: Optional client for API submission
        dry_run: If True, skip API submission
        on_submit: Optional callback when forecast submitted

    Returns:
        Tuple of ([tool], submission_results, validation_state)
    """
    q_type = get_question_type(question)

    if q_type == "binary":
        return create_binary_submit_tool(question, output_dir, metaculus_client, dry_run, on_submit)
    elif q_type in ["numeric", "discrete"]:
        return create_numeric_submit_tool(question, output_dir, metaculus_client, dry_run, on_submit)
    elif q_type == "multiple_choice":
        return create_multiple_choice_submit_tool(question, output_dir, metaculus_client, dry_run, on_submit)
    else:
        # Fallback to binary
        return create_binary_submit_tool(question, output_dir, metaculus_client, dry_run, on_submit)
