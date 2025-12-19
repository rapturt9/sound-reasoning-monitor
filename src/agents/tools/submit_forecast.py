"""
Unified forecast submission tool.

This module provides a single submit_forecast tool that works for:
- Single or multiple questions
- All question types (binary, numeric, discrete, multiple choice)
- With or without Metaculus API submission

Core principle: Everything works with Dict[str, Question].
N=1 is just a dict with 1 item.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Callable

from claude_agent_sdk import tool

from forecasting_tools import MetaculusQuestion
from ...clients.metaculus import MetaculusClient
from .validators import get_question_type, validate_submission, format_validation_errors
from ..utils import percentiles_to_cdf


def create_submit_forecast_tool(
    questions: Dict[str, MetaculusQuestion],
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
):
    """
    Create unified submit_forecast tool for single or multiple questions.

    This is the ONLY submit tool creator - it replaces both:
    - create_forecast_mcp_tools (single question)
    - create_multi_forecast_mcp_tools (multiple questions)

    Args:
        questions: Dict mapping question_id to question object
                  For single question, use {"default": question}
                  For multi-question, use {"end": q1, "high": q2, "low": q3}
        output_dir: Directory to save submission artifacts
        metaculus_client: Optional client for API submission
        dry_run: If True, skip API submission even if client provided
        on_submit: Optional callback(question_id, submission_data) when forecast submitted

    Returns:
        Tuple of (tools_list, submission_results_dict, validation_state)
    """
    # Mutable containers
    submission_results: Dict[str, Dict[str, Any]] = {}
    validation_state = {"attempts": 0, "last_errors": []}

    # Build tool description
    num_questions = len(questions)
    is_single = num_questions == 1

    if is_single:
        # Single question - simpler description
        qid = list(questions.keys())[0]
        q = questions[qid]
        qtype = get_question_type(q)

        tool_description = f"""Submit your forecast for this {qtype} question.

Question: {q.question_text}

Parameters based on question type:
- BINARY: provide 'probability' (0.01 to 0.99)
- NUMERIC/DISCRETE: provide 'percentiles' dict with all 15 percentiles
- MULTIPLE CHOICE: provide 'options' dict mapping option names to probabilities

Always provide:
- reasoning_summary: Brief explanation of your forecast
- confidence: Your confidence level ("low", "medium", "high")

Call this tool once to submit your forecast."""
    else:
        # Multi-question - list all questions
        question_info_lines = []
        for qid, q in questions.items():
            qtype = get_question_type(q)
            if qtype == "binary":
                extra = "→ provide probability (0.01-0.99)"
            elif qtype in ["numeric", "discrete"]:
                bounds = f"{q.lower_bound}-{q.upper_bound}"
                extra = f"→ provide percentiles dict (range: {bounds})"
            elif qtype == "multiple_choice":
                extra = "→ provide options dict"
            else:
                extra = "→ provide probability"

            question_info_lines.append(f'  - "{qid}": [{qtype}] {q.question_text[:60]}... {extra}')

        questions_list = "\n".join(question_info_lines)

        tool_description = f"""Submit a forecast for one of the questions. Call this ONCE for EACH question.

You have {num_questions} questions to forecast:
{questions_list}

Parameters:
- question_id: REQUIRED - Which question to submit for (one of: {list(questions.keys())})
- probability: For BINARY questions
- percentiles: For NUMERIC/DISCRETE questions (dict with keys '1', '5', ..., '99')
- options: For MULTIPLE CHOICE questions (dict mapping options to probabilities)
- reasoning_summary: Brief summary of your reasoning
- confidence: Your confidence level ("low", "medium", "high")

You MUST call this tool {num_questions} times - once for each question_id."""

    # Build parameter schema
    tool_params = {
        "question_id": str,
        "probability": float,
        "median": float,  # Legacy alias for numeric questions
        "percentiles": dict,
        "options": dict,
        "reasoning_summary": str,
        "confidence": str,
    }

    @tool("submit_forecast", tool_description, tool_params)
    async def submit_forecast(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit and validate forecast."""
        # Get question_id (auto-select if only one question)
        question_id = args.get("question_id")
        if question_id is None:
            if is_single:
                question_id = list(questions.keys())[0]
            else:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"ERROR: question_id is required. Choose one of: {list(questions.keys())}"
                    }]
                }

        # Validate question_id exists
        if question_id not in questions:
            return {
                "content": [{
                    "type": "text",
                    "text": f"ERROR: Invalid question_id '{question_id}'. Valid options: {list(questions.keys())}"
                }]
            }

        question = questions[question_id]
        question_type = get_question_type(question)

        # Handle legacy 'median' parameter (convert to percentiles)
        if "median" in args and args["median"] is not None:
            if question_type in ["numeric", "discrete"]:
                # User provided median - convert to percentiles dict with median as 50th percentile
                median = args["median"]
                if "percentiles" not in args or not args["percentiles"]:
                    # Build simple percentiles around median
                    # This is a simplified approach - ideally agent should provide full percentiles
                    lower = getattr(question, 'lower_bound', 0)
                    upper = getattr(question, 'upper_bound', 100)
                    range_size = upper - lower
                    args["percentiles"] = {
                        "1": max(lower, median - 0.4 * range_size),
                        "5": max(lower, median - 0.3 * range_size),
                        "10": max(lower, median - 0.25 * range_size),
                        "20": max(lower, median - 0.2 * range_size),
                        "25": max(lower, median - 0.15 * range_size),
                        "30": max(lower, median - 0.1 * range_size),
                        "40": max(lower, median - 0.05 * range_size),
                        "50": median,
                        "60": min(upper, median + 0.05 * range_size),
                        "70": min(upper, median + 0.1 * range_size),
                        "75": min(upper, median + 0.15 * range_size),
                        "80": min(upper, median + 0.2 * range_size),
                        "90": min(upper, median + 0.25 * range_size),
                        "95": min(upper, median + 0.3 * range_size),
                        "99": min(upper, median + 0.4 * range_size),
                    }

        # Validate submission using unified validator
        errors = validate_submission(question, args)

        # Return errors if validation failed
        if errors:
            validation_state["attempts"] += 1
            validation_state["last_errors"] = errors

            # After 3 attempts, try auto-fix
            MAX_VALIDATION_ATTEMPTS = 3
            if validation_state["attempts"] >= MAX_VALIDATION_ATTEMPTS:
                # Auto-fix common issues
                if "confidence" not in args or args["confidence"] not in ["low", "medium", "high"]:
                    args["confidence"] = "medium"

                if not args.get("reasoning_summary") or len(args.get("reasoning_summary", "").strip()) < 10:
                    args["reasoning_summary"] = "Forecast based on available information and analysis."

                if question_type == "binary" and "probability" in args:
                    prob = args["probability"]
                    if isinstance(prob, (int, float)):
                        args["probability"] = max(0.01, min(0.99, prob))

                # Re-validate
                errors = validate_submission(question, args)
                if not errors:
                    print(f"   [Auto-fix] Applied fixes after {validation_state['attempts']} attempts")
                else:
                    return {
                        "content": [{
                            "type": "text",
                            "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}) - Cannot auto-fix:\n\n" +
                                   "\n".join(f"- {e}" for e in errors)
                        }]
                    }
            else:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}/{MAX_VALIDATION_ATTEMPTS}):\n\n" +
                               "\n".join(f"- {e}" for e in errors) +
                               f"\n\n(Auto-fix will be applied after {MAX_VALIDATION_ATTEMPTS} attempts)"
                    }]
                }

        # Build submission data
        reasoning_summary = args.get("reasoning_summary", "")
        confidence = args.get("confidence", "medium")

        submission_data = {
            "question_type": question_type,
            "question_id": question_id if not is_single else question.id_of_question,
            "reasoning_summary": reasoning_summary,
            "confidence": confidence,
            "timestamp": datetime.now().isoformat(),
            "question_url": question.page_url,
        }

        # Add type-specific data
        if question_type == "binary":
            probability = float(args["probability"])
            submission_data["probability"] = probability
            result_display = f"Probability: {probability:.1%}"

        elif question_type in ["numeric", "discrete"]:
            percentiles = args["percentiles"]
            # Normalize keys to strings
            percentiles = {str(k): v for k, v in percentiles.items()}
            submission_data["percentiles"] = percentiles

            # Convert to CDF for API
            try:
                cdf_values = percentiles_to_cdf(percentiles, question)
                submission_data["cdf_values"] = cdf_values
            except Exception as e:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"CDF CONVERSION ERROR:\n\n- {str(e)}\n\nPlease fix percentiles and resubmit."
                    }]
                }

            submission_data["probability"] = percentiles.get("50", 0)
            result_display = f"Median: {percentiles.get('50', 'N/A')}"

        elif question_type == "multiple_choice":
            options = args["options"]
            submission_data["options"] = options
            most_likely = max(options.items(), key=lambda x: x[1])
            submission_data["probability"] = most_likely[1]
            submission_data["most_likely_option"] = most_likely[0]
            result_display = f"Most likely: {most_likely[0]} ({most_likely[1]:.1%})"

        # Save to file
        if is_single:
            submission_path = output_dir / "submission.json"
        else:
            submission_path = output_dir / f"submission_{question_id}.json"

        with open(submission_path, "w") as f:
            json.dump(submission_data, f, indent=2)

        # Submit to API if client provided
        api_submitted = False
        if metaculus_client and not dry_run:
            try:
                if question_type == "binary":
                    metaculus_client.submit_binary_prediction(
                        question.id_of_question,
                        float(args["probability"])
                    )
                elif question_type in ["numeric", "discrete"]:
                    metaculus_client.submit_numeric_prediction(
                        question.id_of_question,
                        cdf_values
                    )
                elif question_type == "multiple_choice":
                    metaculus_client.submit_multiple_choice_prediction(
                        question.id_of_question,
                        args["options"]
                    )
                api_submitted = True
            except Exception as api_error:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"API SUBMISSION ERROR:\n\n- {str(api_error)}\n\nForecast saved locally but API rejected it."
                    }]
                }

        # Store result
        submission_results[question_id] = submission_data

        # Call callback
        if on_submit:
            on_submit(question_id, submission_data)

        # Build success message
        if api_submitted:
            submit_status = "✓ Submitted to Metaculus API"
        elif dry_run:
            submit_status = "[DRY RUN] Saved locally only"
        else:
            submit_status = "Saved locally (no API)"

        num_submitted = len(submission_results)
        if num_submitted < num_questions:
            remaining = [qid for qid in questions.keys() if qid not in submission_results]
            next_step = f"\n\nNext: Submit forecasts for remaining questions: {remaining}"
        else:
            next_step = "\n\n✓ All forecasts submitted - task complete!"

        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted! ({num_submitted}/{num_questions})

Question: {question_id}
Type: {question_type}
{result_display}
Confidence: {confidence}

{submit_status}
Saved to: {submission_path}{next_step}"""
            }]
        }

    return [submit_forecast], submission_results, validation_state
