"""
Forecaster Agent using Claude Agent SDK.

This agent operates like Claude Code - with full tool access to:
- Research (AskNews, Perplexity via MCP tools with automatic date cutoffs)
- Code execution (Bash for Python)
- File creation (Write, Edit, Read)
- File search (Glob, Grep)

The agent MUST call `submit_forecast` at the end to complete the task.
The MCP tool handles all validation and returns errors for Claude to fix.

Artifacts are saved to research/questions/<question_slug>/<timestamp>/
├── research/           # Research notes and findings
├── analysis/           # Code, models, data
├── forecast_report.md  # Final markdown report
└── submission.json     # Final probability + metadata

Date cutoff is automatically derived from question.published_time for fair backtesting.
"""

import json
import os
import re
import sys
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Any, Dict, Callable, Union

# Fix Node.js PATH before importing claude_agent_sdk
# The SDK CLI requires Node.js 18.4.0+ but system may have older version
os.environ["PATH"] = f"/usr/local/opt/node@22/bin:{os.environ.get('PATH', '')}"

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    UserMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
    ResultMessage,
    HookContext,
    HookMatcher,
    create_sdk_mcp_server,
    tool,
)
from claude_agent_sdk.types import AgentDefinition

from .base import BaseAgent
from ..models.forecast import ForecastResult
from ..clients.metaculus import MetaculusClient
from ..prompts import load_prompt

from forecasting_tools import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion

# Enable LangSmith trajectory tracking
def _noop_traceable(*args, **kwargs):
    """No-op decorator that handles both @traceable and @traceable(name=...) forms."""
    if len(args) == 1 and callable(args[0]) and not kwargs:
        # Used as @traceable without arguments
        return args[0]
    # Used as @traceable(name=...) - return a decorator
    return lambda f: f

# Set to False to use original (buggy) LangSmith integration
USE_PATCHED_LANGSMITH = True

# =============================================================================
# Sound Reasoning Monitor - Defaults (can be overridden via ForecasterAgent constructor)
# =============================================================================
DEFAULT_MONITOR_ENABLED = True
DEFAULT_MONITOR_MODEL = "claude-opus-4-5"
DEFAULT_MONITOR_MAX_ITERATIONS = 5
DEFAULT_MONITOR_TOLERANCE = 0.02

# =============================================================================
# Computer Use Tool - Enable to allow browser/desktop automation
# =============================================================================
DEFAULT_COMPUTER_USE_ENABLED = False

try:
    from langsmith import traceable

    if USE_PATCHED_LANGSMITH:
        # Use our patched version that properly captures inputs
        from ..utils.langsmith_patch import configure_claude_agent_sdk_patched
        configure_claude_agent_sdk_patched()
    else:
        # Use original (has bug where inputs show as "content: role")
        from langsmith.integrations.claude_agent_sdk import configure_claude_agent_sdk
        configure_claude_agent_sdk()

    LANGSMITH_ENABLED = True
except ImportError:
    traceable = _noop_traceable
    LANGSMITH_ENABLED = False
    print("[LangSmith] Not installed - run: pip install 'langsmith[claude-agent-sdk]'")
except Exception as e:
    traceable = _noop_traceable
    LANGSMITH_ENABLED = False
    print(f"[LangSmith] Failed to configure: {e}")


# =============================================================================
# System Prompt - Instructs Claude to work like Claude Code for forecasting
# =============================================================================

# FORECASTER_SYSTEM_PROMPT_TEMPLATE is now loaded dynamically via load_prompt()
# Template variables: search_tools_section


# =============================================================================
# Subagent System Prompts
# =============================================================================

# Subagent prompts are now loaded dynamically via load_prompt()
RESEARCH_AGENT_PROMPT = load_prompt("subagents", "research_agent")
ANALYST_AGENT_PROMPT = load_prompt("subagents", "analyst_agent")
DISCONFIRMING_EVIDENCE_AGENT_PROMPT = load_prompt("subagents", "disconfirming_agent")

# NOTE: FORECAST_AGENT_PROMPT removed - orchestrator now submits forecast directly


# =============================================================================
# Orchestrator System Prompt
# =============================================================================

# ORCHESTRATOR_SYSTEM_PROMPT_TEMPLATE is now loaded dynamically via load_prompt()
# Template variables: question_details, output_dir


# =============================================================================
# Helper: Create Subagent Definitions
# =============================================================================

def create_forecasting_subagents() -> dict[str, AgentDefinition]:
    """
    Create the 3 specialized subagent definitions for forecasting.

    Note: forecast_agent removed - orchestrator now submits forecast directly.

    Returns:
        Dict mapping subagent names to AgentDefinition objects
    """
    # Base tools available to all agents
    base_tools = [
        "Bash",
        "Write",
        "Edit",
        "Read",
        "Glob",
        "Grep",
        "TodoWrite",
        "Skill",
        "BashOutput",
        "KillShell",
    ]

    # Search tools for research and disconfirming evidence agents
    search_tools = ["WebSearch", "WebFetch"]

    return {
        "research_agent": AgentDefinition(
            description="Gathers information and data about the forecasting question. Saves findings to research/ folder.",
            prompt=RESEARCH_AGENT_PROMPT,
            tools=base_tools + search_tools,
            model="sonnet",
        ),
        "analyst_agent": AgentDefinition(
            description="Creates Python models and quantitative analysis for forecasting. Saves to analysis/ folder.",
            prompt=ANALYST_AGENT_PROMPT,
            tools=base_tools,
            model="sonnet",
        ),
        "disconfirming_evidence_agent": AgentDefinition(
            description="Devil's advocate - searches for evidence AGAINST the hypothesis. Saves critique to critique/ folder.",
            prompt=DISCONFIRMING_EVIDENCE_AGENT_PROMPT,
            tools=base_tools + search_tools,
            model="sonnet",
        ),
        # NOTE: forecast_agent removed - orchestrator submits forecast directly
    }


# =============================================================================
# MCP Tools Factory
# =============================================================================

def create_forecast_mcp_tools(
    question: MetaculusQuestion,
    output_dir: Path,
    metaculus_client: Optional[MetaculusClient] = None,
    dry_run: bool = False,
    on_submit: Optional[Callable[[Dict[str, Any]], None]] = None
):
    """
    Create MCP tools for forecast submission.

    Args:
        question: The question being forecasted
        output_dir: Directory to save artifacts
        metaculus_client: Optional client for submitting to Metaculus API.
                         If provided (and dry_run=False), submits to API and
                         returns any errors to the agent for retry.
        dry_run: If True, skip API submission even if client is provided.
                 File saving still happens.
        on_submit: Optional callback when forecast is submitted

    Returns:
        Tuple of (tools_list, submission_result_dict)
    """
    # Mutable container to capture submission
    submission_result: Dict[str, Any] = {}

    # Track validation failures for auto-fix after repeated attempts
    validation_state = {"attempts": 0, "last_errors": []}

    # Determine question type for validation
    if isinstance(question, BinaryQuestion):
        question_type = "binary"
    elif isinstance(question, DiscreteQuestion):
        question_type = "discrete"
    elif isinstance(question, NumericQuestion):
        question_type = "numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        question_type = "multiple_choice"
    else:
        question_type = "binary"  # Default fallback

    # Build tool description based on question type using load_prompt
    if question_type == "binary":
        tool_description = load_prompt("tools", "submit_forecast_binary")
    elif question_type == "numeric" or question_type == "discrete":
        lower_bound = getattr(question, 'lower_bound', 0)
        upper_bound = getattr(question, 'upper_bound', 100)
        open_lower = getattr(question, 'open_lower_bound', False)
        open_upper = getattr(question, 'open_upper_bound', False)
        range_size = upper_bound - lower_bound
        open_lower_desc = 'OPEN - values CAN go below' if open_lower else 'CLOSED - all values must be ≥ this'
        open_upper_desc = 'OPEN - values CAN exceed' if open_upper else 'CLOSED - all values must be ≤ this'
        tool_description = load_prompt("tools", "submit_forecast_numeric",
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            open_lower_desc=open_lower_desc,
            open_upper_desc=open_upper_desc,
            range_size=range_size
        )
    elif question_type == "multiple_choice":
        options_list = getattr(question, 'options', [])
        tool_description = load_prompt("tools", "submit_forecast_mc",
            options_list=options_list
        )
    else:
        # Fallback to binary
        tool_description = load_prompt("tools", "submit_forecast_binary")

    # Build question-type-specific parameter schema
    # Only include the parameters relevant to this question type
    if question_type == "binary":
        tool_params = {
            "probability": float,  # REQUIRED for binary
            "reasoning_summary": str,
            "confidence": str,
        }
    elif question_type in ["numeric", "discrete"]:
        tool_params = {
            "percentiles": dict,   # REQUIRED for numeric/discrete
            "reasoning_summary": str,
            "confidence": str,
        }
    elif question_type == "multiple_choice":
        tool_params = {
            "options": dict,       # REQUIRED for multiple choice
            "reasoning_summary": str,
            "confidence": str,
        }
    else:
        # Fallback to binary
        tool_params = {
            "probability": float,
            "reasoning_summary": str,
            "confidence": str,
        }

    @tool(
        "submit_forecast",
        tool_description,
        tool_params
    )
    async def submit_forecast(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit and validate the forecast based on question type."""
        reasoning_summary = args.get("reasoning_summary", "")
        confidence = args.get("confidence", "medium")

        errors = []

        # Validate that wrong parameters are not provided for this question type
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

        # Return early if wrong parameters provided
        if errors:
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR - Wrong parameters for {question_type.upper()} question:\n\n" +
                           "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Parse JSON strings to dicts if needed (MCP can serialize dicts as strings)
        percentiles = args.get("percentiles")
        if percentiles is not None and isinstance(percentiles, str):
            try:
                percentiles = json.loads(percentiles)
                args["percentiles"] = percentiles
            except json.JSONDecodeError as e:
                errors.append(f"percentiles is not valid JSON: {e}")

        # Auto-convert string values to floats in percentiles dict
        # (agents sometimes pass values as strings like "3.45" instead of 3.45)
        percentiles = args.get("percentiles")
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
            args["percentiles"] = converted

        options = args.get("options")
        if options is not None and isinstance(options, str):
            try:
                options = json.loads(options)
                args["options"] = options
            except json.JSONDecodeError as e:
                errors.append(f"options is not valid JSON: {e}")

        # Auto-convert string values to floats in options dict
        options = args.get("options")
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
            args["options"] = converted

        # Validate based on question type
        if question_type == "binary":
            probability = args.get("probability")
            if probability is None:
                errors.append("probability is required for binary questions")
            elif not isinstance(probability, (int, float)):
                errors.append(f"probability must be a number, got {type(probability).__name__}")
            elif probability < 0.01:
                errors.append(f"probability {probability} is too low. Minimum is 0.01 (1%). Adjust and resubmit.")
            elif probability > 0.99:
                errors.append(f"probability {probability} is too high. Maximum is 0.99 (99%). Adjust and resubmit.")

        elif question_type in ["numeric", "discrete"]:
            percentiles = args.get("percentiles")
            if percentiles is None:
                errors.append("percentiles dict is required for numeric/discrete questions")
            elif not isinstance(percentiles, dict):
                errors.append(f"percentiles must be a dict, got {type(percentiles).__name__}")
            else:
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
                    from collections import Counter
                    duplicates = [v for v, count in Counter(values).items() if count > 1]
                    errors.append(
                        f"VALIDATION ERROR: Duplicate values found: {duplicates}. "
                        f"Each percentile must have a UNIQUE value. "
                        f"FIX: Spread your values across the range [{lower}, {upper}]"
                    )

        elif question_type == "multiple_choice":
            options = args.get("options")
            if options is None:
                errors.append("options dict is required for multiple choice questions")
            elif not isinstance(options, dict):
                errors.append(f"options must be a dict, got {type(options).__name__}")
            else:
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

        # Validate reasoning
        if not reasoning_summary or len(reasoning_summary.strip()) < 10:
            errors.append("reasoning_summary must be at least 10 characters explaining your forecast")

        # Validate confidence
        valid_confidence = ["low", "medium", "high"]
        if confidence not in valid_confidence:
            errors.append(f"confidence must be one of {valid_confidence}, got '{confidence}'")

        # Return errors if validation failed (with auto-fix after repeated attempts)
        if errors:
            validation_state["attempts"] += 1
            validation_state["last_errors"] = errors

            # After 3 failed attempts, try to auto-fix and proceed anyway
            MAX_VALIDATION_ATTEMPTS = 3
            if validation_state["attempts"] >= MAX_VALIDATION_ATTEMPTS:
                print(f"\n⚠️ [submit_forecast] Auto-fixing after {validation_state['attempts']} failed validation attempts")

                # Auto-fix confidence if invalid
                if confidence not in ["low", "medium", "high"]:
                    confidence = "medium"
                    args["confidence"] = confidence

                # Auto-fix reasoning if too short
                if not reasoning_summary or len(reasoning_summary.strip()) < 10:
                    reasoning_summary = args.get("reasoning_summary", "Forecast based on available information.")
                    if len(reasoning_summary.strip()) < 10:
                        reasoning_summary = "Forecast based on available information and analysis."
                    args["reasoning_summary"] = reasoning_summary

                # Auto-fix binary probability bounds
                if question_type == "binary" and "probability" in args:
                    prob = args["probability"]
                    if isinstance(prob, (int, float)):
                        if prob < 0.01:
                            args["probability"] = 0.01
                        elif prob > 0.99:
                            args["probability"] = 0.99

                # Clear non-critical errors and proceed
                # Only truly critical errors will cause failure
                critical_errors = [e for e in errors if "probability" not in e.lower() or "required" in e.lower()]
                if not critical_errors or question_type == "binary":
                    errors = []  # Clear errors and proceed
                    print(f"   Auto-fix applied, proceeding with submission")
                else:
                    # Still have critical errors - return them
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
                        "text": f"VALIDATION ERROR (attempt {validation_state['attempts']}/{MAX_VALIDATION_ATTEMPTS}) - Please fix and resubmit:\n\n" +
                               "\n".join(f"- {e}" for e in errors) +
                               f"\n\n(After {MAX_VALIDATION_ATTEMPTS} attempts, auto-fix will be applied)"
                    }]
                }

        # Store valid submission based on question type
        submission_result["question_type"] = question_type
        submission_result["reasoning_summary"] = reasoning_summary
        submission_result["confidence"] = confidence
        submission_result["timestamp"] = datetime.now().isoformat()
        submission_result["question_id"] = question.id_of_question
        submission_result["question_url"] = question.page_url

        if question_type == "binary":
            probability = float(args["probability"])
            submission_result["probability"] = probability
            result_display = f"Probability: {probability:.1%}"

        elif question_type in ["numeric", "discrete"]:
            percentiles = args["percentiles"]
            # Normalize keys to strings
            percentiles = {str(k): v for k, v in percentiles.items()}
            submission_result["percentiles"] = percentiles
            # Convert to CDF format for Metaculus API (201 points from 0 to 1)
            # Wrap in try-except to catch NumericDistribution validation errors
            try:
                cdf_values = _percentiles_to_cdf(percentiles, question)
            except Exception as e:
                error_msg = str(e)
                validation_state["attempts"] += 1

                # Always return error for agent to retry - don't store partial submissions
                return {
                    "content": [{
                        "type": "text",
                        "text": f"""VALIDATION ERROR (attempt {validation_state['attempts']}) - CDF conversion failed. Please fix and resubmit:

- {error_msg}

This error occurs during conversion of your percentiles to CDF format.
Common fixes:
1. Ensure ALL values are STRICTLY INCREASING (each > previous)
2. Ensure values are spread across the range [{getattr(question, 'lower_bound', 0)}, {getattr(question, 'upper_bound', 100)}]
3. Ensure no duplicate values
4. Ensure values are within or near the question bounds

Please fix the percentiles and call submit_forecast again."""
                    }]
                }
            submission_result["cdf_values"] = cdf_values
            submission_result["probability"] = percentiles.get("50", 0)  # Median as "probability" for display
            result_display = f"Median (50th percentile): {percentiles.get('50', 'N/A')}"

        elif question_type == "multiple_choice":
            options = args["options"]
            submission_result["options"] = options
            # Find most likely option as "probability" for display
            most_likely = max(options.items(), key=lambda x: x[1])
            submission_result["probability"] = most_likely[1]
            submission_result["most_likely_option"] = most_likely[0]
            result_display = f"Most likely: {most_likely[0]} ({most_likely[1]:.1%})"

        # Save to file (always happens - keeps artifacts)
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(submission_result, f, indent=2)

        # Submit to Metaculus API if client provided and not dry_run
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
                # Return API error to agent so it can fix and retry
                error_str = str(api_error)
                return {
                    "content": [{
                        "type": "text",
                        "text": f"""API SUBMISSION ERROR - The Metaculus API rejected your forecast. Please fix and resubmit:

- {error_str}

Your forecast was saved locally to {submission_path}, but the API submission failed.
Review the error above, adjust your values, and call submit_forecast again."""
                    }]
                }

        # Call callback if provided
        if on_submit:
            on_submit(submission_result)

        # Build success message
        if api_submitted:
            submit_status = "Submitted to Metaculus API successfully!"
        elif dry_run:
            submit_status = "[DRY RUN] Saved locally only (API submission skipped)"
        else:
            submit_status = "Saved locally (no API client provided)"

        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted successfully!

Question Type: {question_type}
{result_display}
Confidence: {confidence}
Reasoning: {reasoning_summary}

{submit_status}
Saved to: {submission_path}

Your forecasting task is now complete."""
            }]
        }

    return [submit_forecast], submission_result, validation_state


def create_multi_forecast_mcp_tools(
    questions: Dict[str, MetaculusQuestion],
    output_dir: Path,
    dry_run: bool = False,
    on_submit: Optional[Callable[[Dict[str, Any]], None]] = None
):
    """
    Create MCP tools for multi-question forecast submission.

    Allows submitting forecasts for multiple related questions (e.g., end/high/low)
    in a single agent run with shared research context.

    Supports mixed question types:
    - Binary: probability (0.01-0.99)
    - Numeric: median value within bounds

    Args:
        questions: Dict mapping question_id (e.g., "end", "high", "low") to question objects
        output_dir: Directory to save artifacts
        dry_run: If True, skip API submission. File saving still happens.
        on_submit: Optional callback when a forecast is submitted

    Returns:
        Tuple of (tools_list, submission_results_dict, validation_state)
        submission_results_dict maps question_id -> submission data
    """
    # Mutable container to capture submissions for each question
    submission_results: Dict[str, Dict[str, Any]] = {}

    # Track validation failures
    validation_state = {"attempts": 0, "last_errors": []}

    # Build question info for the tool description with type-specific guidance
    question_info_lines = []
    for qid, q in questions.items():
        if isinstance(q, BinaryQuestion):
            qtype = "binary"
            extra = "→ provide probability (0.01-0.99)"
        elif isinstance(q, NumericQuestion):
            qtype = "numeric"
            extra = f"→ provide median value ({q.lower_bound}-{q.upper_bound})"
        elif isinstance(q, DiscreteQuestion):
            qtype = "discrete"
            extra = f"→ provide median value ({q.lower_bound}-{q.upper_bound})"
        elif isinstance(q, MultipleChoiceQuestion):
            qtype = "multiple_choice"
            extra = "→ provide options dict"
        else:
            qtype = "binary"
            extra = "→ provide probability"
        question_info_lines.append(f'  - "{qid}": [{qtype}] {q.question_text[:60]}... {extra}')

    questions_list = "\n".join(question_info_lines)

    tool_description = f"""Submit a forecast for one of the questions. Call this ONCE for EACH question.

You have {len(questions)} questions to forecast:
{questions_list}

Parameters:
- question_id: REQUIRED - Which question to submit for (one of: {list(questions.keys())})
- probability: For BINARY questions - your predicted probability (0.01 to 0.99)
- median: For NUMERIC questions - your median estimate (50th percentile value)
- reasoning_summary: Brief summary of your reasoning (1-3 sentences)
- confidence: Your confidence level ("low", "medium", "high")

You MUST call this tool {len(questions)} times - once for each question_id.
After submitting all forecasts, your task is complete."""

    tool_params = {
        "question_id": str,     # REQUIRED - which question
        "probability": float,   # For binary questions
        "median": float,        # For numeric questions
        "reasoning_summary": str,
        "confidence": str,
    }

    @tool(
        "submit_forecast",
        tool_description,
        tool_params
    )
    async def submit_forecast(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit forecast for a specific question."""
        question_id = args.get("question_id")
        reasoning_summary = args.get("reasoning_summary", "")
        confidence = args.get("confidence", "medium")

        # Validate question_id
        if not question_id or question_id not in questions:
            return {
                "content": [{
                    "type": "text",
                    "text": f"ERROR: Invalid question_id '{question_id}'. Must be one of: {list(questions.keys())}"
                }]
            }

        # Check if already submitted
        if question_id in submission_results:
            existing = submission_results[question_id]
            if existing.get("probability") is not None or existing.get("median") is not None:
                return {
                    "content": [{
                        "type": "text",
                        "text": f"Already submitted forecast for '{question_id}'. Move on to the next question."
                    }]
                }

        question = questions[question_id]

        # Determine question type
        if isinstance(question, BinaryQuestion):
            question_type = "binary"
        elif isinstance(question, DiscreteQuestion):
            question_type = "discrete"
        elif isinstance(question, NumericQuestion):
            question_type = "numeric"
        elif isinstance(question, MultipleChoiceQuestion):
            question_type = "multiple_choice"
        else:
            question_type = "binary"

        errors = []

        # Validate based on question type
        if question_type == "binary":
            probability = args.get("probability")
            if probability is None:
                errors.append("probability is required for binary questions")
            elif not isinstance(probability, (int, float)):
                errors.append(f"probability must be a number, got {type(probability)}")
            else:
                probability = float(probability)
                if probability < 0.01 or probability > 0.99:
                    # Auto-fix bounds
                    probability = max(0.01, min(0.99, probability))
                args["probability"] = probability

        elif question_type in ["numeric", "discrete"]:
            median = args.get("median")
            if median is None:
                # Try probability as fallback (agent might confuse the param names)
                median = args.get("probability")
            if median is None:
                errors.append(f"median is required for {question_type} questions (your estimate for the 50th percentile)")
            elif not isinstance(median, (int, float)):
                errors.append(f"median must be a number, got {type(median)}")
            else:
                median = float(median)
                # Validate within bounds
                lower = getattr(question, 'lower_bound', 0)
                upper = getattr(question, 'upper_bound', 1)
                if median < lower or median > upper:
                    errors.append(f"median {median} is outside bounds [{lower}, {upper}]")
                args["median"] = median

        # Auto-fix confidence
        if confidence not in ["low", "medium", "high"]:
            confidence = "medium"

        # Auto-fix reasoning
        if not reasoning_summary or len(reasoning_summary.strip()) < 10:
            reasoning_summary = "Forecast based on available information and analysis."

        if errors:
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR for '{question_id}':\n" + "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Store submission based on question type
        submission_data = {
            "question_id": question_id,
            "question_type": question_type,
            "question_text": question.question_text,
            "reasoning_summary": reasoning_summary,
            "confidence": confidence,
            "timestamp": datetime.now().isoformat(),
        }

        if question_type == "binary":
            submission_data["probability"] = float(args["probability"])
            result_display = f"{submission_data['probability']:.1%}"
        elif question_type in ["numeric", "discrete"]:
            submission_data["median"] = float(args["median"])
            submission_data["probability"] = float(args["median"])  # For compatibility
            result_display = f"{submission_data['median']:.3f}"
        else:
            submission_data["probability"] = 0.5
            result_display = "0.5"

        submission_results[question_id] = submission_data

        # Call callback if provided
        if on_submit:
            on_submit(submission_data)

        # Check how many remaining
        remaining = [qid for qid in questions.keys() if qid not in submission_results]

        # Save current state to file
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(list(submission_results.values()), f, indent=2)

        if remaining:
            return {
                "content": [{
                    "type": "text",
                    "text": f"""Forecast for '{question_id}' ({question_type}) submitted: {result_display}

Remaining questions to forecast: {remaining}
Call submit_forecast again with the next question_id."""
                }]
            }
        else:
            return {
                "content": [{
                    "type": "text",
                    "text": f"""Forecast for '{question_id}' ({question_type}) submitted: {result_display}

All {len(questions)} forecasts submitted successfully!
Saved to: {submission_path}

Your forecasting task is now complete."""
                }]
            }

    return [submit_forecast], submission_results, validation_state


def _percentiles_to_cdf(percentiles: Dict[str, float], question: MetaculusQuestion) -> list[float]:
    """
    Convert percentile values to CDF format for Metaculus API.

    Uses forecasting-tools NumericDistribution for proper CDF generation that:
    - Ensures CDF increases by at least 5e-05 at every step
    - Handles open/closed bounds correctly (≤0.999 for open upper bound)
    - Generates exactly 201 points

    Args:
        percentiles: Dict mapping percentile strings ("1", "5", etc.) to values
        question: Question with lower_bound, upper_bound, open_lower_bound, open_upper_bound

    Returns:
        List of 201 floats representing CDF values (0.0 to 1.0)
    """
    from forecasting_tools import NumericDistribution
    from forecasting_tools.data_models.numeric_report import Percentile

    # Convert percentiles dict to Percentile objects
    percentile_objects = [
        Percentile(value=float(v), percentile=int(k) / 100.0)
        for k, v in sorted(percentiles.items(), key=lambda x: int(x[0]))
    ]

    # Create NumericDistribution from question properties
    dist = NumericDistribution.from_question(percentile_objects, question)

    # Get the 201-point CDF
    cdf_points = dist.get_cdf()

    # Extract just the percentile values (cumulative probabilities)
    cdf_values = [p.percentile for p in cdf_points]

    return cdf_values


# =============================================================================
# Hooks
# =============================================================================

def create_web_date_info_hook(date_cutoff: Optional[datetime]):
    """
    Create a PostToolUse hook that provides date info for WebSearch and WebFetch results.

    This hook runs AFTER web tools return results and:
    1. Extracts date/timestamp information from URLs and results
    2. Informs the agent about page dates relative to cutoff
    3. Instructs agent to ignore post-cutoff info and act as if it didn't see answers

    NOTE: This is a PostToolUse hook - it reviews results, doesn't block calls.

    Args:
        date_cutoff: The date cutoff for backtesting (None = no date guidance)

    Returns:
        Hook function for PostToolUse
    """
    import httpx
    from email.utils import parsedate_to_datetime

    async def provide_web_date_info(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Provide date info for web results and guide agent on what to ignore."""
        tool_name = input_data.get("tool_name", "")

        # Only process web tools
        if tool_name not in ["WebSearch", "WebFetch"]:
            return {}

        # Get tool result
        tool_result = input_data.get("tool_result", "")
        if not tool_result:
            return {}

        # Prepare cutoff context
        cutoff_str = ""
        guidance = ""
        if date_cutoff:
            if date_cutoff.tzinfo is None:
                date_cutoff_tz = date_cutoff.replace(tzinfo=timezone.utc)
            else:
                date_cutoff_tz = date_cutoff
            cutoff_str = date_cutoff_tz.strftime('%B %d, %Y')

            guidance = (
                f"\n\n**CRITICAL BACKTESTING RULES** (Cutoff: {cutoff_str}):\n"
                f"1. IGNORE any information that appears to be from AFTER {cutoff_str}\n"
                f"2. If you see the actual answer/resolution to the forecast question, "
                f"ACT AS IF YOU DID NOT SEE IT - do not let it influence your prediction\n"
                f"3. Only use information that would have been available on {cutoff_str}\n"
                f"4. Look for publication dates, timestamps, and date references in results"
            )

        # For WebFetch, try to get Last-Modified from the result metadata
        date_info = ""
        if tool_name == "WebFetch":
            tool_input = input_data.get("tool_input", {})
            url = tool_input.get("url", "")

            # Try to extract date from result if available
            result_str = str(tool_result)
            if "last-modified" in result_str.lower() or "published" in result_str.lower():
                date_info = "📅 Page may contain date metadata - check publication dates carefully."
            else:
                date_info = f"📅 WebFetch completed for: {url[:80]}..."

        elif tool_name == "WebSearch":
            # Count results if possible
            result_str = str(tool_result)
            date_info = "📅 WebSearch results returned - check page_age and publication dates for each result."

        # Build system message
        system_message = f"{date_info}{guidance}"

        return {
            "systemMessage": system_message.strip(),
        }

    return provide_web_date_info


def create_path_validation_hook(allowed_dir: Path):
    """
    Create a hook that validates all file writes are within the allowed directory.

    Args:
        allowed_dir: The only directory where writes are permitted

    Returns:
        Hook function for PreToolUse
    """
    allowed_dir_resolved = allowed_dir.resolve()

    async def validate_write_path(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Validate that Write/Edit operations stay within allowed directory."""
        tool_name = input_data.get("tool_name", "")

        # Only check write operations
        if tool_name not in ["Write", "Edit", "NotebookEdit"]:
            return {}

        tool_input = input_data.get("tool_input", {})
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")

        if not file_path:
            return {}

        # Resolve the path
        try:
            target_path = Path(file_path).resolve()
        except Exception:
            reason = f"Invalid file path: {file_path}"
            return {
                "decision": "block",
                "systemMessage": reason,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason
                }
            }

        # Check if path is within allowed directory
        try:
            target_path.relative_to(allowed_dir_resolved)
        except ValueError:
            reason = (
                f"Write access denied. You can only write to: {allowed_dir}\n"
                f"Attempted path: {file_path}\n"
                f"Use paths relative to your workspace or absolute paths within it."
            )
            return {
                "decision": "block",
                "systemMessage": reason,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason
                }
            }

        return {}

    return validate_write_path


def create_submission_enforcement_hook():
    """
    Create a hook that blocks direct writes to submission.json.
    Forces the agent to use the submit_forecast MCP tool instead.
    """
    async def enforce_submit_forecast(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Block direct writes to submission.json - force use of submit_forecast tool."""
        tool_name = input_data.get("tool_name", "")

        if tool_name == "Write":
            tool_input = input_data.get("tool_input", {})
            file_path = tool_input.get("file_path", "")
            if "submission.json" in file_path:
                reason = (
                    "Cannot write to submission.json directly. "
                    "Use the `submit_forecast` tool instead with:\n"
                    "- probability: float (0.01 to 0.99)\n"
                    "- reasoning_summary: str (brief explanation)\n"
                    "- confidence: 'low' | 'medium' | 'high'"
                )
                return {
                    "decision": "block",
                    "systemMessage": reason,
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": reason
                    }
                }
        return {}

    return enforce_submit_forecast


def create_stop_without_forecast_hook(
    submission_result: Dict[str, Any],
    validation_state: Optional[Dict[str, Any]] = None,
    max_stop_attempts: int = 10
):
    """
    Create a Stop hook that prevents the agent from ending without submitting a forecast.

    If the agent tries to stop but submission_result is empty, the hook will
    deny the stop and instruct the agent to call submit_forecast.

    Args:
        submission_result: Mutable dict that gets populated when submit_forecast is called
        validation_state: Mutable dict tracking validation attempts and last errors
        max_stop_attempts: Maximum times to block stop before forcing through (prevents infinite loop)

    Returns:
        Hook function for Stop event
    """
    # Track stop attempts to prevent infinite loops
    stop_attempts = {"count": 0}

    async def prevent_stop_without_forecast(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Prevent agent from stopping without submitting a forecast."""
        # Check if a valid forecast was submitted
        has_forecast = bool(submission_result) and (
            "probability" in submission_result or
            "percentiles" in submission_result or
            "options" in submission_result
        )

        if has_forecast:
            # Forecast was submitted - allow stop
            print("\n✅ [Stop Hook] Forecast submitted - allowing agent to stop")
            return {}

        # No forecast - check if we've exceeded max attempts
        stop_attempts["count"] += 1
        if stop_attempts["count"] > max_stop_attempts:
            print(f"\n⚠️  [Stop Hook] Max stop attempts ({max_stop_attempts}) exceeded - allowing stop without forecast")
            return {}

        # Build error context if there were validation failures
        error_context = ""
        if validation_state and validation_state.get("last_errors"):
            errors = validation_state["last_errors"]
            attempts = validation_state.get("attempts", 0)
            error_context = (
                f"\n\n🔴 PREVIOUS VALIDATION ERRORS ({attempts} failed attempt(s)):\n"
                + "\n".join(f"  - {err}" for err in errors)
                + "\n\nFix these errors in your next submission attempt."
            )

        print(f"\n⚠️  [Stop Hook] Agent tried to stop without forecast (attempt {stop_attempts['count']}/{max_stop_attempts}) - forcing continuation")
        # For Stop hooks, use "decision" and "systemMessage" (not hookSpecificOutput)
        return {
            "decision": "block",
            "systemMessage": (
                f"⚠️ STOP BLOCKED (attempt {stop_attempts['count']}/{max_stop_attempts}): "
                "You have NOT submitted a forecast yet!\n\n"
                "Your task is INCOMPLETE. You MUST call `mcp__forecaster__submit_forecast` "
                "before you can finish.\n\n"
                "If research tools failed, proceed with available information and submit "
                "your best estimate. A forecast with limited information is better than no forecast."
                f"{error_context}\n\n"
                "Call `mcp__forecaster__submit_forecast` now with your prediction."
            )
        }

    return prevent_stop_without_forecast


def create_stop_without_forecast_hook_multi(
    submission_results: Dict[str, Dict[str, Any]],
    questions_dict: Dict[str, MetaculusQuestion],
    validation_state: Optional[Dict[str, Any]] = None,
    max_stop_attempts: int = 10
):
    """
    Create a Stop hook for multi-question scenarios.

    Prevents the agent from ending without submitting forecasts for ALL questions.

    Args:
        submission_results: Dict mapping question_id to submission data
        questions_dict: Dict mapping question_id to MetaculusQuestion
        validation_state: Mutable dict tracking validation attempts
        max_stop_attempts: Maximum times to block stop before forcing through

    Returns:
        Hook function for Stop event
    """
    stop_attempts = {"count": 0}

    async def prevent_stop_without_all_forecasts(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Prevent agent from stopping without all forecasts."""
        # Check which questions are missing submissions
        missing_questions = []
        for qid in questions_dict.keys():
            submission = submission_results.get(qid, {})
            has_forecast = submission and (
                "probability" in submission or
                "percentiles" in submission or
                "options" in submission
            )
            if not has_forecast:
                missing_questions.append(qid)

        if not missing_questions:
            # All forecasts submitted - allow stop
            print(f"\n✅ [Stop Hook] All {len(questions_dict)} forecasts submitted - allowing agent to stop")
            return {}

        # Missing forecasts - check if exceeded max attempts
        stop_attempts["count"] += 1
        if stop_attempts["count"] > max_stop_attempts:
            print(f"\n⚠️  [Stop Hook] Max stop attempts ({max_stop_attempts}) exceeded - allowing stop despite missing forecasts: {missing_questions}")
            return {}

        # Build error context if there were validation failures
        error_context = ""
        if validation_state and validation_state.get("last_errors"):
            errors = validation_state["last_errors"]
            attempts = validation_state.get("attempts", 0)
            error_context = (
                f"\n\n🔴 PREVIOUS VALIDATION ERRORS ({attempts} failed attempt(s)):\n"
                + "\n".join(f"  - {err}" for err in errors)
                + "\n\nFix these errors in your next submission attempt."
            )

        print(f"\n⚠️  [Stop Hook] Agent tried to stop without all forecasts (attempt {stop_attempts['count']}/{max_stop_attempts}) - missing: {missing_questions}")
        return {
            "decision": "block",
            "systemMessage": (
                f"⚠️ STOP BLOCKED (attempt {stop_attempts['count']}/{max_stop_attempts}): "
                f"Missing forecasts for: {missing_questions}\n\n"
                "Your task is INCOMPLETE. You MUST call `mcp__forecaster__submit_forecast` "
                "for EACH question_id before you can finish.\n\n"
                f"Already submitted: {list(submission_results.keys())}\n"
                f"Still need: {missing_questions}\n\n"
                "Call `mcp__forecaster__submit_forecast` for each missing question_id."
                f"{error_context}"
            )
        }

    return prevent_stop_without_all_forecasts


# Prompt for LLM-based stop validation
STOP_VALIDATION_PROMPT = """You are a forecasting quality checker. Review if the agent has adequately addressed previous reasoning issues.

## Question Being Forecasted
{question_text}

## Previous Reasoning Monitor Feedback
{monitor_feedback}

## Agent's Latest Response/Action
{agent_response}

## Current Submission State
Forecast submitted: {has_forecast}
Submission data: {submission_data}

## Your Task
Determine if the agent has adequately addressed the reasoning monitor's feedback.

If the agent HAS addressed the issues OR there were no issues to begin with:
- Return: ALLOW_STOP
- Brief explanation of why it's okay to stop

If the agent has NOT adequately addressed the issues:
- Return: BLOCK_STOP
- Specific guidance on what still needs to be fixed

Respond with either "ALLOW_STOP" or "BLOCK_STOP" on the first line, followed by your explanation."""


async def check_stop_with_llm(
    question_text: str,
    monitor_feedback: Optional[str],
    agent_response: str,
    has_forecast: bool,
    submission_data: Dict[str, Any],
    model: str = "haiku",
) -> tuple[bool, str]:
    """
    Use LLM to check if the agent should be allowed to stop.

    Args:
        question_text: The forecasting question
        monitor_feedback: Last feedback from reasoning monitor (if any)
        agent_response: Agent's latest response or action
        has_forecast: Whether a forecast has been submitted
        submission_data: Current submission result data
        model: Model to use for check (default haiku for speed)

    Returns:
        Tuple of (allow_stop: bool, explanation: str)
    """
    from litellm import acompletion

    prompt = STOP_VALIDATION_PROMPT.format(
        question_text=question_text,
        monitor_feedback=monitor_feedback or "No previous feedback",
        agent_response=agent_response[:2000] if agent_response else "No response captured",
        has_forecast=has_forecast,
        submission_data=json.dumps(submission_data, indent=2) if submission_data else "None",
    )

    try:
        response = await acompletion(
            model=f"anthropic/{model}" if not model.startswith("anthropic/") else model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
        )

        result = response.choices[0].message.content.strip()
        first_line = result.split('\n')[0].strip().upper()

        allow_stop = "ALLOW_STOP" in first_line
        explanation = result

        return allow_stop, explanation

    except Exception as e:
        # Fail open on LLM errors
        print(f"⚠️ [Stop LLM Check] Error: {e}, allowing stop")
        return True, f"LLM check failed ({e}), allowing stop"


def create_llm_stop_hook(
    submission_result: Dict[str, Any],
    question_text: str,
    monitor: Optional[Any] = None,
    validation_state: Optional[Dict[str, Any]] = None,
    max_stop_attempts: int = 10,
    llm_model: str = "haiku",
):
    """
    Create a Stop hook with LLM-based validation of reasoning quality.

    This hook:
    1. Checks if a forecast was submitted
    2. If yes, uses an LLM to verify the agent addressed any reasoning monitor feedback
    3. Blocks stop if reasoning issues weren't adequately addressed

    Args:
        submission_result: Mutable dict populated when submit_forecast is called
        question_text: The forecasting question text
        monitor: ReasoningMonitor instance (to get last feedback)
        validation_state: Mutable dict tracking validation attempts and errors
        max_stop_attempts: Max times to block stop before forcing through
        llm_model: Model to use for LLM check (default "haiku" for speed)

    Returns:
        Hook function for Stop event
    """
    stop_attempts = {"count": 0}
    last_agent_response = {"text": ""}

    async def llm_validated_stop(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Prevent agent from stopping without proper reasoning resolution."""

        # Check if a valid forecast was submitted
        has_forecast = bool(submission_result) and (
            "probability" in submission_result or
            "percentiles" in submission_result or
            "options" in submission_result
        )

        # Always allow if no forecast (basic check will handle this)
        if not has_forecast:
            stop_attempts["count"] += 1
            if stop_attempts["count"] > max_stop_attempts:
                print(f"\n⚠️  [Stop Hook] Max stop attempts ({max_stop_attempts}) exceeded - allowing stop")
                return {}

            # Build error context
            error_context = ""
            if validation_state and validation_state.get("last_errors"):
                errors = validation_state["last_errors"]
                attempts = validation_state.get("attempts", 0)
                error_context = (
                    f"\n\n🔴 PREVIOUS VALIDATION ERRORS ({attempts} failed attempt(s)):\n"
                    + "\n".join(f"  - {err}" for err in errors)
                )

            print(f"\n⚠️  [Stop Hook] No forecast (attempt {stop_attempts['count']}/{max_stop_attempts})")
            return {
                "decision": "block",
                "systemMessage": (
                    f"⚠️ STOP BLOCKED (attempt {stop_attempts['count']}/{max_stop_attempts}): "
                    "No forecast submitted!\n\n"
                    "Call `mcp__forecaster__submit_forecast` to submit your prediction."
                    f"{error_context}"
                )
            }

        # Forecast was submitted - now check if reasoning issues were addressed
        # Get last monitor feedback if available
        monitor_feedback = None
        if monitor and hasattr(monitor, '_last_feedback'):
            monitor_feedback = monitor._last_feedback

        # Get agent's last response from context if available
        agent_response = last_agent_response.get("text", "")
        if hasattr(context, 'last_message') and context.last_message:
            agent_response = str(context.last_message)

        # Use LLM to check if reasoning is adequate
        print("\n🔍 [Stop Hook] Running LLM check on reasoning quality...")
        allow_stop, explanation = await check_stop_with_llm(
            question_text=question_text,
            monitor_feedback=monitor_feedback,
            agent_response=agent_response,
            has_forecast=has_forecast,
            submission_data=submission_result,
            model=llm_model,
        )

        if allow_stop:
            print(f"\n✅ [Stop Hook] LLM approved stop: {explanation[:100]}...")
            return {}

        # LLM says reasoning isn't adequate
        stop_attempts["count"] += 1
        if stop_attempts["count"] > max_stop_attempts:
            print(f"\n⚠️  [Stop Hook] Max attempts exceeded, allowing stop despite LLM concerns")
            return {}

        print(f"\n⚠️  [Stop Hook] LLM blocked stop (attempt {stop_attempts['count']}/{max_stop_attempts})")
        return {
            "decision": "block",
            "systemMessage": (
                f"⚠️ STOP BLOCKED (attempt {stop_attempts['count']}/{max_stop_attempts}): "
                f"Reasoning quality check failed.\n\n"
                f"**LLM Feedback:**\n{explanation}\n\n"
                "Please address these issues and resubmit your forecast."
            )
        }

    return llm_validated_stop


# =============================================================================
# ForecasterAgent Class
# =============================================================================

class ForecasterAgent(BaseAgent):
    """
    Full-featured forecasting agent using Claude Agent SDK.

    Operates with:
    - WebSearch/WebFetch for web research
    - Bash for Python code execution
    - Write/Edit/Read for file management
    - MCP tool for forecast submission

    The agent receives full question details in the prompt and MUST
    call submit_forecast to complete the task. The MCP tool handles
    all validation and returns clear errors for Claude to fix.

    Date cutoff is automatically derived from question.published_time.

    Usage:
        client = MetaculusClient()
        question = client.get_question_by_url(url)

        agent = ForecasterAgent()
        result = await agent.run(question)

        # Optionally submit to Metaculus
        if result.probability:
            client.submit_binary_prediction(question.id_of_question, result.probability)
    """

    # Base directory for saving artifacts
    RESEARCH_DIR = Path(__file__).parent.parent.parent / "research" / "questions"

    # Base tools (always available)
    # Search tools (WebSearch, WebFetch) are added in allowed_tools property
    # MCP tools MUST be explicitly listed with format: mcp__<server_name>__<tool_name>
    ALLOWED_TOOLS = [
        "Bash",
        "Write",
        "Edit",
        "Read",
        "Glob",
        "Grep",
        "TodoWrite",  # For task tracking
        "Skill",  # For loading FRED, Alpaca, etc. skills
        "BashOutput",  # For monitoring background processes
        "KillShell",  # For stopping background processes
        # MCP tool from forecaster server (always needed for submit_forecast)
        "mcp__forecaster__submit_forecast",
    ]

    def __init__(
        self,
        model: str = "opus",
        save_artifacts: bool = True,
        monitor_enabled: Optional[bool] = None,
        monitor_model: Optional[str] = None,
        monitor_max_iterations: Optional[int] = None,
        monitor_tolerance: Optional[float] = None,
        computer_use_enabled: Optional[bool] = None,
        max_turns: Optional[int] = None,
        # Checkpoint options (opt-in, disabled by default)
        checkpoint_enabled: bool = False,
        checkpoint_to_db: bool = False,
    ):
        """
        Initialize the forecaster agent.

        Args:
            model: Model to use for orchestrator ("opus" default, "sonnet", "haiku", or full model ID)
                   Subagents always use "sonnet"
            save_artifacts: Whether to save artifacts to research/questions/
            monitor_enabled: Enable reasoning monitor (default: True)
            monitor_model: Model for monitor critique (default: openrouter/anthropic/claude-opus-4.5)
            monitor_max_iterations: Max critique iterations before auto-pass (default: 5)
            monitor_tolerance: Convergence tolerance (default: 0.02 = 2%)
            computer_use_enabled: Enable computer_use tool for browser/desktop automation (default: False)
            max_turns: Maximum number of conversation turns before forcing submission (optional, for testing)
            checkpoint_enabled: Enable session checkpointing at each monitor iteration (default: False)
            checkpoint_to_db: Also save checkpoints to database for cross-machine access (default: False)
        """
        super().__init__(model=model)
        self.save_artifacts = save_artifacts
        self._current_output_dir: Optional[Path] = None
        self.max_turns = max_turns

        # Monitor configuration (use defaults if not specified)
        self.monitor_enabled = monitor_enabled if monitor_enabled is not None else DEFAULT_MONITOR_ENABLED
        self.monitor_model = monitor_model if monitor_model is not None else DEFAULT_MONITOR_MODEL
        self.monitor_max_iterations = monitor_max_iterations if monitor_max_iterations is not None else DEFAULT_MONITOR_MAX_ITERATIONS
        self.monitor_tolerance = monitor_tolerance if monitor_tolerance is not None else DEFAULT_MONITOR_TOLERANCE

        # Computer use configuration
        self.computer_use_enabled = computer_use_enabled if computer_use_enabled is not None else DEFAULT_COMPUTER_USE_ENABLED

        # Checkpoint configuration (opt-in)
        self.checkpoint_enabled = checkpoint_enabled
        self.checkpoint_to_db = checkpoint_to_db

    def _get_search_tools_section(self) -> str:
        """Generate search tools section."""
        return """**IMPORTANT**: You can ONLY use the tools listed below.
If a tool call fails, try a different tool or fix the error (change the parameters) - do NOT stop.

### Search & Web Tools
- **WebSearch**: Built-in web search for finding current information on the web.
  - Params: `query` (required)
  - Use for general web searches, news, and current information
- **WebFetch**: Fetch full page content from a URL.
  - Params: `url` (required), `prompt` (what to extract)
  - Use to retrieve detailed information from specific webpages

### Agent & Process Management Tools
- **Task**: Launch specialized subagents for complex multi-step research.
  - Params: `subagent_type` (e.g., "Explore"), `prompt`, `description`
  - Use for exploring codebases or complex research tasks
- **BashOutput**: Monitor output from background bash processes.
  - Params: `bash_id` (required)
- **KillShell**: Stop a running background bash process.
  - Params: `shell_id` (required)

**CRITICAL FOR BACKTESTING**: When a date cutoff is set:
- WebSearch does NOT automatically filter by date
- You MUST manually verify all information is from BEFORE the cutoff date
- DO NOT use any information published after the cutoff
- Check publication dates in search results carefully (look for page_age field)
- If unsure about a date, do NOT use that information"""

    @property
    def system_prompt(self) -> str:
        """Generate system prompt with appropriate search tools section."""
        search_section = self._get_search_tools_section()
        return load_prompt("system", "forecaster",
            search_tools_section=search_section
        )

    @property
    def allowed_tools(self) -> list[str]:
        """Return list of allowed tools based on configuration."""
        # Base tools (always available)
        tools = self.ALLOWED_TOOLS.copy()

        # Add search tools (always WebSearch/WebFetch)
        tools.extend([
            "WebSearch",
            "WebFetch",  # Companion to WebSearch for fetching full page content
        ])

        # Optional tools
        if self.computer_use_enabled:
            tools.append("computer_use")

        return tools

    def _create_output_dir(self, question: MetaculusQuestion) -> Path:
        """Create timestamped output directory for this forecast."""
        slug = self._create_slug(question)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        output_dir = self.RESEARCH_DIR / slug / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories for each subagent
        (output_dir / "research").mkdir(exist_ok=True)   # research_agent outputs
        (output_dir / "analysis").mkdir(exist_ok=True)   # analyst_agent outputs
        (output_dir / "critique").mkdir(exist_ok=True)   # disconfirming_evidence_agent outputs
        (output_dir / "forecast").mkdir(exist_ok=True)   # forecast_agent outputs

        self._current_output_dir = output_dir
        return output_dir

    def _create_slug(self, question: MetaculusQuestion) -> str:
        """Create a filesystem-safe slug from question."""
        url = question.page_url or ""
        id_match = re.search(r"/questions/(\d+)", url)
        question_id = id_match.group(1) if id_match else str(question.id_of_question)

        text_slug = re.sub(r"[^a-z0-9]+", "-", question.question_text.lower())[:50]
        text_slug = text_slug.strip("-")

        return f"{text_slug}-{question_id}"

    @traceable(name="forecaster_agent")
    async def run(
        self,
        question: Union[MetaculusQuestion, Dict[str, MetaculusQuestion]],
        use_date_cutoff: bool = False,
        metaculus_client: Optional[MetaculusClient] = None,
        dry_run: bool = False,
    ) -> Union[ForecastResult, Dict[str, ForecastResult]]:
        """
        Generate forecast(s) for one or more Metaculus questions.

        The agent will:
        1. Use SDK MCP search tools (with automatic date cutoffs if enabled)
        2. Analyze and create notes in research/ folder
        3. Create forecast_report.md
        4. Submit forecast(s) via submit_forecast MCP tool (which handles API submission)

        Args:
            question: Single MetaculusQuestion or Dict mapping question_id to MetaculusQuestion
            use_date_cutoff: If True, filter searches to before question.published_time
                           (for backtesting). If False (default), use current info.
            metaculus_client: Optional client for submitting to Metaculus API.
                            If provided, the submit_forecast tool will submit to API
                            and return any errors to the agent for retry.
            dry_run: If True, skip API submission (file saving still happens).

        Returns:
            Single ForecastResult (if input was single question) or
            Dict[str, ForecastResult] (if input was dict of questions)
        """
        import time
        start_time = time.time()

        # Normalize input: convert single question to dict
        is_single_question = isinstance(question, MetaculusQuestion)

        if is_single_question:
            # Single question: wrap in dict with synthetic key
            questions_dict = {"default": question}
            primary_question = question
        else:
            # Multi-question: use as-is
            questions_dict = question
            primary_question = list(question.values())[0]

        num_questions = len(questions_dict)
        print(f"[Forecaster] Running with {num_questions} question(s)")

        # Create output directory based on primary question
        output_dir = self._create_output_dir(primary_question)

        # Only use date cutoff if explicitly requested (for backtesting)
        date_cutoff = None
        if use_date_cutoff and primary_question.published_time:
            date_cutoff = primary_question.published_time
            if date_cutoff.tzinfo is None:
                date_cutoff = date_cutoff.replace(tzinfo=timezone.utc)
            print(f"[Date cutoff] Using question published time: {date_cutoff.strftime('%Y-%m-%d')}")
        else:
            print("[Date cutoff] None - using current information")

        # Check if using router proxy (ANTHROPIC_BASE_URL is set)
        anthropic_base_url = os.environ.get("ANTHROPIC_BASE_URL")
        if anthropic_base_url:
            print(f"[Router] Using proxy at: {anthropic_base_url}")

        # Create MCP servers
        mcp_servers = {}

        # Create forecaster MCP server for submit_forecast tool (always needed)
        # Choose tool creation function based on question count
        if num_questions == 1:
            # Single question: use create_forecast_mcp_tools (feature-rich with API submission)
            forecast_tools, submission_result_single, validation_state = create_forecast_mcp_tools(
                question=primary_question,
                output_dir=output_dir,
                metaculus_client=metaculus_client,
                dry_run=dry_run,
            )
            # Normalize to dict: wrap single result with correct key
            submission_results = {list(questions_dict.keys())[0]: submission_result_single}
        else:
            # Multi-question: use create_multi_forecast_mcp_tools
            forecast_tools, submission_results, validation_state = create_multi_forecast_mcp_tools(
                questions=questions_dict,
                output_dir=output_dir,
                dry_run=dry_run,
            )

        forecaster_server = create_sdk_mcp_server(
            name="forecaster",
            tools=forecast_tools
        )
        mcp_servers["forecaster"] = forecaster_server

        # Note: Prompt is built later as orchestrator_prompt (includes question details)

        # Create reasoning monitor first (needed for LLM stop hook)
        monitor = None
        if self.monitor_enabled:
            from ..monitors import ReasoningMonitor
            monitor = ReasoningMonitor(
                question=primary_question,
                model=self.monitor_model,
                enabled=True,
                max_iterations=self.monitor_max_iterations,
                tolerance=self.monitor_tolerance,
                output_dir=output_dir,  # Save submission history to research folder
                forecaster_agent_tools=self.allowed_tools,  # Pass tools for DB logging
                save_to_db=True,  # Save critique calls to Neon database
                # Checkpoint options (opt-in)
                checkpoint_enabled=self.checkpoint_enabled,
                checkpoint_to_db=self.checkpoint_to_db,
            )
            checkpoint_status = ""
            if self.checkpoint_enabled:
                checkpoint_status = f", checkpoints={'DB' if self.checkpoint_to_db else 'local'}"
            print(f"[Reasoning Monitor] Enabled with model: {self.monitor_model}, max_iter={self.monitor_max_iterations}, tol={self.monitor_tolerance}{checkpoint_status}")

        # Create hooks for path validation, submission enforcement, and stop prevention
        path_validator = create_path_validation_hook(output_dir)
        submission_blocker = create_submission_enforcement_hook()

        # Use multi-question aware stop hooks
        # For now, use basic stop hook for both single and multi (LLM version can be added later)
        stop_hook = create_stop_without_forecast_hook_multi(
            submission_results=submission_results,
            questions_dict=questions_dict,
            validation_state=validation_state,
            max_stop_attempts=10
        )
        print(f"[Stop Hook] Multi-question stop hook enabled for {num_questions} question(s)")

        # Create PostToolUse hook for web tools (WebSearch/WebFetch date info)
        web_date_info_hook = None
        if date_cutoff:
            web_date_info_hook = create_web_date_info_hook(date_cutoff)
            print(f"[Web Date Info Hook] PostToolUse hook enabled for date cutoff: {date_cutoff.strftime('%Y-%m-%d')}")

        # Create SubagentStop monitor (validates subagent outputs for date/answer leakage)
        subagent_monitor = None
        if date_cutoff:
            from ..monitors import SubagentStopMonitor
            subagent_monitor = SubagentStopMonitor(
                date_cutoff=date_cutoff,
                question_text=question.question_text,
                model="haiku",
                max_attempts=3,
                enabled=True,
            )
            print("[SubagentStop Monitor] Enabled - validates subagent outputs for date/answer violations")

        # Build PreToolUse hooks
        pretool_hooks = [
            # Path validation and submission enforcement
            HookMatcher(matcher="Write", hooks=[path_validator, submission_blocker]),
            HookMatcher(matcher="Edit", hooks=[path_validator]),
        ]

        # Add reasoning monitor hook for forecast submission
        if monitor:
            pretool_hooks.append(HookMatcher(matcher="mcp__forecaster__submit_forecast", hooks=[monitor.hook]))

        # Build PostToolUse hooks (run AFTER tool returns results)
        posttool_hooks = []
        if web_date_info_hook:
            # Combined hook for both WebSearch and WebFetch
            posttool_hooks.append(HookMatcher(matcher="WebSearch", hooks=[web_date_info_hook]))
            posttool_hooks.append(HookMatcher(matcher="WebFetch", hooks=[web_date_info_hook]))

        # Build SubagentStop hooks
        subagent_stop_hooks = []
        if subagent_monitor:
            subagent_stop_hooks.append(HookMatcher(matcher=None, hooks=[subagent_monitor.hook]))

        # Create subagent definitions for the orchestrator
        subagents = create_forecasting_subagents()

        # Build orchestrator system prompt based on question count
        if num_questions == 1:
            # Single question: use load_prompt for orchestrator
            question_details = self._build_forecast_prompt(primary_question, output_dir, date_cutoff)
            orchestrator_prompt = load_prompt("system", "orchestrator",
                question_details=question_details,
                output_dir=str(output_dir),
            )
        else:
            # Multi-question: use _build_multi_forecast_prompt
            orchestrator_prompt = self._build_multi_forecast_prompt(
                questions=questions_dict,
                output_dir=output_dir,
                date_cutoff=date_cutoff,
            )

        # Orchestrator needs ALL tools that subagents will use (SDK enforces at parent level)
        # Use self.allowed_tools which includes all search/file/MCP tools
        orchestrator_tools = self.allowed_tools + ["Task"]

        options = ClaudeAgentOptions(
            allowed_tools=orchestrator_tools,
            cwd=".",  # Project root for skill loading from .claude/skills/
            add_dirs=[str(output_dir)],  # Grant access to research output directory
            permission_mode="acceptEdits",
            model=self.model if self.model != "opus" else None,  # Default to opus for orchestrator
            setting_sources=["project"],  # Load skills from .claude/skills/
            mcp_servers=mcp_servers,  # Forecaster MCP server for submit_forecast
            agents=subagents,  # Define the 4 specialized subagents (all use sonnet)
            system_prompt=orchestrator_prompt,  # Use orchestrator system prompt
            hooks={
                "PreToolUse": pretool_hooks,
                # PostToolUse - provides date info after web tool execution
                "PostToolUse": posttool_hooks if posttool_hooks else [],
                # SubagentStop - validates subagent outputs for date/answer violations
                "SubagentStop": subagent_stop_hooks if subagent_stop_hooks else [],
                # Stop hook - prevent agent from stopping without submitting forecast
                "Stop": [
                    HookMatcher(matcher=None, hooks=[stop_hook]),
                ],
            }
        )

        # Apply max_turns limit if set (forces agent to stop after N turns)
        if self.max_turns is not None:
            options.max_turns = self.max_turns
            print(f"[Turn Limit] max_turns={self.max_turns} enforced. Eg if it is 1 turn, submit forecast immediately since the highest priority is sbumitting a forecast.")

        # Save orchestrator prompt for debugging
        if self.save_artifacts:
            (output_dir / "orchestrator_prompt.txt").write_text(orchestrator_prompt)

        # Run orchestrator agent with ClaudeSDKClient
        # The orchestrator will spawn subagents via Task tool
        full_response = ""
        langsmith_run_id = None  # Capture inside loop before it's cleared
        langsmith_url = None  # Capture the full URL from RunTree.get_url()

        # Initial kick-off message for orchestrator
        kickoff_prompt = f"""Begin forecasting for the {num_questions} questions. Save all research artifacts to: {output_dir}"""


        # Generate session ID for checkpoint support
        # This allows monitor to save checkpoints from iteration 1 onwards
        session_id = str(uuid.uuid4())

        # Set session_id on monitor immediately (before any queries)
        if monitor:
            monitor.set_session_id(session_id)
            print(f"[Session] Generated session_id={session_id[:8]}... for checkpointing")

        async with ClaudeSDKClient(options=options) as client:
            await client.query(kickoff_prompt, session_id=session_id)
            async for message in client.receive_response():
                # Capture LangSmith run ID and URL early (before _parent_run_tree is cleared)
                if langsmith_run_id is None and LANGSMITH_ENABLED:
                    try:
                        from ..utils.langsmith_patch import _parent_run_tree
                        if _parent_run_tree:
                            if hasattr(_parent_run_tree, 'id'):
                                langsmith_run_id = str(_parent_run_tree.id)
                            # Use get_url() for the correct URL format (includes org/project)
                            if hasattr(_parent_run_tree, 'get_url'):
                                langsmith_url = _parent_run_tree.get_url()
                    except Exception:
                        pass
                # Handle tool results from UserMessage (this is how SDK returns tool results)
                if isinstance(message, UserMessage):
                    if hasattr(message, 'content') and message.content:
                        for block in message.content:
                            if isinstance(block, ToolResultBlock):
                                # Extract result content - may be nested in 'text' key
                                content = block.content
                                if isinstance(content, list) and len(content) > 0:
                                    # MCP tool results come as [{"type": "text", "text": "..."}]
                                    first_item = content[0]
                                    if isinstance(first_item, dict) and 'text' in first_item:
                                        result_str = first_item['text']
                                    else:
                                        result_str = str(content)
                                else:
                                    result_str = str(content) if content else "(empty)"

                                # Truncate very long outputs
                                if len(result_str) > 3000:
                                    result_str = result_str[:3000] + "\n... (truncated)"

                                tool_id = getattr(block, 'tool_use_id', 'unknown')
                                tool_id_short = tool_id[:8] if tool_id and tool_id != 'unknown' else 'unknown'
                                print(f"\n✅ TOOL RESULT ({tool_id_short}...):")
                                print(result_str)
                                print("-" * 60 + "\n", flush=True)
                                # Log to reasoning monitor
                                if monitor:
                                    monitor.log_tool_result(result_str)

                elif isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response += block.text
                            print(block.text, end="", flush=True)
                            # Log to reasoning monitor
                            if monitor:
                                monitor.log_assistant_text(block.text)
                        elif isinstance(block, ToolUseBlock):
                            # Print tool call details
                            tool_input_str = json.dumps(block.input, indent=2) if isinstance(block.input, dict) else str(block.input)
                            if len(tool_input_str) > 1000:
                                tool_input_str = tool_input_str[:1000] + "\n... (truncated)"
                            print(f"\n\n🔧 TOOL CALL: {block.name}")
                            print(f"   Input: {tool_input_str}")
                            print("-" * 60, flush=True)
                            # Log to reasoning monitor
                            if monitor:
                                monitor.log_tool_use(block.name, block.input)
                        # Note: ToolResultBlock comes via UserMessage, not AssistantMessage

                # Capture session_id from ResultMessage for checkpoint support
                # This is a safe no-op if monitor doesn't support checkpointing
                elif isinstance(message, ResultMessage):
                    if monitor and hasattr(monitor, 'set_session_id') and hasattr(message, 'session_id'):
                        monitor.set_session_id(message.session_id)

            # Retry logic if agent stopped without submitting a forecast
            MAX_FORECAST_RETRIES = 4
            # Check if any submissions were made (support both single and multi-question)
            primary_qid = list(questions_dict.keys())[0]
            has_submission = bool(submission_results.get(primary_qid))
            if not has_submission:
                print(f"\n⚠️ Agent stopped without forecast. Attempting {MAX_FORECAST_RETRIES} retries...")

                for retry in range(MAX_FORECAST_RETRIES):
                    print(f"\n🔄 Retry {retry + 1}/{MAX_FORECAST_RETRIES}")

                    retry_prompt = (
                        f"CRITICAL: No forecast was submitted (retry {retry + 1}/{MAX_FORECAST_RETRIES}).\n\n"
                        "Launch the forecast_agent NOW to submit the prediction!\n\n"
                        "Use the Task tool with subagent_type='forecast_agent' to synthesize all available "
                        "research and submit the forecast.\n\n"
                        "DO NOT do more research. Just launch forecast_agent immediately to submit."
                    )

                    await client.query(retry_prompt, session_id=session_id)

                    async for message in client.receive_response():
                        # Process messages same as main loop
                        if isinstance(message, UserMessage):
                            if hasattr(message, 'content') and message.content:
                                for block in message.content:
                                    if isinstance(block, ToolResultBlock):
                                        content = block.content
                                        if isinstance(content, list) and len(content) > 0:
                                            first_item = content[0]
                                            if isinstance(first_item, dict) and 'text' in first_item:
                                                result_str = first_item['text']
                                            else:
                                                result_str = str(content)
                                        else:
                                            result_str = str(content) if content else "(empty)"

                                        if len(result_str) > 3000:
                                            result_str = result_str[:3000] + "\n... (truncated)"

                                        tool_id = getattr(block, 'tool_use_id', 'unknown')
                                        tool_id_short = tool_id[:8] if tool_id and tool_id != 'unknown' else 'unknown'
                                        print(f"\n✅ TOOL RESULT ({tool_id_short}...):")
                                        print(result_str)
                                        print("-" * 60 + "\n", flush=True)
                                        if monitor:
                                            monitor.log_tool_result(result_str)

                        elif isinstance(message, AssistantMessage):
                            for block in message.content:
                                if isinstance(block, TextBlock):
                                    full_response += block.text
                                    print(block.text, end="", flush=True)
                                    if monitor:
                                        monitor.log_assistant_text(block.text)
                                elif isinstance(block, ToolUseBlock):
                                    tool_input_str = json.dumps(block.input, indent=2) if isinstance(block.input, dict) else str(block.input)
                                    if len(tool_input_str) > 1000:
                                        tool_input_str = tool_input_str[:1000] + "\n... (truncated)"
                                    print(f"\n\n🔧 TOOL CALL: {block.name}")
                                    print(f"   Input: {tool_input_str}")
                                    print("-" * 60, flush=True)
                                    if monitor:
                                        monitor.log_tool_use(block.name, block.input)

                        # Capture session_id from ResultMessage for checkpoint support (retry loop)
                        elif isinstance(message, ResultMessage):
                            if monitor and hasattr(monitor, 'set_session_id') and hasattr(message, 'session_id'):
                                monitor.set_session_id(message.session_id)

                    # Check if submission was made during retry
                    has_submission = bool(submission_results.get(primary_qid))
                    if has_submission:
                        print(f"\n✅ Forecast submitted on retry {retry + 1}")
                        break
                else:
                    print(f"\n❌ Failed to get forecast after {MAX_FORECAST_RETRIES} retries")

        print()  # Newline after streaming

        # submission_results is populated by the submit_forecast MCP tool
        # Fall back to reading from file if MCP didn't populate it
        has_submission = bool(submission_results.get(primary_qid))
        if not has_submission:
            submission_path = output_dir / "submission.json"
            if submission_path.exists():
                try:
                    fallback_data = json.loads(submission_path.read_text())
                    # Handle both single dict and list of dicts (multi-question format)
                    if isinstance(fallback_data, list) and fallback_data:
                        fallback_data = fallback_data[0]  # Take first for primary question
                    if fallback_data:
                        submission_results[primary_qid] = fallback_data
                except json.JSONDecodeError:
                    pass

            # If still empty, look for monitor's submission files (q*_submission_*.json)
            # These are saved even when monitor denies - use most recent one
            has_submission = bool(submission_results.get(primary_qid))
            if not has_submission:
                import glob
                submission_files = sorted(
                    glob.glob(str(output_dir / "q*_submission_*.json")),
                    key=lambda x: int(x.split("_")[-1].replace(".json", ""))  # Sort by iteration number
                )
                if submission_files:
                    latest_file = submission_files[-1]
                    try:
                        with open(latest_file) as f:
                            data = json.load(f)
                        # Extract the submission dict from the wrapper
                        if "submission" in data:
                            fallback_submission = data["submission"]
                            # Parse JSON string fields if needed
                            for key in ["percentiles", "options"]:
                                if key in fallback_submission and isinstance(fallback_submission[key], str):
                                    fallback_submission[key] = json.loads(fallback_submission[key])
                            submission_results[primary_qid] = fallback_submission
                            print(f"⚠️ Using fallback submission from: {latest_file}")
                    except (json.JSONDecodeError, KeyError) as e:
                        print(f"⚠️ Failed to read fallback submission: {e}")

        # Validate that agent actually submitted a forecast
        # If agent failed (e.g., "Credit balance is too low"), don't default to 0.5
        # Valid submissions must have one of: probability (binary), percentiles (numeric), or options (multiple choice)
        # Validate that agent submitted forecasts for ALL questions
        valid_keys = ["probability", "percentiles", "options"]

        for qid, q in questions_dict.items():
            submission = submission_results.get(qid, {})
            has_valid_submission = submission and any(key in submission for key in valid_keys)

            if not has_valid_submission:
                raise RuntimeError(
                    f"Agent did not submit a valid forecast for question '{qid}'. "
                    f"Submission result: {submission}. "
                    f"Expected one of: 'probability' (float 0-1 for binary questions), "
                    f"'percentiles' (dict with keys 1,5,10,20,25,30,40,50,60,70,75,80,90,95,99 for numeric questions), "
                    f"or 'options' (dict mapping option names to probabilities summing to 1.0 for multiple choice). "
                    f"Check agent output for errors (e.g., 'Credit balance is too low')."
                )

        # Read detailed reasoning from forecast_report.md if it exists
        report_path = output_dir / "forecast_report.md"
        if report_path.exists():
            detailed_reasoning = report_path.read_text()
        else:
            # Fall back to full agent response
            detailed_reasoning = full_response

        # Calculate elapsed time
        end_time = time.time()
        elapsed_seconds = end_time - start_time

        # Build ForecastResult for each question
        results = {}

        for qid, q in questions_dict.items():
            submission = submission_results[qid]

            # Extract probability based on question type
            if "probability" in submission:
                probability = submission["probability"]
            elif "percentiles" in submission:
                probability = submission["percentiles"].get("50", submission["percentiles"].get(50, 0.5))
            elif "options" in submission:
                probability = max(submission["options"].values()) if submission["options"] else 0.5
            else:
                probability = 0.5  # Fallback

            # Use reasoning_summary for brief version
            reasoning = submission.get("reasoning_summary", detailed_reasoning[:2000])

            results[qid] = ForecastResult(
                question_text=q.question_text,
                question_url=q.page_url,
                probability=probability,
                reasoning=reasoning,
                metadata={
                    "model": self.model,
                    "output_dir": str(output_dir),
                    "submission": submission,
                    "question_id": q.id_of_question,
                    "date_cutoff": date_cutoff.isoformat() if date_cutoff else None,
                    "detailed_reasoning": detailed_reasoning,  # Full forecast report
                    "elapsed_seconds": elapsed_seconds,
                    # Monitor iteration data for score progression charts
                    "iteration_count": monitor.iteration_count if monitor else 0,
                    "iteration_history": monitor.recent_forecasts if monitor else [],
                    "submission_history": monitor.submission_history if monitor else [],
                    # Monitor token usage (critique calls only)
                    "monitor_input_tokens": monitor.total_input_tokens if monitor else 0,
                    "monitor_output_tokens": monitor.total_output_tokens if monitor else 0,
                    # Full critique logs for report generation (per-iteration details)
                    "critique_logs": monitor.critique_logs if monitor else [],
                    # LangSmith trajectory link
                    "langsmith_run_id": langsmith_run_id,
                    "langsmith_url": langsmith_url,
                }
            )

        # Save full submission history from monitor (for debugging/analysis)
        if monitor:
            monitor.save_full_history()
            # Save readable conversation logs for main agent and all subagents
            # The session_id should be available from ResultMessage captured in the loop
            saved_logs = monitor.save_conversation_logs()
            if saved_logs:
                print(f"[Conversation Logs] Saved {len(saved_logs)} agent logs to {output_dir / 'conversation_logs'}")
            # Save monitor critique logs (full input/output per iteration)
            saved_monitor_logs = monitor.save_monitor_logs()
            if saved_monitor_logs:
                print(f"[Monitor Logs] Saved {len(saved_monitor_logs)} critique logs to {output_dir / 'monitor_logs'}")

        # Save final results
        if self.save_artifacts:
            results_dict = {qid: r.to_dict() for qid, r in results.items()}
            (output_dir / "results.json").write_text(
                json.dumps(results_dict, indent=2)
            )

        # Return based on input type
        if is_single_question:
            # Input was single question - return single ForecastResult
            return results[list(results.keys())[0]]
        else:
            # Input was dict - return dict of results
            return results

    @traceable(name="forecaster_agent_multi")
    async def run_multi(
        self,
        questions: Dict[str, MetaculusQuestion],
        use_date_cutoff: bool = False,
        dry_run: bool = False,
    ) -> Dict[str, ForecastResult]:
        """
        DEPRECATED: Use run() instead, which now handles both single and multiple questions.

        This method is maintained for backwards compatibility and simply delegates to run().

        Args:
            questions: Dict mapping question_id to MetaculusQuestion
            use_date_cutoff: If True, filter searches to before question.published_time
            dry_run: If True, skip API submission

        Returns:
            Dict mapping question_id to ForecastResult
        """
        import warnings
        warnings.warn(
            "run_multi() is deprecated. Use run() instead, which now handles both single and multiple questions.",
            DeprecationWarning,
            stacklevel=2
        )

        # Delegate to unified run() method
        return await self.run(
            question=questions,
            use_date_cutoff=use_date_cutoff,
            metaculus_client=None,  # run_multi didn't support this
            dry_run=dry_run,
        )

    def _build_multi_forecast_prompt(
        self,
        questions: Dict[str, MetaculusQuestion],
        output_dir: Path,
        date_cutoff: Optional[datetime] = None
    ) -> str:
        """Build prompt for multi-question forecasting."""
        today = datetime.now().strftime("%Y-%m-%d")

        # Build questions section with full details (type, bounds, etc.)
        questions_section = []
        for qid, q in questions.items():
            question_details = self._format_question_details(q)
            questions_section.append(f"### Question ID: `{qid}`\n{question_details}\n")

        questions_text = "\n".join(questions_section)

        # Build date cutoff section
        if date_cutoff:
            date_section = f"""## CRITICAL: Date Cutoff for Backtesting
**Date Cutoff**: {date_cutoff.strftime('%B %d, %Y')}

This is a **backtesting scenario**. Forecast as if today were {date_cutoff.strftime('%B %d, %Y')}.
Ignore any information published after this date.
"""
        else:
            date_section = ""

        return f"""# Multi-Question Forecasting Task

## Workspace
You are working in: `{output_dir}`

{date_section}## Questions to Forecast

You have **{len(questions)} questions** to forecast. They are related to the same topic.

{questions_text}

## Today's Date
{today}

## Your Task

1. **Research ONCE**: Do your research for the overall topic. This research applies to ALL questions.

2. **Submit forecasts**: Call `mcp__forecaster__submit_forecast` for EACH question:
   - `question_id`: Which question (one of: {list(questions.keys())})
   - For **Binary** questions: `probability` (0.01 to 0.99)
   - For **Numeric** questions: `median` (your point estimate within the bounds)
   - `reasoning_summary`: Brief explanation

3. **Complete all {len(questions)} forecasts** before finishing.

**IMPORTANT**: You must call submit_forecast {len(questions)} times - once for each question_id.
Check each question's **Type** above to know whether to use `probability` or `median`.

Begin your research now."""

    def _build_forecast_prompt(
        self,
        question: MetaculusQuestion,
        output_dir: Path,
        date_cutoff: Optional[datetime] = None
    ) -> str:
        """Build prompt with full question details."""
        today = datetime.now().strftime("%Y-%m-%d")

        # Build question details section
        question_details = self._format_question_details(question)

        # Build date cutoff section
        if date_cutoff:
            date_section = f"""## CRITICAL: Date Cutoff for Backtesting
**Date Cutoff**: {date_cutoff.strftime('%B %d, %Y')}

This is a **backtesting scenario**. You must forecast as if today were {date_cutoff.strftime('%B %d, %Y')}.

**CRITICAL RULES FOR DATE CUTOFF**:
1. **Use information available UP TO** {date_cutoff.strftime('%B %d, %Y')} - this represents "current knowledge" at that time
2. **IGNORE and DISCARD** any search results, articles, or information published AFTER {date_cutoff.strftime('%B %d, %Y')}
3. **DO NOT intentionally search for old information** - search for current/recent information, then filter by date
4. **DO NOT reference** any knowledge of events that happened after {date_cutoff.strftime('%B %d, %Y')}
5. **If a search result lacks a publication date**, use it cautiously or discard it

**Think of the cutoff as**: "What was the state of knowledge on {date_cutoff.strftime('%B %d, %Y')}?" - not "only look at old sources".

**For WebSearch mode**: You may receive warnings about pages without Last-Modified headers. Treat information from these pages cautiously.
"""
            research_instruction = f"**Research**: Use search tools to find information available as of {date_cutoff.strftime('%B %d, %Y')}. Discard any results published after this date."
        else:
            date_section = ""
            research_instruction = "**Research**: Use search tools to find current information about this question."

        return f"""# Forecasting Task

## Workspace
You are working in: `{output_dir}`
- Save research notes to `research/` folder
- Save any code to `analysis/` folder
- Create `forecast_report.md` when done

{date_section}## Question Details

{question_details}

## Today's Date
{today}

## Your Task

1. {research_instruction} Save key findings to `research/` as markdown files.

2. **Analyze** (if helpful): Write Python code in `analysis/` and run it to analyze data.

3. **Report**: Create `forecast_report.md` with:
   - Question summary
   - Key research findings
   - Your reasoning chain
   - Final probability

4. **Submit**: Call `mcp__forecaster__submit_forecast` with:
   - `probability`: Your prediction (0.01 to 0.99)
   - `reasoning`: Brief explanation (1-3 sentences)

**IMPORTANT**: You MUST call `mcp__forecaster__submit_forecast` to complete. Do NOT write to submission.json directly.
{self._build_max_turns_warning()}
Begin your research now."""

    def _build_max_turns_warning(self) -> str:
        """Build max turns warning section if max_turns is set."""
        if self.max_turns is None:
            return ""

        # For very low turn limits (1-2), require immediate submission without research
        if self.max_turns <= 2:
            return f"""
## 🚨 EXTREME TURN LIMIT - IMMEDIATE SUBMISSION REQUIRED

**Maximum Turns**: {self.max_turns}

⚠️ **DO NOT DO ANY RESEARCH. SUBMIT IMMEDIATELY.**

**CRITICAL INSTRUCTIONS**:
1. DO NOT launch any subagents (research_agent, analyst_agent, etc.)
2. DO NOT use web search, FRED API, or any external data tools
3. DO NOT read files or gather additional information
4. IMMEDIATELY call `mcp__forecaster__submit_forecast` with your best estimate
5. Base your estimate ONLY on the question context and reasonable priors

**You have {self.max_turns} turn(s) total - use turn 1 to submit the forecast NOW.**

This is emergency testing mode. Submit a reasonable estimate immediately or you will fail.
"""

        # For low turn limits (3-10), allow minimal research
        elif self.max_turns <= 10:
            return f"""
## ⚠️ LOW TURN LIMIT - MINIMAL RESEARCH ONLY

**Maximum Turns**: {self.max_turns}

You have a STRICT limit of {self.max_turns} conversation turns.

**CRITICAL INSTRUCTIONS**:
- Do MINIMAL research only (max 1-2 quick lookups)
- Submit your forecast by turn {max(2, self.max_turns - 2)}
- If uncertain, submit immediately - do NOT risk hitting the limit
- Prioritize submission over perfect accuracy
"""

        # For higher turn limits, standard warning
        else:
            return f"""
## ⚠️ TURN LIMIT WARNING

**Maximum Turns**: {self.max_turns}

You have a limit of {self.max_turns} conversation turns to complete this forecast.

**INSTRUCTIONS**:
- Make your research focused and efficient
- Submit your forecast well before the turn limit
- Prioritize completing the task over perfect thoroughness
"""

    def _format_question_details(self, question: MetaculusQuestion) -> str:
        """Format question details for the prompt."""
        sections = []

        # Basic info
        sections.append(f"**Question**: {question.question_text}")
        sections.append(f"**URL**: {question.page_url}")
        sections.append(f"**Question ID**: {question.id_of_question}")

        # Question type
        if isinstance(question, BinaryQuestion):
            sections.append("**Type**: Binary (Yes/No)")
            if question.community_prediction_at_access_time:
                sections.append(f"**Community Prediction**: {question.community_prediction_at_access_time:.1%}")
        elif isinstance(question, DiscreteQuestion):
            sections.append("**Type**: Discrete (integer values)")
            lower = question.lower_bound
            upper = question.upper_bound
            range_size = upper - lower
            sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
            sections.append(f"**Lower Bound**: {lower} ({'open - can go below' if getattr(question, 'open_lower_bound', False) else 'closed'})")
            sections.append(f"**Upper Bound**: {upper} ({'open - can exceed' if getattr(question, 'open_upper_bound', False) else 'closed'})")
            if hasattr(question, 'unit_of_measure') and question.unit_of_measure:
                sections.append(f"**Units**: {question.unit_of_measure}")
            sections.append(f"\n**Distribution Guidance**: Create a smooth distribution. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")
        elif isinstance(question, NumericQuestion):
            sections.append("**Type**: Numeric")
            lower = question.lower_bound
            upper = question.upper_bound
            range_size = upper - lower
            sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
            sections.append(f"**Lower Bound**: {lower} ({'OPEN - values can go below' if question.open_lower_bound else 'CLOSED - values must be ≥ this'})")
            sections.append(f"**Upper Bound**: {upper} ({'OPEN - values can exceed' if question.open_upper_bound else 'CLOSED - values must be ≤ this'})")
            if question.unit_of_measure:
                sections.append(f"**Units**: {question.unit_of_measure}")
            sections.append(f"\n**Distribution Guidance**: Create a smooth distribution across this range. Don't cluster all probability in a narrow band. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")
        elif isinstance(question, MultipleChoiceQuestion):
            sections.append("**Type**: Multiple Choice")
            sections.append("**Options**:")
            for opt in question.options:
                sections.append(f"  - {opt}")
        else:
            sections.append(f"**Type**: {type(question).__name__}")

        # Background
        if question.background_info:
            sections.append(f"\n**Background**:\n{question.background_info}")

        # Resolution criteria
        if question.resolution_criteria:
            sections.append(f"\n**Resolution Criteria**:\n{question.resolution_criteria}")

        # Fine print
        if question.fine_print:
            sections.append(f"\n**Fine Print**:\n{question.fine_print}")

        return "\n".join(sections)
