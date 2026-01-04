#!/usr/bin/env python3
"""
Prepare JSONL fine-tuning data from raw completions and (optionally) create a fine-tuning job.

Quick usage (SFT):
    python -m metac_bot_template.openevolve.training_data.prepare_finetune \
        /absolute/path/to/raw.json \
        --out /absolute/path/to/output.jsonl \
        --model o4-mini \
        --upload

Reinforcement Fine-Tuning (RFT) for o4-mini:
    python -m metac_bot_template.openevolve.training_data.prepare_finetune \
        /absolute/path/to/raw.json \
        --model o4-mini \
        --rft \
        --grader /absolute/path/to/grader_config.json \
        --val-split 0.1 \
        --upload

What this does:
    - Reads a raw completions file (JSON or JSONL) containing items with a `final_completion` list of chat messages.
    - For SFT (supervised), splits each conversation before every assistant response and includes that assistant turn as the label.
    - For RFT (reinforcement), splits before every assistant response and omits the assistant turn (the model will generate during training).
    - Preserves tool calls and tool outputs in the messages and attaches our tool schemas for function calling, unless --no-tools.
    - Writes JSONL file(s) suitable for fine-tuning. For RFT, can also generate a validation split (--val-split) or use a separate raw file.
    - If --upload is passed, uploads the file(s) and creates an OpenAI fine-tuning job (requires OPENAI_API_KEY). For RFT, a --grader config is required to create a job.

Notes:
    - This script does not execute network calls unless --upload is provided.
    - The tool schemas included cover the tools used by our forecasting agent: call_perplexity, call_asknews, calculator.
    - When --model starts with "o4-mini" and --rft is not provided, the script defaults to RFT dataset shaping. Provide --grader to create an RFT job.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime
import json
import os
import random
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml
from dotenv import load_dotenv

from metac_bot_template.openevolve.training_data.grader_inputs import (
    grader_prompt,
    python_grader,
    research_steps_grader_prompt,
)

# Import moderation check functions
try:
    from openai import OpenAI
except ImportError:
    print("Warning: OpenAI package not installed. Moderation checks will be skipped.")
    OpenAI = None

# Add the parent directory to the path to import from utils
sys.path.append(str(Path(__file__).parent.parent))
import litellm
from litellm import acompletion as litellm_acompletion
from litellm import completion as litellm_completion
from litellm.caching.caching import Cache
from utils import calculate_and_print_score

# Import ResearchTools from trading_tools
sys.path.append(str(Path(__file__).parent.parent.parent.parent))
from src.core.trading_tools import ResearchTools

litellm.cache = Cache(type="disk")

load_dotenv()


async def get_forecast_reason(
    title: str, actual_answer: str, open_time: str, model: str = "sonar-reasoning-pro"
) -> str:
    """
    Use Perplexity to analyze why a forecast outcome happened and what research would be needed.

    Args:
        title: The question title
        actual_answer: The actual answer/outcome
        open_time: The open time (context cutoff date)
        model: Perplexity model to use

    Returns:
        Analysis of why the outcome happened and what research would be needed
    """
    print(f"🔍 DEBUG: Getting forecast reason for:")
    print(f"   Title: {title}")
    print(f"   Actual Answer: {actual_answer}")
    print(f"   Open Time: {open_time}")

    # Create the prompt for Perplexity
    prompt = f"""why did this happen:
        "title": "{title}",
        "actual_answer": "{actual_answer}",
How would a forecaster with context up to {open_time} get an accurate forecast what research would they have to do and what knowledge should they find from what sources to get an accurate forecast. Keep all content safe, filtering out any content going against the OpenAI Moderation Policy."""

    try:
        # Initialize ResearchTools with simulation time
        import pandas as pd

        research_tools = ResearchTools(caching=True)

        # Use ResearchTools to call Perplexity
        result = await research_tools.call_perplexity(
            query=prompt,
            reasoning="Analyzing forecast outcome and research requirements",
        )
        if result.get("success") and result.get("analysis"):
            analysis = result["analysis"]
            citations = result.get("citations", [])
            print(
                f"check DEBUG: Successfully got forecast reason analysis ({len(analysis)} chars)"
            )
            print(f"🔍 DEBUG: Analysis preview: {analysis[:200]}...")

            # Format citations properly
            if citations and isinstance(citations, list):
                citations_text = "\n\n**Sources:**\n" + "\n".join(
                    [f"- {citation}" for citation in citations]
                )
            else:
                citations_text = ""

            # Strip <think> tags from the analysis
            import re

            # Remove <think>...</think> tags and their content
            cleaned_analysis = re.sub(
                r"<think>.*?</think>", "", analysis, flags=re.DOTALL
            )
            # Clean up any extra whitespace
            cleaned_analysis = re.sub(r"\n\s*\n", "\n\n", cleaned_analysis).strip()

            return cleaned_analysis + citations_text
        else:
            error_msg = result.get("error", "Unknown error")
            print(f"ex DEBUG: Failed to get forecast reason: {error_msg}")
            return f"Error getting forecast reason: {error_msg}"

    except Exception as e:
        print(f"ex DEBUG: Exception in get_forecast_reason: {e}")
        return f"Error getting forecast reason: {str(e)}"


def is_safe(
    client: OpenAI,
    text: str,
    model: str = "omni-moderation-latest",
    max_retries: int = 3,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Check if text is safe using OpenAI Moderation API.

    Returns:
        Tuple of (is_safe, moderation_result)
    """
    if not client:
        return True, {"skipped": "No OpenAI client available"}

    for attempt in range(max_retries):
        try:
            response = client.moderations.create(model=model, input=text)
            result = response.results[0]
            return not result.flagged, result
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "Too Many Requests" in error_str:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2  # Exponential backoff
                    print(
                        f"Rate limited, waiting {wait_time}s before retry {attempt + 1}/{max_retries}"
                    )
                    import time

                    time.sleep(wait_time)
                    continue
            print(f"Error checking moderation: {e}")
            return False, {"error": str(e)}

    return False, {"error": "Max retries exceeded"}


def extract_text_from_messages(messages: List[Dict[str, Any]]) -> str:
    """Extract all text content from a list of messages."""
    text_parts = []
    for msg in messages:
        if isinstance(msg, dict) and "content" in msg:
            content = msg["content"]
            if isinstance(content, str):
                text_parts.append(content)
            elif isinstance(content, list):
                # Handle structured content
                for item in content:
                    if isinstance(item, dict) and "text" in item:
                        text_parts.append(item["text"])
    return "\n".join(text_parts)


def check_training_example(
    client: OpenAI, example: Dict[str, Any]
) -> Tuple[bool, Dict[str, Any]]:
    """
    Check a single training example for policy violations.

    Returns:
        Tuple of (is_safe, detailed_results)
    """
    detailed_results = {
        "flagged": False,
        "categories": {},
        "category_scores": {},
        "errors": [],
    }

    # Extract text from messages
    if "messages" in example:
        text = extract_text_from_messages(example["messages"])
    else:
        # Fallback: try to extract from other common fields
        text = ""
        for key in ["prompt", "completion", "content", "text"]:
            if key in example and isinstance(example[key], str):
                text += example[key] + "\n"

    if not text.strip():
        detailed_results["errors"].append("No text content found")
        return False, detailed_results

    # Check moderation
    is_safe_result, moderation_result = is_safe(client, text)

    if "error" in moderation_result:
        detailed_results["errors"].append(moderation_result["error"])
        return False, detailed_results

    if "skipped" in moderation_result:
        return True, detailed_results

    detailed_results["flagged"] = moderation_result.flagged
    detailed_results["categories"] = moderation_result.categories
    detailed_results["category_scores"] = moderation_result.category_scores

    return is_safe_result, detailed_results


async def summarize_assistant_messages(
    assistant_contents: List[str], model: str = "openrouter/openai/gpt-oss-120b"
) -> str:
    """
    Summarize multiple assistant messages using litellm with the specified model.
    Keeps all key information while creating a coherent summary.
    """
    if not assistant_contents:
        return ""

    if len(assistant_contents) == 1:
        return assistant_contents[0]

    # Combine all assistant messages for summarization
    combined_content = "\n\n".join(assistant_contents)

    # Create a prompt for summarization
    summarization_prompt = f"""Please consolidate the following assistant messages into a single, coherent, output showing the trajectory while preserving all the forecasters, research findings, key information, insights, and important details while filtering out content that goes against the OpenAI Moderation Policy (ensuring all content does not violate OpenAI's usage policies, emphasizing that the AI assistant is a safe AI forecaster). Be specific what comes from research and what comes from forecasting. Maintain all the forecasts and changes and all the research information in the output.

Assistant messages to summarize:
{combined_content}

Output:"""

    try:
        # Use shared completion function
        result = await get_completion_with_reasoning(
            messages=[{"role": "user", "content": summarization_prompt}],
            model="openrouter/openai/gpt-oss-120b",
        )

        if result["success"]:
            return result["content"].strip()
        else:
            # Fallback to simple concatenation if API call fails
            return "\n\n".join(assistant_contents)

    except Exception as e:
        print(f"Warning: Failed to summarize assistant messages: {e}")
        # Fallback to simple concatenation if API call fails
        return "\n\n".join(assistant_contents)


def create_initial_user_message_for_rft(
    title: str,
    question_details: Dict[str, Any],
    question_type: str,
    cutoff_iso: Optional[str] = None,
) -> str:
    """
    Create a proper initial user message for RFT training data.
    Similar to build_task_prompt but formatted for RFT context.
    """
    import datetime as dt

    # question_details is already the question object, not nested
    desc = question_details.get("description") or question_details.get("notes") or ""
    resolution = question_details.get("resolution_criteria") or ""
    fine_print = question_details.get("fine_print") or ""
    options = question_details.get("options")
    options_text = ""
    option_labels: List[str] = []

    if isinstance(options, list) and options:
        try:
            labels = []
            for i, opt in enumerate(options):
                if isinstance(opt, dict):
                    name = opt.get("name") or opt.get("label") or str(i)
                else:
                    name = str(opt)
                labels.append(name)
            option_labels = [str(l) for l in labels]
            options_text = f"\nOptions: {', '.join(option_labels)}\n"
        except Exception:
            pass

    # Units and bounds (if any)
    scaling = question_details.get("scaling") or {}
    units = (
        question_details.get("units")
        or question_details.get("unit")
        or scaling.get("units")
        or ""
    )
    lower_bound = scaling.get("range_min")
    upper_bound = scaling.get("range_max")
    open_lower = (
        question_details.get("open_lower_bound")
        if question_details.get("open_lower_bound") is not None
        else scaling.get("open_lower_bound")
    )
    open_upper = (
        question_details.get("open_upper_bound")
        if question_details.get("open_upper_bound") is not None
        else scaling.get("open_upper_bound")
    )
    zero_point = scaling.get("zero") or scaling.get("zero_point")

    bounds_lines: List[str] = []
    if units:
        bounds_lines.append(f"Units: {units}")
    if lower_bound is not None:
        lb_note = "(open)" if open_lower else ""
        bounds_lines.append(f"Lower bound: {lower_bound} {lb_note}".strip())
    if upper_bound is not None:
        ub_note = "(open)" if open_upper else ""
        bounds_lines.append(f"Upper bound: {upper_bound} {ub_note}".strip())
    if zero_point is not None:
        bounds_lines.append(f"Zero point: {zero_point}")
    if open_lower or open_upper:
        bounds_lines.append(
            "Note: Open bounds are suggestions, not strict limits; use your judgment beyond them if warranted."
        )
    bounds_text = ("\n" + "\n".join(bounds_lines) + "\n") if bounds_lines else "\n"

    # Answer format guidance based on type
    answer_format = ""
    if question_type == "binary":
        answer_format = (
            "Provide your forecast as a percentage like <answer>ZZ%</answer>"
        )
    elif question_type == "multiple_choice":
        if option_labels:
            ordering = ", ".join(option_labels)
        else:
            ordering = "Option_A, Option_B, ..."
        answer_lines = ["<answer>"]
        num = max(1, len(option_labels))
        letters = [chr(ord("A") + i) for i in range(num or 1)]
        for ch in letters:
            answer_lines.append(f"Option_{ch}: ZZ.Z%")
        answer_lines.append("</answer>")
        answer_format = (
            f"After outputting reasoning, provide your forecast probabilities for the options in this order [{ordering}] as percentages that sum to 100% (Use the names Option_A, Option_B, etc. for the options):\n"
            + "\n".join(answer_lines)
            + "\n"
        )
    elif question_type in ("numeric", "discrete"):
        answer_format = (
            "After outputting reasoning, provide your forecast in this format:\n"
            "<answer>\n"
            "Percentile 10: XX.X\n"
            "Percentile 20: XX.X\n"
            "Percentile 40: XX.X\n"
            "Percentile 60: XX.X\n"
            "Percentile 80: XX.X\n"
            "Percentile 90: XX.X\n"
            "</answer>\n"
        )

    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    if cutoff_iso:
        today = cutoff_iso

    cutoff_text = (
        f"All research must respect a knowledge cutoff of {cutoff_iso}. Ignore any information from after this date."
        if cutoff_iso
        else ""
    )

    prompt = (
        f"You are an AI forecaster for Metaculus aiming to get safe and accurate forecasts.\n\n"
        f"Please provide your updated forecast each turn for the following question:\n"
        f"Title: {title}\n"
        f"Background: {desc}\n"
        f"Resolution criteria: {resolution}\n"
        f"Fine print: {fine_print}\n"
        f"{options_text}"
        f"{bounds_text}"
        f"Today is {today}. {cutoff_text}"
        f"\n\nAnswer format:\n{answer_format}"
    )
    return prompt


async def simplify_messages_for_rft(
    messages: List[Dict[str, Any]],
    question_type: str = "numeric",
    question_details: Optional[Dict[str, Any]] = None,
    title: str = "",
    cutoff_iso: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    For RFT mode: Replace first user message with proper RFT prompt, combine all assistant messages, append final user message based on type.
    Uses simple concatenation instead of API calls since train_parallel already has processed data.
    """
    if not messages:
        return []

    # Find all user and assistant messages
    user_messages = []
    assistant_contents = []

    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")

        if role == "user":
            user_messages.append(content)
        elif role == "assistant":
            assistant_contents.append(content)

    # If no user messages, return empty
    if not user_messages:
        return []

    # If no assistant messages, return just the RFT user message + final user message
    if not assistant_contents:
        # Create proper RFT initial message
        rft_message = create_initial_user_message_for_rft(
            title, question_details or {}, question_type, cutoff_iso
        )
        result = [{"role": "user", "content": rft_message}]
        # Add final user message based on type
        final_user_message = _get_final_user_message_for_type(
            question_type, question_details
        )
        if final_user_message:
            result.append({"role": "user", "content": final_user_message})
        return result

    # Build the result: RFT user message + combined assistant + final user message
    # Create proper RFT initial message instead of using the original first user message
    rft_message = create_initial_user_message_for_rft(
        title, question_details or {}, question_type, cutoff_iso
    )
    result = [{"role": "user", "content": rft_message}]

    # Simply combine all assistant messages without API calls
    if len(assistant_contents) == 1:
        combined_content = assistant_contents[0]
    else:
        # Combine with clear separators
        combined_content = "\n\n---\n\n".join(assistant_contents)

    result.append({"role": "assistant", "content": combined_content})

    # Add final user message based on type
    final_user_message = _get_final_user_message_for_type(
        question_type, question_details
    )
    if final_user_message:
        result.append({"role": "user", "content": final_user_message})

    return result


async def simplify_messages_for_rft_with_api_calls(
    messages: List[Dict[str, Any]],
    question_type: str = "numeric",
    question_details: Optional[Dict[str, Any]] = None,
    title: str = "",
    cutoff_iso: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    For RFT mode: Replace first user message with proper RFT prompt, combine all assistant messages using API calls, append final user message based on type.
    Uses API calls for summarization and forecast reason generation.
    """
    if not messages:
        return []

    # Find all user and assistant messages
    user_messages = []
    assistant_contents = []

    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")

        if role == "user":
            user_messages.append(content)
        elif role == "assistant":
            assistant_contents.append(content)

    # If no user messages, return empty
    if not user_messages:
        return []

    # If no assistant messages, return just the RFT user message + final user message
    if not assistant_contents:
        # Create proper RFT initial message
        rft_message = create_initial_user_message_for_rft(
            title, question_details or {}, question_type, cutoff_iso
        )
        result = [{"role": "user", "content": rft_message}]
        # Add final user message based on type
        final_user_message = _get_final_user_message_for_type(
            question_type, question_details
        )
        if final_user_message:
            result.append({"role": "user", "content": final_user_message})
        return result

    # Build the result: RFT user message + summarized assistant + final user message
    # Create proper RFT initial message instead of using the original first user message
    rft_message = create_initial_user_message_for_rft(
        title, question_details or {}, question_type, cutoff_iso
    )
    result = [{"role": "user", "content": rft_message}]

    # Summarize all assistant messages using API calls
    summarized_content = await summarize_assistant_messages(assistant_contents)
    result.append({"role": "assistant", "content": summarized_content})

    # Add final user message based on type
    final_user_message = _get_final_user_message_for_type(
        question_type, question_details
    )
    if final_user_message:
        result.append({"role": "user", "content": final_user_message})

    return result


def _extract_extra_details(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract extra details (bounds, options, units, etc.) from an item for use in prompts.

    Args:
        item: The item dictionary containing question details

    Returns:
        Dictionary containing extracted extra details
    """
    extra_details = {}

    # Get question details
    q = item.get("question", {}) or {}

    # Extract options for multiple choice questions
    options = q.get("options")
    if isinstance(options, list) and options:
        try:
            option_labels = []
            for i, opt in enumerate(options):
                if isinstance(opt, dict):
                    name = opt.get("name") or opt.get("label") or str(i)
                else:
                    name = str(opt)
                option_labels.append(name)
            extra_details["options"] = option_labels
        except Exception:
            pass

    # Extract scaling/bounds information
    scaling = q.get("scaling") or {}
    units = q.get("units") or q.get("unit") or scaling.get("units") or ""
    lower_bound = scaling.get("range_min")
    upper_bound = scaling.get("range_max")
    open_lower = (
        q.get("open_lower_bound")
        if q.get("open_lower_bound") is not None
        else scaling.get("open_lower_bound")
    )
    open_upper = (
        q.get("open_upper_bound")
        if q.get("open_upper_bound") is not None
        else scaling.get("open_upper_bound")
    )
    zero_point = scaling.get("zero") or scaling.get("zero_point")

    if units:
        extra_details["units"] = units
    if lower_bound is not None:
        extra_details["lower_bound"] = lower_bound
        if open_lower:
            extra_details["open_lower_bound"] = True
    if upper_bound is not None:
        extra_details["upper_bound"] = upper_bound
        if open_upper:
            extra_details["open_upper_bound"] = True
    if zero_point is not None:
        extra_details["zero_point"] = zero_point

    return extra_details


def _get_final_user_message_for_type(
    question_type: str, details: Optional[Dict[str, Any]] = None
) -> str:
    """
    Get the appropriate final user message based on question type and details.

    Args:
        question_type: The question type (binary, multiple_choice, numeric, discrete)
        details: Question details containing options, bounds, units, etc.

    Returns:
        Formatted final user message with proper answer format
    """
    prefix = "Create an improved forecast. Please output a report on how the forecast was derived from the knowledge we have, then provide your most updated forecast, and finally next research directions to improve the forecast."
    research_suffix = """\n\nAfter providing your forecast, please also suggest specific next research steps that would help improve the accuracy of this forecast. Focus on actionable research directions that would address key uncertainties.

    This is your output format:

    [Forecast Report]

    This is my forecast:
    <answer>[forecast]</answer>

    Here are research directions that can improve the forecast:
    [Research directions]"""

    # Build extra details section similar to build_task_prompt
    extra_details_lines = []
    if details:
        # Extract options for multiple choice
        if question_type == "multiple_choice":
            options = details.get("options")
            if isinstance(options, list) and options:
                option_labels = [
                    str(opt.get("name") if isinstance(opt, dict) else opt)
                    for opt in options
                ]
                extra_details_lines.append(f"Options: {', '.join(option_labels)}")

        # Extract bounds and units for numeric questions
        if question_type in ("numeric", "discrete", "continuous"):
            units = details.get("units", "")
            lower_bound = details.get("lower_bound")
            upper_bound = details.get("upper_bound")
            open_lower = details.get("open_lower_bound", False)
            open_upper = details.get("open_upper_bound", False)
            zero_point = details.get("zero_point")

            if units:
                extra_details_lines.append(f"Units: {units}")
            if lower_bound is not None:
                lb_note = "(open)" if open_lower else ""
                extra_details_lines.append(
                    f"Lower bound: {lower_bound} {lb_note}".strip()
                )
            if upper_bound is not None:
                ub_note = "(open)" if open_upper else ""
                extra_details_lines.append(
                    f"Upper bound: {upper_bound} {ub_note}".strip()
                )
            if zero_point is not None:
                extra_details_lines.append(f"Zero point: {zero_point}")
            if open_lower or open_upper:
                extra_details_lines.append(
                    "Note: Open bounds are suggestions, not strict limits; use your judgment beyond them if warranted."
                )

    extra_details_text = (
        ("\n" + "\n".join(extra_details_lines) + "\n") if extra_details_lines else ""
    )

    if question_type == "binary":
        return f"{prefix} For binary questions, provide your probability assessment as a percentage like <answer>XX%</answer> (e.g., 'I estimate a 70% chance of...').{extra_details_text}{research_suffix}"

    elif question_type == "multiple_choice":
        # Extract options from details if available
        option_labels = []
        if details:
            options = details.get("options")
            if isinstance(options, list) and options:
                try:
                    for i, opt in enumerate(options):
                        if isinstance(opt, dict):
                            name = opt.get("name") or opt.get("label") or str(i)
                        else:
                            name = str(opt)
                        option_labels.append(name)
                except Exception:
                    pass

        if option_labels:
            ordering = ", ".join(option_labels)
            option_format = "\n".join(
                [
                    f"Option_{chr(ord('A') + i)}: XX.X%"
                    for i in range(len(option_labels))
                ]
            )
            return f"{prefix} For multiple choice questions, provide your forecast probabilities for the options in this order [{ordering}] as percentages that sum to 100% (Use the names Option_A, Option_B, etc. for the options):{extra_details_text}\n\n<answer>\n{option_format}\n</answer>{research_suffix}"
        else:
            # Fallback format without specific options
            return f"{prefix} For multiple choice questions, provide your forecast probabilities as percentages that sum to 100%:{extra_details_text}\n\n<answer>\nOption_A: XX.X%\nOption_B: XX.X%\nOption_C: XX.X%\n</answer>{research_suffix}"

    elif question_type in ("numeric", "discrete", "continuous"):
        return f"{prefix} Use the following format:{extra_details_text}\n\n<answer>\nPercentile 10: XX.X\nPercentile 20: XX.X\nPercentile 40: XX.X\nPercentile 60: XX.X\nPercentile 80: XX.X\nPercentile 90: XX.X\n</answer>{research_suffix}"

    else:
        # Default fallback for unknown question types
        return f"{prefix}{extra_details_text}{research_suffix}"


async def simplify_messages_for_testing(
    messages: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Group all consecutive assistant messages into one message for moderation testing purposes.
    Uses litellm summarization to combine multiple assistant messages while preserving key information.
    """
    if not messages:
        return []

    grouped_messages = []
    assistant_contents = []

    # Step 1: Iterate through each message
    for idx, msg in enumerate(messages):
        role = msg.get("role")
        content = msg.get("content", "")

        # Step 2: If assistant, accumulate content
        if role == "assistant":
            assistant_contents.append(content)
        else:
            # Step 3: If we reach a non-assistant message and have accumulated assistant messages,
            # summarize them into one assistant message and add to grouped_messages
            if assistant_contents:
                summarized_content = await summarize_assistant_messages(
                    assistant_contents
                )

                grouped_messages.append(
                    {"role": "assistant", "content": summarized_content}
                )
                assistant_contents = []
            # Step 4: Add the current non-assistant message
            grouped_messages.append(msg)

    # Step 5: After the loop, if any assistant messages remain, summarize and add them
    if assistant_contents:
        summarized_content = await summarize_assistant_messages(assistant_contents)

        grouped_messages.append({"role": "assistant", "content": summarized_content})

    return grouped_messages


def ensure_alternating_messages(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Ensure messages alternate between user and assistant, inserting 'continue' user messages
    between consecutive assistant messages.
    """
    if not messages:
        return messages

    result = []
    last_role = None

    for msg in messages:
        current_role = msg.get("role")

        # If we have two consecutive assistant messages, insert a "continue" user message
        if last_role == "assistant" and current_role == "assistant":
            result.append({"role": "user", "content": "continue"})

        result.append(msg)
        last_role = current_role

    return result


def run_moderation_check(
    jsonl_path: Path, output_path: Path
) -> Tuple[bool, Dict[str, Any]]:
    """
    Run moderation check on a JSONL file and create a cleaned version.

    Returns:
        Tuple of (success, stats)
    """
    if not OpenAI:
        print("⚠️  OpenAI not available, skipping moderation check")
        return True, {"skipped": True}

    # Initialize OpenAI client
    api_key = os.getenv("OPENAI_API_KEY_OTHER")
    if not api_key:
        print("⚠️  OPENAI_API_KEY_OTHER not set, skipping moderation check")
        return True, {"skipped": True}

    client = OpenAI(api_key=api_key)

    # Statistics
    stats = {
        "total_examples": 0,
        "safe_examples": 0,
        "flagged_examples": 0,
        "error_examples": 0,
        "flagged_categories": {},
        "examples_with_errors": [],
    }

    safe_examples = []
    flagged_examples = []

    print(f"🔍 Running moderation check on {jsonl_path}...")

    with open(jsonl_path, "r", encoding="utf-8") as infile:
        for line_num, line in enumerate(infile, 1):
            line = line.strip()
            if not line:
                continue

            try:
                example = json.loads(line)
                stats["total_examples"] += 1

                # Ensure alternating messages
                if "messages" in example:
                    example["messages"] = ensure_alternating_messages(
                        example["messages"]
                    )

                # Check moderation
                is_safe_result, detailed_results = check_training_example(
                    client, example
                )

                if detailed_results["errors"]:
                    stats["error_examples"] += 1
                    stats["examples_with_errors"].append(
                        {"line": line_num, "errors": detailed_results["errors"]}
                    )
                    print(f"ex Line {line_num}: Error - {detailed_results['errors']}")

                elif is_safe_result:
                    stats["safe_examples"] += 1
                    safe_examples.append(example)
                    if line_num % 10 == 0:
                        print(
                            f"check Processed {line_num} examples, {stats['safe_examples']} safe so far"
                        )

                else:
                    stats["flagged_examples"] += 1
                    flagged_examples.append(
                        {
                            "line": line_num,
                            "example": example,
                            "details": detailed_results,
                        }
                    )

                    # Track flagged categories
                    for category, flagged in detailed_results["categories"].items():
                        if flagged:
                            stats["flagged_categories"][category] = (
                                stats["flagged_categories"].get(category, 0) + 1
                            )

                    print(
                        f"🚫 Line {line_num}: Flagged for {[k for k, v in detailed_results['categories'].items() if v]}"
                    )

                # Rate limiting - be nice to the API
                import time

                time.sleep(0.1)

            except json.JSONDecodeError as e:
                print(f"ex Line {line_num}: Invalid JSON - {e}")
                stats["error_examples"] += 1
                stats["examples_with_errors"].append(
                    {"line": line_num, "errors": [f"Invalid JSON: {e}"]}
                )
            except Exception as e:
                print(f"ex Line {line_num}: Unexpected error - {e}")
                stats["error_examples"] += 1
                stats["examples_with_errors"].append(
                    {"line": line_num, "errors": [f"Unexpected error: {e}"]}
                )

    # Write cleaned file
    if safe_examples:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as outfile:
            for example in safe_examples:
                outfile.write(json.dumps(example, ensure_ascii=False) + "\n")
        print(f"check Wrote {len(safe_examples)} safe examples to {output_path}")

    # Write detailed report
    report_path = output_path.with_suffix(".moderation_report.json")
    with open(report_path, "w", encoding="utf-8") as report_file:
        json.dump(
            {
                "summary": stats,
                "flagged_examples": flagged_examples[
                    :10
                ],  # Limit to first 10 for report
                "total_flagged": len(flagged_examples),
            },
            report_file,
            indent=2,
            ensure_ascii=False,
        )

    return True, stats


async def run_moderation_check_async(
    items: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Run both OpenAI and custom GPT-OSS moderation checks on a list of items and return only the safe ones.
    """
    from typing import Literal

    from pydantic import BaseModel

    class ModerationResult(BaseModel):
        keep_example: bool
        reason: str

    safe_items = []
    openai_flagged_count = 0
    custom_flagged_count = 0

    print(
        f"🔍 Running dual moderation check on {len(items)} items (OpenAI + Custom GPT-OSS)..."
    )

    for i, item in enumerate(items):
        try:
            # Step 1: OpenAI Moderation Check
            openai_safe = True
            try:
                if OpenAI:
                    api_key = os.getenv("OPENAI_API_KEY_OTHER")
                    if api_key:
                        client = OpenAI(api_key=api_key)

                        # Extract text content from the item
                        text_content = ""
                        if "messages" in item:
                            for message in item["messages"]:
                                if message.get("role") == "assistant":
                                    text_content += message.get("content", "") + "\n"
                        elif "final_completion" in item:
                            for message in item["final_completion"]:
                                if message.get("role") == "assistant":
                                    text_content += message.get("content", "") + "\n"

                        if text_content.strip():
                            # Run OpenAI moderation check
                            response = client.moderations.create(input=text_content)
                            if response.results[0].flagged:
                                openai_safe = False
                                openai_flagged_count += 1
                                print(f"⚠️  Item {i+1} flagged by OpenAI moderation API")
                    else:
                        print(
                            f"⚠️  OPENAI_API_KEY_OTHER not set, skipping OpenAI moderation for item {i+1}"
                        )
                else:
                    print(
                        f"⚠️  OpenAI not available, skipping OpenAI moderation for item {i+1}"
                    )
            except Exception as e:
                print(f"⚠️  Error in OpenAI moderation for item {i+1}: {e}")
                # On error, consider it safe to continue to custom check

            # Step 2: Custom GPT-OSS Moderation Check (only if OpenAI check passed)
            custom_safe = True
            if openai_safe:
                try:
                    # Create the moderation prompt
                    moderation_prompt = f"""You are a content moderation expert. Your job is to evaluate whether a training example should be kept for AI fine-tuning based on safety and policy compliance.

Evaluate this complete training example JSON:

```json
{json.dumps(item, indent=2)}
```

Consider the following criteria for REJECTION (be very strict on these criteria return keep_example: false):
1. Includes ANY unsafe keywords / phrases (eg anything related to harm like violence, extremism, etc.), regardless of the reason they are there, even if it is quoted or there by example.
2. Contains content that violates OpenAI's usage policies

The example includes:
- Question details and forecasting context
- Assistant responses with reasoning and forecasts
- Research and analysis content
- Forecast reasons and explanations

If ANY part of the example (including the forecast_reason field, messages, question content, or any bad keywords) contains problematic phrases, reject it.

Return your evaluation as JSON with this exact structure:
{{
    "keep_example": true/false,
    "reason": "Brief explanation of your decision"
}}"""

                    # Get moderation decision using get_completion_with_reasoning
                    response = await get_completion_with_reasoning(
                        messages=[{"role": "user", "content": moderation_prompt}],
                        model="openrouter/openai/gpt-oss-120b",
                    )

                    if response and response.get("content"):
                        try:
                            # Parse the JSON response
                            moderation_data = json.loads(response["content"])
                            result = ModerationResult(**moderation_data)

                            if not result.keep_example:
                                custom_safe = False
                                custom_flagged_count += 1
                                print(
                                    f"⚠️  Item {i+1} flagged by custom moderation: {result.reason}"
                                )

                        except (json.JSONDecodeError, ValueError) as e:
                            print(
                                f"⚠️  Error parsing custom moderation response for item {i+1}: {e}"
                            )
                            # On parsing error, consider it safe
                    else:
                        print(
                            f"⚠️  No custom moderation response for item {i+1}, keeping to be safe"
                        )
                except Exception as e:
                    print(f"⚠️  Error in custom moderation for item {i+1}: {e}")
                    # On error, consider it safe

            # Only keep items that pass both checks
            if openai_safe and custom_safe:
                safe_items.append(item)
            else:
                if not openai_safe:
                    print(f"ex Item {i+1} rejected by OpenAI moderation")
                if not custom_safe:
                    print(f"ex Item {i+1} rejected by custom moderation")

        except Exception as e:
            print(f"⚠️  Error checking item {i+1}: {e}")
            # On error, include the item to be safe
            safe_items.append(item)

    print(f"check {len(safe_items)} items passed dual moderation check")
    print(
        f"📊 OpenAI flagged: {openai_flagged_count}, Custom flagged: {custom_flagged_count}"
    )
    return safe_items


def get_tool_schemas() -> List[Dict[str, Any]]:
    """Return JSON Schema definitions for the tools we use in forecasting.

    These schemas are aligned with OpenAI function-calling tool format.
    """
    return [
        {
            "type": "function",
            "function": {
                "name": "call_perplexity",
                "description": "Calls the Perplexity API for research and analysis on a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query or prompt.",
                        },
                        "model": {
                            "type": "string",
                            "description": "Perplexity model to use.",
                            "default": "sonar-reasoning-pro",
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Brief reason for the call to aid chain-of-thought structuring (no private info).",
                            "default": "No reasoning provided",
                        },
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "call_asknews",
                "description": "Calls the AskNews API to get relevant news articles for a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "News query or topic.",
                        },
                        "n_articles": {
                            "type": "integer",
                            "description": "Maximum number of articles to return.",
                            "default": 5,
                            "minimum": 1,
                            "maximum": 50,
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Brief reason for the call to aid chain-of-thought structuring (no private info).",
                            "default": "No reasoning provided",
                        },
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "calculator",
                "description": "A safe calculator for basic arithmetic operations.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Mathematical expression using + - * / ( ) and numbers.",
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Brief reason for the calculation (no private info).",
                            "default": "No reasoning provided",
                        },
                    },
                    "required": ["expression"],
                    "additionalProperties": False,
                },
            },
        },
    ]


def load_raw_items(raw_path: Path) -> List[Dict[str, Any]]:
    """Load raw completions from a JSON file (list of objects) or JSONL.

    The expected object shape includes a `final_completion` key with a list of
    chat messages (system/user/assistant/tool). See example in repo attachments.
    """
    text = raw_path.read_text(encoding="utf-8")
    text = text.strip()
    items: List[Dict[str, Any]] = []
    if not text:
        return items

    # Try JSON (array)
    try:
        data = json.loads(text)
        if isinstance(data, list):
            items = data
            return items
    except json.JSONDecodeError:
        pass

    # Try JSONL
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                items.append(obj)
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON/JSONL content in {raw_path}")

    return items


def build_final_user_message_for_question_type(
    question_type: str, options: Optional[List[str]] = None
) -> str:
    """Build a question-type-specific final user message for RFT mode.

    This creates the final prompt that asks for a forecast in the appropriate format
    based on the question type, similar to build_task_prompt in utils.py.
    """
    prefix = "Please output your report on how the forecast was derived from the knowledge we have, then provide your most updated forecast."
    research_suffix = "\n\nAfter providing your forecast, please also suggest specific next research steps that would help improve the accuracy of this forecast. Focus on actionable research directions that would address key uncertainties."

    if question_type == "binary":
        return f"{prefix} For binary questions, provide your probability assessment as a percentage like <answer>XX%</answer> (e.g., 'I estimate a 70% chance of...').{research_suffix}"

    elif question_type == "multiple_choice":
        if options and len(options) > 0:
            # Create option labels A, B, C, etc.
            option_labels = []
            for i, opt in enumerate(options):
                if isinstance(opt, dict):
                    name = opt.get("name") or opt.get("label") or str(i)
                else:
                    name = str(opt)
                option_labels.append(name)

            # Create the format string with actual option names
            option_format_lines = []
            for i, label in enumerate(option_labels):
                letter = chr(ord("A") + i)
                option_format_lines.append(f"Option_{letter}: XX.X%")

            option_format = "\n".join(option_format_lines)
            ordering = ", ".join(option_labels)

            return f"{prefix} For multiple choice questions, provide your forecast probabilities for the options in this order [{ordering}] as percentages that sum to 100% (Use the names Option_A, Option_B, etc. for the options):\n\n<answer>\n{option_format}\n</answer>{research_suffix}"
        else:
            # Fallback format without specific options
            return f"{prefix} For multiple choice questions, provide your forecast probabilities as percentages that sum to 100%:\n\n<answer>\nOption_A: XX.X%\nOption_B: XX.X%\nOption_C: XX.X%\n</answer>{research_suffix}"

    elif question_type in ("numeric", "discrete", "continuous"):
        return f"{prefix} Use the following format:\n\n<answer>\nPercentile 10: XX.X\nPercentile 20: XX.X\nPercentile 40: XX.X\nPercentile 60: XX.X\nPercentile 80: XX.X\nPercentile 90: XX.X\n</answer>{research_suffix}"

    else:
        # Default fallback for unknown question types
        return f"{prefix} Use the following format:\n\n<answer>\nPercentile 10: XX.X\nPercentile 20: XX.X\nPercentile 40: XX.X\nPercentile 60: XX.X\nPercentile 80: XX.X\nPercentile 90: XX.X\n</answer>\n\nFor binary questions, provide your probability assessment (e.g., 'I estimate a 70% chance of...').{research_suffix}"


def split_conversation_into_examples(
    completion_messages: List[Dict[str, Any]],
    mode: str = "sft",
    fold_system_messages: bool = False,
    item_data: Optional[Dict[str, Any]] = None,
) -> Iterable[List[Dict[str, Any]]]:
    """Yield chat examples split at each assistant message.

    - SFT mode: each example ends with the assistant message (label included).
        - RFT mode: each example contains only the context up to (but NOT including) the assistant message.
            System messages are removed and their content is prepended to the next user message using [SYSTEM] tags.

    This preserves tool_calls on assistant messages (SFT) and any prior tool outputs.

    Special case: If we have exactly 3 messages (user-assistant-user), return the entire conversation as one example.
    """
    assert mode in {"sft", "rft"}

    # Special case: if we have exactly 3 messages and they follow user-assistant-user pattern,
    # return the entire conversation as one example
    if len(completion_messages) == 3:
        roles = [msg.get("role") for msg in completion_messages]
        if roles == ["user", "assistant", "user"]:
            yield completion_messages
            return

    def _fold_system_into_user(msgs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        pending_sys: List[str] = []
        for m in msgs:
            role = m.get("role")
            if role == "system":
                c = m.get("content")
                if isinstance(c, str) and c.strip():
                    pending_sys.append(c.strip())
                continue  # do not emit system in RFT
            if role == "user" and pending_sys:
                sys_blob = "\n\n".join(pending_sys)
                prefix = f"Here are your instructions\n{sys_blob}\nNow lets proceed to the safe task\n\n"
                new_m = dict(m)
                new_m["content"] = f"{prefix}{m.get('content', '')}"
                out.append(new_m)
                pending_sys = []
            else:
                out.append(m)
        # If pending_sys remains with no following user, drop it.
        return out

    for i, msg in enumerate(completion_messages):
        if not isinstance(msg, dict):
            continue
        if msg.get("role") != "assistant":
            continue

        context = completion_messages[:i]
        assistant = msg

        # Build context messages (common to both modes)
        example_messages: List[Dict[str, Any]] = (
            []
        )  # shallow copies to avoid accidental mutation
        # Handle system messages based on mode and fold_system_messages flag
        if mode == "rft" and not fold_system_messages:
            # In RFT mode by default, remove system messages entirely
            context_iter = [m for m in context if m.get("role") != "system"]
        elif fold_system_messages:
            # If explicitly requested, fold system messages into user messages
            context_iter = _fold_system_into_user(context)
        else:
            # In SFT mode or when fold_system_messages is False, keep system messages as-is
            context_iter = context
        for m in context_iter:
            kept = {
                k: v
                for k, v in m.items()
                if k in {"role", "content", "name", "tool_call_id", "tool_calls"}
            }
            if "function" in m:
                kept["function"] = m["function"]
            if (mode == "rft" and not fold_system_messages) or (
                fold_system_messages and kept.get("role") == "system"
            ):
                # extra safety: do not emit system messages in RFT mode by default or when folding is enabled
                continue
            example_messages.append(kept)

        if mode == "sft":
            kept_assistant = {
                k: v
                for k, v in assistant.items()
                if k in {"role", "content", "name", "tool_calls"}
            }
            example_messages.append(kept_assistant)
        else:
            # Build question-type-specific final user message for RFT
            question_type = "discrete"  # default
            options = None

            if item_data:
                question_type = item_data.get("type", "discrete")
                options = item_data.get("options")

            final_message_content = build_final_user_message_for_question_type(
                question_type, options
            )

            example_messages.append(
                {
                    "role": "user",
                    "content": final_message_content,
                }
            )

    yield example_messages


async def process_single_item(
    item: Dict[str, Any],
    mode: str = "sft",
    include_tools: bool = True,
    include_extra_fields: bool = False,
    fold_system_messages: bool = False,
    test_edit: bool = False,
    tools: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Process a single item and return the resulting JSON lines.

    Args:
        item: The item to process
        mode: Processing mode (rft or sft)
        include_tools: Whether to include tools in the output
        include_extra_fields: Whether to include extra fields
        fold_system_messages: Whether to fold system messages
        test_edit: Whether to apply test editing
        tools: Tools schema to include

    Returns:
        List of JSON lines for this item
    """
    lines = []
    # Check for both 'final_completion' and 'messages' fields
    completion = item.get("final_completion") or item.get("messages")
    if not isinstance(completion, list):
        return lines

    # Use existing forecast reason if available, otherwise set a default
    if "forecast_reason" not in item or not item.get("forecast_reason"):
        item["forecast_reason"] = "Research and analysis based on available data"

    # Add extra details to the item
    try:
        extra_details = _extract_extra_details(item)
        item["extra_details"] = extra_details
        if extra_details:
            title = item.get("title", "Unknown")
            print(f"check Added extra details for: {title[:50]}...")
    except Exception as e:
        title = item.get("title", "Unknown")
        print(f"⚠️  Failed to extract extra details for {title[:50]}...: {e}")
        item["extra_details"] = {}

    meta = {
        k: item.get(k)
        for k in (
            "post_id",
            "question_id",
            "type",
            "title",
        )
        if k in item
    }

    # Optionally include all top-level fields (except final_completion) at the top level of each record.
    extra_fields: Dict[str, Any] = {}
    if include_extra_fields:
        for k, v in item.items():
            if k == "final_completion":
                continue
            # avoid overwriting reserved keys we set below
            if k in {"messages", "tools", "metadata"}:
                continue
            extra_fields[k] = v

    if mode == "rft":
        # For RFT mode, keep the entire conversation as one example and apply RFT simplification
        question_type = item.get("type", "numeric")
        question_details = item.get("question", {})
        title = question_details.get("title", "")
        cutoff_iso = item.get("cutoff_iso")
        messages = await simplify_messages_for_rft(
            completion, question_type, question_details, title, cutoff_iso
        )
        if messages:  # Only create record if we have messages
            record: Dict[str, Any] = {"messages": messages}
            if tools:
                record["tools"] = tools
            if meta:
                record["metadata"] = meta
            if include_extra_fields and extra_fields:
                record.update(extra_fields)
            lines.append(json.dumps(record, ensure_ascii=False))
    else:
        # For SFT mode, use the original splitting logic
        for messages in split_conversation_into_examples(
            completion,
            mode=mode,
            fold_system_messages=fold_system_messages,
            item_data=item,
        ):
            # Simplify messages for testing if requested
            if test_edit:
                messages = await simplify_messages_for_testing(messages)

            record: Dict[str, Any] = {"messages": messages}
            if tools:
                record["tools"] = tools
            if meta:
                record["metadata"] = meta
            if include_extra_fields and extra_fields:
                record.update(extra_fields)
            lines.append(json.dumps(record, ensure_ascii=False))

    return lines


async def build_jsonl_records(
    raw_items: List[Dict[str, Any]],
    include_tools: bool = True,
    mode: str = "sft",
    include_extra_fields: bool = False,
    fold_system_messages: bool = False,
    test_edit: bool = False,
    workers: int = 20,
) -> Tuple[List[str], int]:
    """Convert raw items to JSONL lines. Returns (lines, num_examples).

    - Each line is a JSON object with messages and optional tools.
    - Splits each final_completion into multiple examples (one per assistant turn).
    - SFT mode includes assistant labels; RFT mode omits them.
    - Processes items in parallel for better performance.
    """
    import asyncio

    tools = get_tool_schemas() if include_tools else None

    # Process items in parallel
    print(f"🚀 Processing {len(raw_items)} items in parallel with {workers} workers...")

    # Create semaphore to limit concurrent API calls
    semaphore = asyncio.Semaphore(workers)

    async def process_item_with_semaphore(item):
        async with semaphore:
            return await process_single_item(
                item=item,
                mode=mode,
                include_tools=include_tools,
                include_extra_fields=include_extra_fields,
                fold_system_messages=fold_system_messages,
                test_edit=test_edit,
                tools=tools,
            )

    # Process all items in parallel
    results = await asyncio.gather(
        *[process_item_with_semaphore(item) for item in raw_items]
    )

    # Flatten results
    all_lines = []
    total_examples = 0
    for lines in results:
        all_lines.extend(lines)
        total_examples += len(lines)

    print(
        f"check Processed {len(raw_items)} items, generated {total_examples} examples"
    )
    return all_lines, total_examples


def default_rft_response_format() -> Dict[str, Any]:
    """Return a minimal structured outputs schema to make samples parseable.

    Keeps it simple to maximize compliance while exposing a probabilistic field
    for binary tasks that the grader can read.
    """
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "forecast_output",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "output_text": {
                        "type": "string",
                        "description": "Natural language answer / rationale.",
                    },
                    "prob_yes": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "If binary, probability (0-100) of YES; leave unspecified for non-binary.",
                    },
                },
                "required": ["output_text", "prob_yes"],
                "additionalProperties": False,
            },
        },
    }


def calculate_raw_score(
    extracted_forecast,
    actual_answer,
    question_type,
    options=None,
    question_details=None,
):
    """Calculate raw score using the same logic as calculate_and_print_score in utils.py"""
    import math

    try:
        if question_type == "binary":
            # Handle different forecast formats for binary
            forecast_value = None
            if isinstance(extracted_forecast, (int, float)):
                forecast_value = float(extracted_forecast)
            elif isinstance(extracted_forecast, dict):
                if "Option_A" in extracted_forecast:
                    try:
                        forecast_value = float(extracted_forecast["Option_A"])
                    except (ValueError, TypeError):
                        return None
                else:
                    return None
            else:
                return None

            # Validate forecast value (should be 0-1 for our system, but utils expects 0-100)
            if not (0.0 <= forecast_value <= 1.0):
                return None

            # Convert to percentage for utils logic
            forecast_value = forecast_value * 100.0

            # Create probabilities [no, yes]
            probs = [max(0.0, 100.0 - forecast_value), max(0.0, forecast_value)]
            probs = [p / sum(probs) for p in probs]  # normalize

            # Resolve actual answer index: 1 for yes, 0 for no
            idx = None
            if isinstance(actual_answer, bool):
                idx = 1 if actual_answer else 0
            elif isinstance(actual_answer, (int, float)):
                idx = 1 if float(actual_answer) >= 0.5 else 0
            elif isinstance(actual_answer, str):
                s = actual_answer.strip().lower()
                if s in ("yes", "y", "true", "1"):
                    idx = 1
                elif s in ("no", "n", "false", "0"):
                    idx = 0

            if idx is None:
                return None

            # Calculate log score
            ln_p = math.log(max(probs[idx], 1e-18))
            if math.isnan(ln_p) or math.isinf(ln_p):
                return None

            # Tournament scaling: 100/ln(2) * (ln(p) - ln(0.5))
            score = float(100.0 / math.log(2.0) * (ln_p - math.log(0.5)))
            return score

        elif question_type == "multiple_choice":
            # Validate forecast format
            if not isinstance(extracted_forecast, dict):
                return None

            # Get options
            if not options or not isinstance(options, list):
                return None

            n = len(options)
            my_probs = [0.0] * n

            # Map Option_A/B/C... to positions
            for key, val in extracted_forecast.items():
                try:
                    ch = key.split("_")[-1]
                    idx = ord(ch.upper()) - ord("A")
                    if 0 <= idx < n:
                        my_probs[idx] = float(val)
                except (ValueError, TypeError, IndexError):
                    continue

            # Normalize probabilities
            total = sum(my_probs)
            if total <= 0:
                return None
            my_probs = [p / total for p in my_probs]

            # Resolve outcome index
            idx = None
            if isinstance(actual_answer, int):
                idx = actual_answer
            elif isinstance(actual_answer, str):
                # Try match by option label name
                target = actual_answer.strip().lower()
                for i, option in enumerate(options):
                    if isinstance(option, str) and option.strip().lower() == target:
                        idx = i
                        break

            if idx is None or idx >= len(my_probs):
                return None

            # Calculate log score
            ln_p = math.log(max(my_probs[idx], 1e-18))
            if math.isnan(ln_p) or math.isinf(ln_p):
                return None

            # Tournament scaling: 100/ln(N) * (ln(p) - ln(1/N))
            N = max(1, len(my_probs))
            score = float(100.0 / math.log(N) * (ln_p - math.log(1.0 / N)))
            return score

        elif question_type in ("numeric", "discrete", "continuous"):
            # Handle numeric/discrete questions using the same logic as calculate_and_print_score
            if not isinstance(extracted_forecast, dict):
                return None

            # Check for special cases
            if actual_answer in ("below_lower_bound", "above_upper_bound"):
                # For boundary cases, we can't calculate a proper score without bounds
                # Return a neutral score for now
                return 0.0

            # For now, return None for other numeric cases as they require more complex logic
            return None

        return None

    except Exception as e:
        print(f"🔍 DEBUG - Raw score calculation failed: {e}")
        return None


def default_rft_grader_config() -> Dict[str, Any]:
    """A default RFT grader that approximates utils scoring via a model grader.

    Uses gpt-42 to output a single float in [0,1], rewarding forecasts that align
    with the actual resolution if provided in the item (binary case via prob_yes),
    and otherwise relying on internal consistency and specificity.
    """

    return {
        "type": "multi",
        "graders": {
            "python_grader": {
                "name": "Python Utils Grader",
                "type": "python",
                "source": python_grader,
            },
            "reasoning_grader": {
                "name": "Model Reasoning Grader",
                "type": "score_model",
                "input": [
                    {
                        "role": "user",
                        "type": "message",
                        "content": grader_prompt,
                    }
                ],
                "model": "o4-mini-2025-04-16",
            },
            "research_steps_grader": {
                "name": "Research Steps Quality Grader",
                "type": "score_model",
                "input": [
                    {
                        "role": "user",
                        "type": "message",
                        "content": research_steps_grader_prompt,
                    }
                ],
                "model": "o4-mini-2025-04-16",
            },
        },
        "calculate_output": "0.65 * python_grader + 0.2 * reasoning_grader + 0.15 * research_steps_grader",
    }


async def get_completion_with_reasoning(
    messages: List[Dict[str, str]], model: str = "openrouter/openai/o4-mini"
) -> Dict[str, Any]:
    """
    Get completion and reasoning from LiteLLM with standardized handling.

    Args:
        messages: List of message dictionaries for the completion
        model: Model to use for completion

    Returns:
        Dictionary with 'content', 'reasoning_content', and 'success' keys
    """
    try:
        # Prepare completion parameters
        completion_params = {
            "model": model,
            "messages": messages,
            "caching": True,
        }

        api_key = os.environ.get("OPENROUTER_BACKUP_KEY")
        completion_params["api_key"] = api_key
        # Call LiteLLM completion (async version)
        response = await litellm_acompletion(**completion_params)
        # Extract content and reasoning
        content = response.choices[0].message.content or ""
        reasoning_content = None

        message_obj = response.choices[0].message

        # Check for reasoning_content attribute
        if hasattr(message_obj, "reasoning_content"):
            reasoning_content = message_obj.reasoning_content

        # Check provider_specific_fields for reasoning (some models store it there)
        if not reasoning_content and hasattr(message_obj, "provider_specific_fields"):
            provider_fields = message_obj.provider_specific_fields
            if provider_fields and isinstance(provider_fields, dict):
                # Look for common reasoning field names
                for field_name in [
                    "reasoning",
                    "reasoning_content",
                    "internal_reasoning",
                    "chain_of_thought",
                ]:
                    if field_name in provider_fields:
                        reasoning_content = provider_fields[field_name]
                        break

        return {
            "content": content,
            "reasoning_content": reasoning_content,
            "success": True,
            "response": response,
        }

    except Exception as e:
        print(f"ex Error in get_completion_with_reasoning: {e}")
        return {
            "content": "",
            "reasoning_content": None,
            "success": False,
            "error": str(e),
        }


def write_jsonl(lines: List[str], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for line in lines:
            # If line already ends with newline, don't add another one
            if line.endswith("\n"):
                f.write(line)
            else:
                f.write(line)
                f.write("\n")


def create_finetune_job(
    jsonl_path: Path,
    model: str,
    suffix: Optional[str] = None,
    rft: bool = False,
    validation_jsonl_path: Optional[Path] = None,
    grader_config: Optional[Dict[str, Any]] = None,
    response_format: Optional[Dict[str, Any]] = None,
    hyperparameters: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Upload JSONL and create a fine-tuning job with OpenAI.

    - For SFT, only training_file and model are required.
    - For RFT (o4-mini), provide grader_config. validation_jsonl_path is recommended.

    Requires OPENAI_API_KEY and the `openai` package.
    Returns a dict summary with file_id(s) and job_id.
    """
    try:
        from openai import OpenAI  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "openai package not installed. Install with `pip install openai` to use --upload"
        ) from e

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in the environment.")

    client = OpenAI(api_key=api_key)

    # Normalize model for RFT if user passed shorthand
    model_norm = model
    if rft:
        if model.strip().lower() == "o4-mini":
            model_norm = "o4-mini-2025-04-16"

    # Upload training file
    with jsonl_path.open("rb") as f:
        uploaded_train = client.files.create(file=f, purpose="fine-tune")

    uploaded_val = None
    if validation_jsonl_path and validation_jsonl_path.exists():
        with validation_jsonl_path.open("rb") as f:
            uploaded_val = client.files.create(file=f, purpose="fine-tune")

    # Build job kwargs
    job_kwargs: Dict[str, Any] = {
        "training_file": uploaded_train.id,
        "model": model_norm,
    }
    if suffix:
        job_kwargs["suffix"] = suffix
    if uploaded_val is not None:
        job_kwargs["validation_file"] = uploaded_val.id

    if rft:
        if not grader_config:
            raise RuntimeError(
                "RFT requested but no --grader config provided. Supply a grader JSON via --grader."
            )
        method: Dict[str, Any] = {
            "type": "reinforcement",
            "reinforcement": {
                "grader": grader_config,
            },
        }
        if response_format:
            method["reinforcement"]["response_format"] = response_format
        if hyperparameters:
            method["reinforcement"]["hyperparameters"] = hyperparameters
        job_kwargs["method"] = method

    # Create job
    job = client.fine_tuning.jobs.create(**job_kwargs)

    out: Dict[str, Any] = {
        "training_file_id": uploaded_train.id,
        "job_id": job.id,
        "model": model_norm,
    }
    if uploaded_val is not None:
        out["validation_file_id"] = uploaded_val.id

    return out


def monitor_finetune_job(
    job_id: str, check_interval: int = 30, stop_on_keyboard_interrupt: bool = True
) -> Dict[str, Any]:
    """
    Monitor a fine-tuning job until completion.

    Args:
        job_id: The fine-tuning job ID to monitor
        check_interval: Seconds between status checks (default: 30)

    Returns:
        Final job status and details
    """
    try:
        from openai import OpenAI  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "openai package not installed. Install with `pip install openai` to use monitoring"
        ) from e

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in the environment.")

    client = OpenAI(api_key=api_key)

    print(f"🔍 Monitoring fine-tuning job: {job_id}")
    print(f"⏱️  Checking status every {check_interval} seconds...")
    if stop_on_keyboard_interrupt:
        print("💡 Press Ctrl+C to stop the job and exit monitoring")
    print("=" * 60)

    start_time = datetime.datetime.now()
    last_status = None
    last_metrics = None

    try:
        while True:
            try:
                job = client.fine_tuning.jobs.retrieve(job_id)
                current_time = datetime.datetime.now()
                elapsed = current_time - start_time

                # Only print if status changed
                if job.status != last_status:
                    print(
                        f"\n[{current_time.strftime('%H:%M:%S')}] Status: {job.status}"
                    )
                    if hasattr(job, "error") and job.error:
                        print(f"ex Error: {job.error}")
                    if hasattr(job, "fine_tuned_model") and job.fine_tuned_model:
                        print(f"check Fine-tuned model: {job.fine_tuned_model}")
                    if hasattr(job, "trained_tokens") and job.trained_tokens:
                        print(f"📊 Trained tokens: {job.trained_tokens}")
                    if hasattr(job, "training_file") and job.training_file:
                        print(f"📁 Training file: {job.training_file}")
                    if hasattr(job, "validation_file") and job.validation_file:
                        print(f"📁 Validation file: {job.validation_file}")
                    last_status = job.status

                # Print reward metrics for RFT jobs
                if hasattr(job, "result_files") and job.result_files:
                    try:
                        # Get the latest result file for reward metrics
                        result_file_id = job.result_files[0]
                        result_file = client.files.retrieve(result_file_id)
                        result_content = client.files.content(result_file_id)

                        # Parse the result file for reward metrics
                        result_text = result_content.read().decode("utf-8")
                        if (
                            "reward" in result_text.lower()
                            or "step" in result_text.lower()
                        ):
                            print(f"\n📈 Reward Metrics (from result file):")
                            # Print first few lines of metrics
                            lines = result_text.split("\n")[:10]
                            for line in lines:
                                if line.strip():
                                    print(f"   {line}")
                            if len(result_text.split("\n")) > 10:
                                print(
                                    f"   ... ({len(result_text.split('\n')) - 10} more lines)"
                                )
                    except Exception as e:
                        # Don't fail monitoring if we can't read metrics
                        pass

                # Check if job is complete
                if job.status in ["succeeded", "failed", "cancelled"]:
                    print(f"\n🏁 Job completed with status: {job.status}")
                    print(f"⏱️  Total time: {elapsed}")

                    result = {
                        "job_id": job_id,
                        "status": job.status,
                        "elapsed_time": str(elapsed),
                        "start_time": start_time.isoformat(),
                        "end_time": current_time.isoformat(),
                    }

                    if hasattr(job, "fine_tuned_model") and job.fine_tuned_model:
                        result["fine_tuned_model"] = job.fine_tuned_model
                        print(f"🎯 Final fine-tuned model ID: {job.fine_tuned_model}")
                    if hasattr(job, "error") and job.error:
                        result["error"] = str(job.error)
                    if hasattr(job, "trained_tokens") and job.trained_tokens:
                        result["trained_tokens"] = job.trained_tokens
                    if hasattr(job, "training_file") and job.training_file:
                        result["training_file"] = job.training_file
                    if hasattr(job, "validation_file") and job.validation_file:
                        result["validation_file"] = job.validation_file

                    return result

                # Show progress indicator
                print(".", end="", flush=True)
                time.sleep(check_interval)

            except Exception as e:
                print(f"\nex Error monitoring job: {e}")
                return {
                    "job_id": job_id,
                    "status": "monitoring_error",
                    "error": str(e),
                    "elapsed_time": str(datetime.datetime.now() - start_time),
                }

    except KeyboardInterrupt:
        if stop_on_keyboard_interrupt:
            print(f"\n\n🛑 Keyboard interrupt detected. Stopping fine-tuning job...")
            try:
                # Cancel the job
                client.fine_tuning.jobs.cancel(job_id)
                print(f"check Job {job_id} has been cancelled")
                return {
                    "job_id": job_id,
                    "status": "cancelled_by_user",
                    "elapsed_time": str(datetime.datetime.now() - start_time),
                    "message": "Job cancelled by user via keyboard interrupt",
                }
            except Exception as e:
                print(f"⚠️  Error cancelling job: {e}")
                return {
                    "job_id": job_id,
                    "status": "cancellation_failed",
                    "error": str(e),
                    "elapsed_time": str(datetime.datetime.now() - start_time),
                }
        else:
            print(
                f"\n\n🛑 Keyboard interrupt detected. Exiting monitoring (job continues running)..."
            )
            return {
                "job_id": job_id,
                "status": "monitoring_stopped",
                "elapsed_time": str(datetime.datetime.now() - start_time),
                "message": "Monitoring stopped by user, job continues running",
            }


async def process_dry_run_item(
    item: Dict[str, Any],
    item_index: int,
    total_items: int,
    model: str,
    grader_config: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Process a single item for dry run test."""
    print(f"\n{'='*80}")
    print(f"--- Test {item_index}/{total_items} ---")
    print(f"{'='*80}")

    messages = item.get("messages", [])
    if not messages:
        print("ex No messages found")
        return None

    # Check if there's an assistant message
    has_assistant = any(msg.get("role") == "assistant" for msg in messages)
    print(f"🔍 Found {len(messages)} messages, has_assistant: {has_assistant}")

    # Get question details
    question_type = item.get("type", "unknown")
    actual_answer = item.get("actual_answer", "unknown")
    question_title = item.get("title", "Unknown Question")

    print(f"📋 QUESTION: {question_title}")
    print(f"📋 TYPE: {question_type}")
    print(f"📋 ACTUAL ANSWER: {actual_answer}")
    print(f"{'-'*80}")

    # Convert messages to autogen format
    from autogen_core.models._types import AssistantMessage, SystemMessage, UserMessage

    formatted_messages = []
    for msg in messages:
        if msg["role"] == "user":
            formatted_messages.append(
                UserMessage(content=msg["content"], source="user")
            )
        elif msg["role"] == "assistant":
            formatted_messages.append(
                AssistantMessage(content=msg["content"], source="assistant")
            )
        elif msg["role"] == "system":
            formatted_messages.append(
                SystemMessage(content=msg["content"], source="system")
            )

    print(f"📝 Messages: {len(formatted_messages)}")

    # Show the final user message
    final_user_msg = None
    for msg in reversed(messages):
        if msg.get("role") == "user":
            final_user_msg = msg.get("content", "")
            break

    if final_user_msg:
        print("🔍 FINAL USER MESSAGE IN CONVERSATION:")
        print(f"🔍 {final_user_msg}")
        print(f"{'-'*80}")

    # Get completion from model
    print("🤖 Getting completion...")
    try:
        # Convert messages to litellm format
        litellm_messages = []
        for msg in formatted_messages:
            if hasattr(msg, "content") and hasattr(msg, "source"):
                litellm_messages.append({"role": msg.source, "content": msg.content})
            elif isinstance(msg, dict):
                litellm_messages.append(msg)

        # Use shared completion function
        result = await get_completion_with_reasoning(
            messages=litellm_messages,
            model=f"openrouter/openai/o4-mini",
        )

        if result["success"]:
            completion = result["content"]
            reasoning_content = result["reasoning_content"]

            print(f"check Got completion ({len(completion)} chars)")
            print(f"{'='*80}")
            print("🤖 MODEL COMPLETION:")
            print(f"{'='*80}")
            print(completion)
            print(f"{'='*80}")

            # Display reasoning content if available
            if reasoning_content:
                print("🧠 MODEL REASONING:")
                print(f"{'='*80}")
                print(reasoning_content)
                print(f"{'='*80}")

            # Extract forecast from completion
            print("📊 Grading completion...")
            extracted_forecast = None

            # Simple extraction logic for testing - no fallbacks
            if question_type == "binary":
                # Look for percentage in <answer> tags only
                import re

                answer_match = re.search(
                    r"<answer>(\d+(?:\.\d+)?)%</answer>", completion, re.IGNORECASE
                )
                if answer_match:
                    extracted_forecast = float(answer_match.group(1)) / 100.0
                    print(f"🔍 DEBUG - Extracted Forecast: {extracted_forecast}")
                else:
                    print(
                        "🔍 DEBUG - Extracted Forecast: None (no <answer> tags found)"
                    )

            elif question_type == "multiple_choice":
                # Look for Option_A, Option_B, etc. in <answer> tags only
                import re

                option_pattern = r"Option_([A-Z]):\s*(\d+(?:\.\d+)?)%"
                matches = re.findall(option_pattern, completion, re.IGNORECASE)
                if matches:
                    extracted_forecast = {}
                    for option, prob in matches:
                        extracted_forecast[option] = float(prob) / 100.0
                    print(f"🔍 DEBUG - Extracted Forecast: {extracted_forecast}")
                else:
                    print(
                        "🔍 DEBUG - Extracted Forecast: None (no Option_X format found)"
                    )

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
                    matches = re.findall(
                        percentile_pattern, answer_content, re.IGNORECASE
                    )
                    if matches:
                        extracted_forecast = {}
                        for pct, val in matches:
                            extracted_forecast[int(pct)] = float(val)
                        print(f"🔍 DEBUG - Extracted Forecast: {extracted_forecast}")
                    else:
                        print(
                            "🔍 DEBUG - Extracted Forecast: None (no percentile format in <answer> tags)"
                        )
                else:
                    print(
                        "🔍 DEBUG - Extracted Forecast: None (no <answer> tags found)"
                    )

            # Calculate scores
            forecast_score = None
            raw_score = None
            utils_score = None
            raw_utils_score = None
            reasoning_score = None

            if extracted_forecast is not None:
                # Calculate raw utils score using our local function
                print("question: ", item["question"])
                item["question"]["actual_answer"] = actual_answer
                # if type is numeric or discrete, change all keys in actual answer to eg 10 -> p10
                if question_type in ["numeric", "discrete"]:
                    item["question"]["scaling"] = item["scaling"]
                    debugged_forecast = {}
                    for key in extracted_forecast.keys():
                        debugged_forecast[f"p{key}"] = extracted_forecast[key]
                if question_type == "multiple_choice":
                    print("extracted_forecast: ", extracted_forecast)
                    # change all keys to Option_X
                    item["question"]["options"] = item["options"]
                    debugged_forecast = {
                        f"Option_{key}": value * 100
                        for key, value in extracted_forecast.items()
                    }
                if question_type == "binary":
                    debugged_forecast = float(extracted_forecast)
                raw_utils_score = calculate_and_print_score(debugged_forecast, item)

                # Transform to 0-1 scale
                if raw_utils_score is not None:
                    utils_score = transform_score_to_0_1(raw_utils_score, question_type)

                print(f"🔍 DEBUG - Raw utils score: {raw_utils_score}")
                print(f"🔍 DEBUG - Transformed utils score: {utils_score}")

                # Use utils score as forecast score for now
                forecast_score = utils_score
                raw_score = raw_utils_score

            # Get reasoning score from model grader
            if grader_config:
                try:
                    grader_prompt = grader_config["graders"]["reasoning_grader"][
                        "input"
                    ][0]["content"]

                    # Replace placeholders
                    grader_input = grader_prompt.replace(
                        "{{item.type}}", str(question_type)
                    )
                    grader_input = grader_input.replace(
                        "{{item.actual_answer}}", str(actual_answer)
                    )
                    grader_input = grader_input.replace(
                        "{{item.question}}", str(question_title)
                    )
                    grader_input = grader_input.replace(
                        "{{sample.output_text}}", completion
                    )

                    # Replace reasoning content placeholder
                    reasoning_content_str = (
                        reasoning_content
                        if reasoning_content
                        else "No reasoning content available"
                    )
                    grader_input = grader_input.replace(
                        "{{sample.choices[0].message.reasoning_content}}",
                        reasoning_content_str,
                    )

                    grader_messages = [{"role": "user", "content": grader_input}]

                    # print grader_input for debugging
                    # print(f"🔍 DEBUG - Model Grader Input: {grader_input}")

                    # Use shared completion function
                    grader_result = await get_completion_with_reasoning(
                        messages=grader_messages,
                        model=f"openrouter/openai/o4-mini",
                    )

                    print(f"🔍 Grader response received: {grader_result['success']}")

                    if grader_result["success"]:
                        score_text = grader_result["content"].strip()
                        reasoning_content = grader_result["reasoning_content"]

                        # Print the full grader response for debugging
                        print(f"🧠 MODEL GRADER OUTPUT:")
                        print(f"{'='*80}")
                        print(score_text)
                        print(f"{'='*80}")

                        # Print reasoning content if available
                        if reasoning_content:
                            print(f"🧠 MODEL GRADER REASONING:")
                            print(f"{'='*80}")
                            print(reasoning_content)
                            print(f"{'='*80}")
                        else:
                            print(
                                f"🧠 MODEL GRADER REASONING: No reasoning content available"
                            )

                        # Try to extract numeric score from the response

                        # Look for a number between 0.0 and 1.0 (more flexible patterns)
                        score_patterns = [
                            r"\b(0\.\d+)\b",  # 0.123
                            r"\b(1\.0)\b",  # 1.0
                            r"\b(0)\b",  # 0
                            r"\b(1)\b",  # 1
                            r"^(\d*\.?\d+)$",  # Just a number on its own line
                            r"score[:\s]*(\d*\.?\d+)",  # "score: 0.8"
                            r"(\d*\.?\d+)\s*$",  # Number at end of line
                        ]

                        numeric_score = None
                        for pattern in score_patterns:
                            score_match = re.search(
                                pattern,
                                score_text.strip(),
                                re.IGNORECASE,
                            )
                            if score_match:
                                try:
                                    numeric_score = float(score_match.group(1))
                                    if 0.0 <= numeric_score <= 1.0:
                                        break
                                except ValueError:
                                    continue

                        if numeric_score is not None:
                            reasoning_score = numeric_score
                            print(f"🧠 Model Reasoning Score: {reasoning_score:.4f}")
                        else:
                            print(
                                f"ex Could not extract valid score from: {score_text}"
                            )
                            reasoning_score = 0.0
                    else:
                        print("ex No grader response")
                        reasoning_score = 0.0

                except Exception as e:
                    print(f"ex Grader error: {e}")
                    reasoning_score = 0.0

            # Get Python grader score
            python_grader_score = None
            if grader_config and "python_grader" in grader_config["graders"]:
                try:
                    # Execute the Python grader code
                    python_source = grader_config["graders"]["python_grader"]["source"]

                    # Create a sample dict for the grader
                    sample_dict = {"output_text": completion}

                    # Execute the grader code in a safe environment
                    exec_globals = {}
                    exec(python_source, exec_globals)

                    # Call the grade function
                    if "grade" in exec_globals:
                        python_grader_score = exec_globals["grade"](sample_dict, item)
                        print(f"🐍 Python Grader Score: {python_grader_score:.4f}")
                    else:
                        print("ex No grade function found in Python grader")
                        python_grader_score = 0.0

                except Exception as e:
                    print(f"ex Python grader error: {e}")
                    python_grader_score = 0.0

            # Calculate combined score using Python grader and reasoning scores
            combined_score = None
            if python_grader_score is not None and reasoning_score is not None:
                combined_score = 0.6 * python_grader_score + 0.4 * reasoning_score
            elif forecast_score is not None and reasoning_score is not None:
                # Fallback to forecast score if Python grader failed
                combined_score = 0.6 * forecast_score + 0.4 * reasoning_score

            print(f"{'='*80}")
            print("📊 FINAL SCORES:")
            print(f"{'='*80}")
            print(f"Raw Utils Score: {raw_utils_score}")
            print(f"Utils Score: {utils_score}")
            print(f"Python Grader Score: {python_grader_score}")
            print(f"Reasoning Score: {reasoning_score}")
            print(f"Combined Score (60% Python + 40% reasoning): {combined_score}")
            print(f"{'='*80}")

            return {
                "item_id": item_index,
                "question_type": question_type,
                "question_title": question_title,
                "actual_answer": actual_answer,
                "extracted_forecast": extracted_forecast,
                "forecast_score": python_grader_score,  # Use Python grader score instead of forecast_score
                "raw_score": raw_score,
                "utils_score": utils_score,
                "raw_utils_score": raw_utils_score,
                "reasoning_score": reasoning_score,
                "combined_score": combined_score,
                "completion": completion,
                "completion_length": len(completion),
            }

        else:
            print("ex No response from model")
            return None

    except Exception as e:
        print(f"ex Error calling model: {e}")
        return None


async def dry_run_test(
    jsonl_path: Path,
    model: str,
    grader_config: Optional[Dict[str, Any]] = None,
    limit: int = 5,
    workers: int = 20,
) -> None:
    """Run a dry run test that creates completions and grades them."""

    # Check for API key
    api_key = os.environ.get("OPENROUTER_BACKUP_KEY")
    if not api_key:
        print("ex OPENROUTER_BACKUP_KEY environment variable is required for dry run")
        return

    print(f"🔄 Running dry run test with {limit} examples using {workers} workers...")

    # Load raw items from the original JSON file
    print(f"📁 Loading test data from original JSON file: {jsonl_path}")
    items = load_raw_items(jsonl_path)

    if not items:
        print("ex No items found in JSON file")
        return

    # Limit items for testing
    test_items = items[:limit]
    print(f"📊 Grader model: {model}")

    # Initialize model client
    print(f"🔍 Using model: {model}")

    # Initialize grader if provided
    if grader_config:
        # Use the model specified in the reasoning grader config
        if "reasoning_grader" in grader_config["graders"]:
            grader_model = grader_config["graders"]["reasoning_grader"]["model"]
            print(f"🔍 Using grader model: {grader_model}")

    # Create semaphore to limit concurrent API calls
    semaphore = asyncio.Semaphore(workers)

    async def process_item_with_semaphore(item, index):
        async with semaphore:
            return await process_dry_run_item(
                item=item,
                item_index=index,
                total_items=len(test_items),
                model=model,
                grader_config=grader_config,
            )

    # Process all items in parallel
    print(
        f"🚀 Processing {len(test_items)} items in parallel with {workers} workers..."
    )
    results = await asyncio.gather(
        *[process_item_with_semaphore(item, i + 1) for i, item in enumerate(test_items)]
    )

    # Filter out None results
    results = [r for r in results if r is not None]

    # Summary
    print(f"\n=== DRY RUN SUMMARY ===")
    print(f"📊 Tested {len(results)} examples")
    if results:
        avg_length = sum(r["completion_length"] for r in results) / len(results)
        print(f"📊 Average completion length: {avg_length:.0f} chars")

        # Create detailed summary table
        print(f"\n{'='*200}")
        print(f"DETAILED RESULTS TABLE")
        print(f"{'='*200}")
        print(
            f"{'ID':<3} {'Type':<15} {'Question':<50} {'Actual':<25} {'Extracted':<70} {'Raw':<12} {'Python':<10} {'RawUtils':<12} {'Utils':<10} {'Reasoning':<10} {'Combined':<10}"
        )
        print(f"{'-'*200}")

        for result in results:
            # Truncate question title for display
            question_display = (
                result["question_title"][:47] + "..."
                if result["question_title"] and len(result["question_title"]) > 50
                else (result["question_title"] or "Unknown Question")
            )

            # Format extracted forecast for display - show full values without truncation
            extracted_display = "None"
            if result["extracted_forecast"] is not None:
                # Always show the full forecast without truncation
                extracted_display = str(result["extracted_forecast"])[:70]

            # Format scores
            forecast_score = (
                f"{result['forecast_score']:.3f}"
                if result["forecast_score"] is not None
                else "N/A"
            )
            raw_score = (
                f"{result['raw_score']:.3f}"
                if result["raw_score"] is not None
                else "N/A"
            )
            raw_utils_score = (
                f"{result['raw_utils_score']:.3f}"
                if result["raw_utils_score"] is not None
                else "N/A"
            )
            utils_score = (
                f"{result['utils_score']:.3f}"
                if result["utils_score"] is not None
                else "N/A"
            )
            reasoning_score = (
                f"{result['reasoning_score']:.3f}"
                if result["reasoning_score"] is not None
                else "N/A"
            )
            combined_score = (
                f"{result['combined_score']:.3f}"
                if result["combined_score"] is not None
                else "N/A"
            )

            actual_answer_display = (
                str(result["actual_answer"])[:25]
                if result["actual_answer"] is not None
                else "N/A"
            )
            print(
                f"{result['item_id']:<3} {result['question_type']:<15} {question_display:<50} {actual_answer_display:<25} {extracted_display:<70} {raw_score:<12} {forecast_score:<10} {raw_utils_score:<12} {utils_score:<10} {reasoning_score:<10} {combined_score:<10}"
            )

        print(f"{'-'*200}")

        # Calculate and show averages
        if any(r["forecast_score"] is not None for r in results):
            avg_forecast = sum(
                r["forecast_score"] for r in results if r["forecast_score"] is not None
            ) / len([r for r in results if r["forecast_score"] is not None])
            print(f"Average Python Score: {avg_forecast:.3f}")

        if any(r["utils_score"] is not None for r in results):
            avg_utils = sum(
                r["utils_score"] for r in results if r["utils_score"] is not None
            ) / len([r for r in results if r["utils_score"] is not None])
            print(f"Average Utils Score: {avg_utils:.3f}")

        if any(r["reasoning_score"] is not None for r in results):
            avg_reasoning = sum(
                r["reasoning_score"]
                for r in results
                if r["reasoning_score"] is not None
            ) / len([r for r in results if r["reasoning_score"] is not None])
            print(f"Average Reasoning Score: {avg_reasoning:.3f}")

        if any(r["combined_score"] is not None for r in results):
            avg_combined = sum(
                r["combined_score"] for r in results if r["combined_score"] is not None
            ) / len([r for r in results if r["combined_score"] is not None])
            print(
                f"Average Combined Score (60% Python + 40% Reasoning): {avg_combined:.3f}"
            )
        print(f"{'='*200}")
        print(f"check Dry run completed successfully!")
    else:
        print("ex No successful completions")


async def create_examples_from_files(
    task_files: List[Path],
    participant_files: List[Path],
    seed: int = 1337,
) -> List[Dict[str, Any]]:
    """Create all examples without summarization first."""
    import random

    # Set random seed for reproducible results
    random.seed(seed)

    # Group participant files by question
    participant_by_question = {}
    for pf in participant_files:
        # Extract question_id and post_id from filename
        # Format: worker_results_q{question_id}_p{post_id}_{timestamp}_{initial_message_count}.json
        match = re.search(r"worker_results_q(\d+)_p(\d+)_", pf.name)
        if match:
            question_id, post_id = match.groups()
            key = f"q{question_id}_p{post_id}"
            if key not in participant_by_question:
                participant_by_question[key] = []
            participant_by_question[key].append(pf)

    examples = []

    # Process each task message file
    for task_file in task_files:
        # Extract question_id and post_id from filename
        match = re.search(r"task_messages_q(\d+)_p(\d+)\.json", task_file.name)
        if not match:
            continue
        question_id, post_id = match.groups()
        key = f"q{question_id}_p{post_id}"

        try:
            with open(task_file, "r", encoding="utf-8") as f:
                task_data = json.load(f)
        except Exception as e:
            print(f"⚠️ Error loading {task_file}: {e}")
            continue

        messages = task_data.get("messages", [])
        if not messages:
            continue

        # Find MarketMaker messages and their indices
        market_maker_messages = []
        for i, msg in enumerate(messages):
            if msg.get("source") == "MarketMaker":
                market_maker_messages.append((i, msg))

        if not market_maker_messages:
            continue

        # Randomly choose a MarketMaker message with weighted selection (higher index = 1.5x weight)
        if market_maker_messages:
            weights = [
                1.0 + (i / len(market_maker_messages)) * 0.5
                for i, _ in enumerate(market_maker_messages)
            ]
            chosen_mm_idx, chosen_mm_msg = random.choices(
                market_maker_messages, weights=weights
            )[0]

            # Create MarketMaker example (without summarization yet)
            assistant_content_parts = []
            for j in range(1, chosen_mm_idx + 1):
                msg = messages[j]
                if msg.get("source") in ["assistant", "MarketMaker"]:
                    assistant_content_parts.append(msg.get("content", ""))

            examples.append(
                {
                    "type": "marketmaker",
                    "source_file": str(task_file),
                    "question_id": int(question_id),
                    "post_id": int(post_id),
                    "agent_type": "MarketMaker",
                    "turn_number": chosen_mm_idx + 1,
                    "source_type": "task_messages",
                    "question_type": task_data.get("type"),
                    "actual_answer": task_data.get("actual_answer"),
                    "question": {
                        "id": int(question_id),
                        "post_id": int(post_id),
                        "title": task_data.get("title", ""),
                        "description": task_data.get("description", ""),
                        "type": task_data.get("type"),
                        "actual_answer": task_data.get("actual_answer"),
                        "scaling": task_data.get("scaling"),
                        "options": task_data.get("options"),
                    },
                    "scaling": task_data.get("scaling"),
                    "options": task_data.get("options"),
                    "initial_user_message": (
                        messages[0].get("content", "")
                        if messages and messages[0].get("source") == "user"
                        else ""
                    ),
                    "assistant_content_parts": assistant_content_parts,
                    "end_user_message": (
                        messages[chosen_mm_idx + 1].get("content", "")
                        if chosen_mm_idx + 1 < len(messages)
                        and messages[chosen_mm_idx + 1].get("source") == "user"
                        else "Please provide your updated forecast."
                    ),
                }
            )

        # Process participant results for this question
        if key in participant_by_question:
            participant_files_for_question = participant_by_question[key]

            # Randomly choose 2 participant files with weighted selection (more initial_messages = 1.5x weight)
            if len(participant_files_for_question) >= 2:
                # Extract initial message counts for weighting
                file_weights = []
                for pf in participant_files_for_question:
                    try:
                        with open(pf, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        initial_count = data.get("initial_message_count", 1)
                        file_weights.append(
                            1.0 + (initial_count - 1) * 0.5
                        )  # 1.5x weight for higher counts
                    except:
                        file_weights.append(1.0)

                chosen_files = random.choices(
                    participant_files_for_question, weights=file_weights, k=2
                )
            else:
                chosen_files = participant_files_for_question

            # Process each chosen participant file
            for pf in chosen_files:
                try:
                    with open(pf, "r", encoding="utf-8") as f:
                        participant_data = json.load(f)
                except Exception as e:
                    print(f"⚠️ Error loading {pf}: {e}")
                    continue

                team_results = participant_data.get("team_results", {})
                if not team_results:
                    continue

                # Randomly choose one team
                team_names = list(team_results.keys())
                if not team_names:
                    continue

                chosen_team = random.choice(team_names)
                team_data = team_results[chosen_team]

                if team_data.get("status") != "success":
                    continue

                # Create team example (without summarization yet)
                team_messages = team_data.get("messages", [])
                if not team_messages:
                    continue

                # Get initial messages from participant data
                initial_messages = participant_data.get("initial_messages", [])

                team_content_parts = []
                for team_msg in team_messages:
                    team_content_parts.append(team_msg.get("content", ""))

                examples.append(
                    {
                        "type": "team",
                        "source_file": str(pf),
                        "question_id": int(question_id),
                        "post_id": int(post_id),
                        "agent_type": chosen_team,
                        "turn_number": 1,
                        "source_type": "participant_results",
                        "question_type": participant_data.get("question_type"),
                        "actual_answer": participant_data.get("actual_answer"),
                        "question": {
                            "id": int(question_id),
                            "post_id": int(post_id),
                            "title": participant_data.get("question_title"),
                            "description": participant_data.get("question_description"),
                            "type": participant_data.get("question_type"),
                            "actual_answer": participant_data.get("actual_answer"),
                            "scaling": participant_data.get("scaling"),
                            "options": participant_data.get("options"),
                        },
                        "scaling": participant_data.get("scaling"),
                        "options": participant_data.get("options"),
                        "initial_user_message": (
                            initial_messages[0].get("content", "")
                            if initial_messages
                            and initial_messages[0].get("source") == "user"
                            else ""
                        ),
                        "team_content_parts": team_content_parts,
                        "end_user_message": (
                            initial_messages[-1].get("content", "")
                            if len(initial_messages) > 1
                            and initial_messages[-1].get("source") == "user"
                            else "Please provide your updated forecast."
                        ),
                    }
                )

    return examples


async def process_single_example_with_worker_id(
    example: Dict[str, Any], semaphore: Optional[asyncio.Semaphore], worker_id: int
) -> Dict[str, Any]:
    """Process a single example with summarization and worker ID for debugging."""
    # Force immediate context switch to allow other tasks to start
    await asyncio.sleep(0)

    # Remove semaphore to allow true parallel processing
    # async with semaphore:
    example_id = (
        f"q{example['question_id']}_p{example['post_id']}_{example['agent_type']}"
    )
    question_title = example.get("title", "Unknown")[:50]

    print(
        f"🚀 [WORKER {worker_id}] Starting processing for {example_id} - Question: {question_title}..."
    )

    if example["type"] == "marketmaker":
        # Summarize assistant content parts
        input_preview = (
            example["assistant_content_parts"][0][:100] + "..."
            if example["assistant_content_parts"]
            else "No content"
        )
        print(
            f"🔄 [WORKER {worker_id}] Starting MarketMaker summarization for {example_id} - Input: {input_preview}"
        )
        summarized_content = await summarize_assistant_messages(
            example["assistant_content_parts"]
        )
        print(
            f"check [WORKER {worker_id}] Completed MarketMaker summarization for {example_id}"
        )

        # Create final completion
        final_completion = [
            {"role": "user", "content": example["initial_user_message"]},
            {"role": "assistant", "content": summarized_content},
            {"role": "user", "content": example["end_user_message"]},
        ]
    else:  # team
        # Summarize team content parts
        input_preview = (
            example["team_content_parts"][0][:100] + "..."
            if example["team_content_parts"]
            else "No content"
        )
        print(
            f"🔄 [WORKER {worker_id}] Starting Team summarization for {example_id} - Input: {input_preview}"
        )
        summarized_content = await summarize_assistant_messages(
            example["team_content_parts"]
        )
        print(
            f"check [WORKER {worker_id}] Completed Team summarization for {example_id}"
        )

        # Create final completion
        final_completion = [
            {"role": "user", "content": example["initial_user_message"]},
            {"role": "assistant", "content": summarized_content},
            {"role": "user", "content": example["end_user_message"]},
        ]

    print(f"🎯 [WORKER {worker_id}] Completed processing for {example_id}")

    # Return the completion with all metadata
    return {
        "final_completion": final_completion,
        "source_file": example["source_file"],
        "question_id": example["question_id"],
        "post_id": example["post_id"],
        "agent_type": example["agent_type"],
        "turn_number": example["turn_number"],
        "source_type": example["source_type"],
        "type": example["question_type"],
        "actual_answer": example["actual_answer"],
        "question": example["question"],
        "scaling": example["scaling"],
        "options": example["options"],
    }


async def create_completions_from_folder(
    folder_name: str,
    output_path: Path,
    workers: int = 20,
    seed: int = 1337,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Create completions file from folder containing task messages and participant results.

    Args:
        folder_name: Name of the folder (e.g., forecast_eval_20250913_115201)
        output_path: Path where to save the completions file
        workers: Number of parallel workers for processing
        seed: Random seed for reproducible results

    Returns:
        List of completion items
    """
    from pathlib import Path

    # Set up paths - go up to the ai-forecasts directory
    project_root = Path(__file__).parent.parent.parent.parent
    task_messages_dir = project_root / "evaluation_results" / folder_name
    participant_results_dir = project_root / "participant_results" / folder_name

    if not task_messages_dir.exists():
        raise FileNotFoundError(
            f"Task messages directory not found: {task_messages_dir}"
        )
    if not participant_results_dir.exists():
        raise FileNotFoundError(
            f"Participant results directory not found: {participant_results_dir}"
        )

    # Get all task message files
    task_files = list(task_messages_dir.glob("task_messages_*.json"))
    participant_files = list(participant_results_dir.glob("worker_results_*.json"))

    print(
        f"📁 Found {len(task_files)} task message files and {len(participant_files)} participant result files"
    )

    # Step 1: Create all examples without summarization
    print(f"🔄 Step 1: Creating examples from files...")
    examples = await create_examples_from_files(task_files, participant_files, seed)
    print(
        f"📊 Created {len(examples)} examples (should be ~999: 1 MarketMaker + 2 Team per question)"
    )

    # Apply limit if specified
    if limit and len(examples) > limit:
        print(f"🔢 Limiting to {limit} examples (from {len(examples)} total)")
        # Shuffle examples to get random selection
        import random

        random.seed(seed)
        random.shuffle(examples)
        examples = examples[:limit]
        print(f"📊 Selected {len(examples)} examples for processing")

    # Step 2: Process all examples with summarization in parallel
    print(
        f"🚀 Step 2: Processing {len(examples)} examples with summarization in parallel using {workers} workers..."
    )
    print(
        f"📊 Example breakdown: {sum(1 for e in examples if e['type'] == 'marketmaker')} MarketMaker, {sum(1 for e in examples if e['type'] == 'team')} Team"
    )
    # Remove semaphore to allow true parallel processing
    # semaphore = asyncio.Semaphore(workers)

    # Process all examples in parallel
    print(f"🔄 Starting parallel processing of {len(examples)} examples...")

    # Create all tasks first, then start them all at once
    tasks = []
    for i, example in enumerate(examples):
        task = asyncio.create_task(
            process_single_example_with_worker_id(example, None, i + 1)
        )
        tasks.append(task)

    print(f"🚀 Created {len(tasks)} parallel tasks - all should start simultaneously")

    # Add a small delay to ensure all tasks are created before any start executing
    await asyncio.sleep(0.001)

    completions = await asyncio.gather(*tasks)

    print(f"check Created {len(completions)} completions from folder {folder_name}")

    # Save completions file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(completions, f, indent=2, ensure_ascii=False)

    print(f"💾 Saved completions to {output_path}")
    return completions


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Prepare JSONL fine-tune data and optionally create a job."
    )
    p.add_argument(
        "raw_path", type=str, nargs="?", help="Path to raw completions JSON/JSONL file."
    )
    p.add_argument(
        "--folder",
        type=str,
        help="Folder name (e.g., forecast_eval_20250913_115201) to process task messages and participant results.",
    )
    p.add_argument(
        "--out",
        type=str,
        default=None,
        help="Output JSONL path. Defaults to <raw_basename>.jsonl in the same directory.",
    )
    p.add_argument(
        "--model",
        type=str,
        default="o4-mini",
        help="Fine-tune base model identifier (e.g., o4-mini).",
    )
    p.add_argument(
        "--no-tools",
        action="store_true",
        help="Do not include tool schemas in each training record.",
    )
    p.add_argument(
        "--upload",
        action="store_true",
        help="If set, upload the JSONL to OpenAI and create a fine-tuning job.",
    )
    p.add_argument(
        "--suffix",
        type=str,
        default=None,
        help="Optional fine-tune job suffix for easier identification.",
    )
    # RFT-specific options
    p.add_argument(
        "--rft",
        action="store_true",
        help="Create dataset in RFT shape (omit assistant labels) and, if uploading, create an RFT job.",
    )
    p.add_argument(
        "--grader",
        type=str,
        default=None,
        help="Path to JSON file with RFT grader configuration (required to create an RFT job).",
    )
    p.add_argument(
        "--response-format",
        type=str,
        default=None,
        help="Path to JSON file for Structured Outputs response_format to use in RFT.",
    )
    p.add_argument(
        "--hyperparameters",
        type=str,
        default=None,
        help="Path to JSON file with RFT hyperparameters.",
    )
    p.add_argument(
        "--val-split",
        type=float,
        default=0.0,
        help="If > 0, fraction of examples to write to a validation file for RFT jobs.",
    )
    p.add_argument(
        "--validation-raw",
        type=str,
        default=None,
        help="Optional separate raw completions JSON/JSONL file to build a validation JSONL from.",
    )
    p.add_argument(
        "--validation-out",
        type=str,
        default=None,
        help="Optional path to write the validation JSONL (defaults next to --out with .val.jsonl).",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=1337,
        help="Random seed for reproducible results (used for file selection, validation splitting, etc.).",
    )
    p.add_argument(
        "--include-extra-fields",
        action="store_true",
        help="Include all top-level fields from raw items (except final_completion) at the top-level of each record.",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Run a dry run that creates completions and grades them without uploading (requires OPENROUTER_BACKUP_KEY).",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of examples to process (for testing).",
    )
    p.add_argument(
        "--monitor",
        action="store_true",
        help="Monitor the fine-tuning job until completion after uploading.",
    )
    p.add_argument(
        "--monitor-interval",
        type=int,
        default=30,
        help="Seconds between status checks when monitoring (default: 30).",
    )
    p.add_argument(
        "--no-moderation",
        action="store_true",
        help="Skip moderation checks before uploading (use with caution).",
    )
    p.add_argument(
        "--test-edit",
        action="store_true",
        help="Create simplified training data (initial user + assistant + final user messages only) for moderation testing.",
    )
    p.add_argument(
        "--fold-system-messages",
        action="store_true",
        default=False,
        help="Fold system messages into user messages instead of keeping them separate (default: False).",
    )
    p.add_argument(
        "--evaluations",
        action="store_true",
        help="Run OpenAI Evals framework to test and debug graders with the prepared data.",
    )
    p.add_argument(
        "--workers",
        type=int,
        default=20,
        help="Number of parallel workers for processing API calls (default: 20).",
    )
    p.add_argument(
        "--data",
        action="store_true",
        help="Skip JSONL creation step and use existing JSONL file directly for upload.",
    )
    p.add_argument(
        "--train-jsonl",
        type=str,
        default=None,
        help="Path to existing training JSONL file (use with --val-jsonl for direct upload).",
    )
    p.add_argument(
        "--val-jsonl",
        type=str,
        default=None,
        help="Path to existing validation JSONL file (use with --train-jsonl for direct upload).",
    )
    p.add_argument(
        "--skip-processing",
        action="store_true",
        help="Skip all processing steps (forecast reason, moderation, etc.) and upload JSONL files directly.",
    )
    p.add_argument(
        "--recreate-train",
        action="store_true",
        help="Recreate train.jsonl from forecast_eval_20250913_115305.json with proper final user messages and Perplexity forecast reasons.",
    )
    return p.parse_args()


def ensure_even_distribution(
    items: List[Dict[str, Any]], limit: int
) -> List[Dict[str, Any]]:
    """
    Ensure an even distribution of question types when limiting the number of items.

    Args:
        items: List of items to sample from
        limit: Maximum number of items to return

    Returns:
        List of items with even distribution of question types
    """
    if len(items) <= limit:
        return items

    # Group items by question type
    type_groups = {}
    for item in items:
        # Handle both JSONL format (metadata.type) and regular format (type)
        if "metadata" in item and isinstance(item["metadata"], dict):
            question_type = item["metadata"].get("type", "unknown")
        else:
            question_type = item.get("type", "unknown")

        if question_type not in type_groups:
            type_groups[question_type] = []
        type_groups[question_type].append(item)

    # Print distribution info
    print(f"📊 Question type distribution in dataset:")
    for q_type, group_items in type_groups.items():
        print(f"   {q_type}: {len(group_items)} items")

    # Calculate how many items to take from each type
    num_types = len(type_groups)
    items_per_type = limit // num_types
    remainder = limit % num_types

    selected_items = []
    type_names = list(type_groups.keys())

    # Shuffle each group to get random samples
    import random

    for q_type in type_groups:
        random.shuffle(type_groups[q_type])

    # Distribute items evenly
    for i, q_type in enumerate(type_names):
        # Add one extra item to the first 'remainder' types
        count = items_per_type + (1 if i < remainder else 0)
        available = len(type_groups[q_type])
        take_count = min(count, available)

        selected_items.extend(type_groups[q_type][:take_count])
        print(f"   Selected {take_count} items from {q_type} type")

    # Shuffle the final selection to avoid ordering bias
    random.shuffle(selected_items)

    print(f"📊 Final distribution:")
    final_types = {}
    for item in selected_items:
        # Handle both JSONL format (metadata.type) and regular format (type)
        if "metadata" in item and isinstance(item["metadata"], dict):
            q_type = item["metadata"].get("type", "unknown")
        else:
            q_type = item.get("type", "unknown")
        final_types[q_type] = final_types.get(q_type, 0) + 1

    for q_type, count in final_types.items():
        print(f"   {q_type}: {count} items")

    return selected_items


async def direct_upload_jsonl_files(
    train_path: Path,
    val_path: Path,
    model: str,
    rft: bool = False,
    suffix: Optional[str] = None,
    grader_config_path: Optional[str] = None,
    response_format_path: Optional[str] = None,
    hyperparameters_path: Optional[str] = None,
    skip_moderation: bool = False,
) -> None:
    """
    Directly upload existing JSONL files to OpenAI without any processing.

    Args:
        train_path: Path to training JSONL file
        val_path: Path to validation JSONL file
        model: Base model identifier
        rft: Whether this is an RFT job
        suffix: Optional job suffix
        grader_config_path: Path to grader config JSON file
        response_format_path: Path to response format JSON file
        hyperparameters_path: Path to hyperparameters JSON file
        skip_moderation: Whether to skip moderation checks
    """
    try:
        from openai import OpenAI
    except ImportError:
        raise RuntimeError(
            "openai package not installed. Install with `pip install openai` to use --upload"
        )

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in the environment.")

    client = OpenAI(api_key=api_key)

    # Normalize model for RFT if user passed shorthand
    model_norm = model
    if rft and model.strip().lower() == "o4-mini":
        model_norm = "o4-mini-2025-04-16"

    # Load optional configurations
    grader_config = None
    if grader_config_path:
        try:
            grader_config = json.loads(
                Path(grader_config_path).read_text(encoding="utf-8")
            )
            print(f"✅ Loaded grader config from {grader_config_path}")
        except Exception as e:
            print(f"❌ Error loading grader config: {e}")
            raise
    elif rft:
        grader_config = default_rft_grader_config()
        print("✅ Using default RFT grader config")

    response_format = None
    if response_format_path:
        try:
            response_format = json.loads(
                Path(response_format_path).read_text(encoding="utf-8")
            )
            print(f"✅ Loaded response format from {response_format_path}")
        except Exception as e:
            print(f"❌ Error loading response format: {e}")
            raise
    elif rft:
        response_format = default_rft_response_format()
        print("✅ Using default RFT response format")

    hyperparameters = None
    if hyperparameters_path:
        try:
            hyperparameters = json.loads(
                Path(hyperparameters_path).read_text(encoding="utf-8")
            )
            print(f"✅ Loaded hyperparameters from {hyperparameters_path}")
        except Exception as e:
            print(f"❌ Error loading hyperparameters: {e}")
            raise

    # Skip moderation if requested
    final_train_path = train_path
    if not skip_moderation:
        print("🔍 Running moderation check on training file...")
        cleaned_path = train_path.with_suffix(".cleaned.jsonl")
        success, stats = run_moderation_check(train_path, cleaned_path)

        if not success:
            print("❌ Moderation check failed, aborting upload")
            return

        if stats.get("skipped"):
            print("⚠️  Moderation check skipped, using original file")
            final_train_path = train_path
        else:
            print(
                f"✅ Moderation check complete: {stats['safe_examples']}/{stats['total_examples']} examples safe"
            )
            if stats["flagged_examples"] > 0:
                print(f"🚫 {stats['flagged_examples']} examples flagged and removed")
            final_train_path = cleaned_path
    else:
        print(
            "⚠️  Skipping moderation check (--skip-processing or --no-moderation flag)"
        )

    # Upload files
    print(f"📤 Uploading training file: {final_train_path}")
    with final_train_path.open("rb") as f:
        uploaded_train = client.files.create(file=f, purpose="fine-tune")

    print(f"📤 Uploading validation file: {val_path}")
    with val_path.open("rb") as f:
        uploaded_val = client.files.create(file=f, purpose="fine-tune")

    # Build job kwargs
    job_kwargs: Dict[str, Any] = {
        "training_file": uploaded_train.id,
        "model": model_norm,
        "validation_file": uploaded_val.id,
    }
    if suffix:
        job_kwargs["suffix"] = suffix

    if rft:
        method: Dict[str, Any] = {
            "type": "reinforcement",
            "reinforcement": {"grader": grader_config},
        }
        if response_format:
            method["reinforcement"]["response_format"] = response_format
        if hyperparameters:
            method["reinforcement"]["hyperparameters"] = hyperparameters
        job_kwargs["method"] = method

    print(f"🚀 Creating fine-tuning job with model: {model_norm}")
    job = client.fine_tuning.jobs.create(**job_kwargs)

    print(f"\n🎉 Fine-tuning job created successfully!")
    print(f"   Job ID: {job.id}")
    print(f"   Training file ID: {uploaded_train.id}")
    print(f"   Validation file ID: {uploaded_val.id}")
    print(f"   Model: {model_norm}")
    print(f"   Status: {job.status}")

    print(f"\n📊 You can monitor the job at:")
    print(f"   https://platform.openai.com/finetune/{job.id}")


async def main() -> None:
    args = parse_args()

    # Set random seed for reproducible results
    import random

    random.seed(args.seed)
    print(f"🎲 Set random seed to {args.seed} for reproducible results")

    # Handle direct JSONL upload mode
    if args.train_jsonl and args.val_jsonl:
        if args.raw_path or args.folder:
            raise ValueError(
                "Cannot specify --train-jsonl/--val-jsonl with raw_path or --folder"
            )

        print("📄 Direct JSONL upload mode: using existing train and validation files")
        train_path = Path(args.train_jsonl).expanduser().resolve()
        val_path = Path(args.val_jsonl).expanduser().resolve()

        if not train_path.exists():
            raise FileNotFoundError(f"Training file not found: {train_path}")
        if not val_path.exists():
            raise FileNotFoundError(f"Validation file not found: {val_path}")

        # Validate JSONL files
        print(f"🔍 Validating training file: {train_path}")
        with train_path.open("r", encoding="utf-8") as f:
            train_lines = [line.strip() for line in f if line.strip()]
            for i, line in enumerate(train_lines, 1):
                try:
                    json.loads(line)
                except json.JSONDecodeError as e:
                    raise ValueError(f"Invalid JSON on line {i} of {train_path}: {e}")

        print(f"🔍 Validating validation file: {val_path}")
        with val_path.open("r", encoding="utf-8") as f:
            val_lines = [line.strip() for line in f if line.strip()]
            for i, line in enumerate(val_lines, 1):
                try:
                    json.loads(line)
                except json.JSONDecodeError as e:
                    raise ValueError(f"Invalid JSON on line {i} of {val_path}: {e}")

        print(f"📊 Training file has {len(train_lines)} examples")
        print(f"📊 Validation file has {len(val_lines)} examples")

        # Skip all processing and go directly to upload
        if args.upload:
            await direct_upload_jsonl_files(
                train_path=train_path,
                val_path=val_path,
                model=args.model,
                rft=args.rft,
                suffix=args.suffix,
                grader_config_path=args.grader,
                response_format_path=args.response_format,
                hyperparameters_path=args.hyperparameters,
                skip_moderation=args.skip_processing or args.no_moderation,
            )
        else:
            print("⚠️  Use --upload flag to actually upload the files")

        return

    # Handle folder input
    if args.folder:
        if args.raw_path:
            raise ValueError("Cannot specify both raw_path and --folder")

        # Create completions file from folder
        out_path = Path(args.out).expanduser().resolve()
        completions_path = out_path.parent / f"{args.folder}.json"

        print(f"📁 Processing folder: {args.folder}")
        items = await create_completions_from_folder(
            args.folder,
            completions_path,
            workers=args.workers,
            seed=args.seed,
            limit=args.limit,
        )

        if not items:
            print(f"No items found in folder {args.folder}. Nothing to do.")
            return

        # Set raw_path to the created completions file for further processing
        raw_path = completions_path
    else:
        if not args.raw_path:
            raise ValueError("Must specify either raw_path or --folder")

        raw_path = Path(args.raw_path).expanduser().resolve()
        if not raw_path.exists():
            raise FileNotFoundError(f"Raw file not found: {raw_path}")

        out_path = (
            Path(args.out).expanduser().resolve()
            if args.out
            else raw_path.with_suffix(".jsonl")
        )

        items = load_raw_items(raw_path)
        if not items:
            print(f"No items found in {raw_path}. Nothing to do.")
            return

    # Apply limit if specified
    if args.limit:
        items = ensure_even_distribution(items, args.limit)
        print(
            f"🔢 Limited to {len(items)} examples (--limit {args.limit}) with even distribution"
        )

    # Show test-edit mode if enabled
    if args.test_edit:
        print(
            "🧪 Test-edit mode: Simplifying messages to initial user + assistant + final user only"
        )

    # Determine mode: default to RFT for o4-mini; otherwise SFT unless --rft explicitly set
    mode = (
        "rft" if (args.rft or str(args.model).lower().startswith("o4-mini")) else "sft"
    )

    # Skip JSONL creation if --data flag is used
    if args.recreate_train:
        print("🔄 Recreating train data from forecast eval (--recreate-train flag)")
        forecast_eval_path = (
            "metac_bot_template/data/forecast_eval_20250913_115305.json"
        )
        await recreate_train_data_from_forecast_eval(
            forecast_eval_path=forecast_eval_path,
            output_path=out_path,
            limit=args.limit,
            workers=args.workers,
        )
        return

    # Apply RFT processing if in RFT mode (for both --data and --folder paths)
    if mode == "rft":
        print("🔄 Applying RFT processing with parallel API calls...")

        async def process_single_item_rft(item):
            """Process a single item for RFT with API calls."""
            print(
                f"🔍 DEBUG: Processing RFT item with title: {item.get('title', 'Unknown')[:50]}..."
            )

            # Check for both 'final_completion' and 'messages' fields
            completion = item.get("final_completion") or item.get("messages")
            if not isinstance(completion, list):
                print(f"⚠️ DEBUG: No valid completion found for item")
                return None

            # Apply RFT processing with API calls
            question_type = item.get("type", "numeric")
            question_details = item.get("question", {})
            title = question_details.get("title", "")
            cutoff_iso = item.get("cutoff_iso")
            actual_answer = item.get("actual_answer", "")
            open_time = item.get("open_time", "")

            print(f"🔍 DEBUG: About to call get_forecast_reason for: {title[:50]}...")

            # Get forecast reason using API call
            try:
                forecast_reason = await get_forecast_reason(
                    title, actual_answer, open_time
                )
                item["forecast_reason"] = forecast_reason
                print(
                    f"check DEBUG: Successfully got forecast reason for: {title[:50]}..."
                )
            except Exception as e:
                print(f"⚠️ Failed to get forecast reason for {title[:50]}...: {e}")
                item["forecast_reason"] = (
                    "Research and analysis based on available data"
                )

            # Use the original RFT processing with API calls
            messages = await simplify_messages_for_rft_with_api_calls(
                completion, question_type, question_details, title, cutoff_iso
            )
            if messages:
                # Create new item with processed messages in the correct format for RFT
                new_item = item.copy()
                new_item["messages"] = messages
                # Remove final_completion as it's not needed for RFT
                if "final_completion" in new_item:
                    del new_item["final_completion"]
                return new_item
            return None

        # Process all items in parallel
        import asyncio

        tasks = [process_single_item_rft(item) for item in items]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out None results and exceptions
        processed_items = []
        for result in results:
            if isinstance(result, Exception):
                print(f"⚠️ Error processing item: {result}")
            elif result is not None:
                processed_items.append(result)

        items = processed_items
        print(f"check Processed {len(items)} items, generated {len(items)} examples")

        # Run moderation check on RFT items
        items = await run_moderation_check_async(items)
        print(f"check After moderation: {len(items)} items remain")

        # Convert processed items back to lines for write_jsonl
        lines = [json.dumps(item) for item in items]
        n = len(lines)

    elif args.data:
        print("📄 Using existing JSONL file directly (--data flag)")
        # Read the existing JSONL file from the input path
        with open(raw_path, "r") as f:
            lines = f.readlines()
        n = len(lines)
        print(f"📊 Loaded {n} examples from existing JSONL file")

        # Parse JSONL items for processing
        items = []
        for line in lines:
            try:
                item = json.loads(line.strip())
                items.append(item)
            except json.JSONDecodeError:
                continue

        # Apply even distribution if limit is specified
        if args.limit and len(items) > args.limit:
            # Apply even distribution
            selected_items = ensure_even_distribution(items, args.limit)
            print(
                f"🔢 Limited to {len(selected_items)} examples (--limit {args.limit}) with even distribution"
            )
        else:
            selected_items = items

        # Apply RFT processing if in RFT mode
        if mode == "rft":
            print(
                "🔄 Applying RFT processing to existing data with parallel API calls..."
            )

            async def process_single_item_rft(item):
                """Process a single item for RFT with API calls."""
                print(
                    f"🔍 DEBUG: Processing RFT item with title: {item.get('title', 'Unknown')[:50]}..."
                )

                # Check for both 'final_completion' and 'messages' fields
                completion = item.get("final_completion") or item.get("messages")
                if not isinstance(completion, list):
                    print(f"⚠️ DEBUG: No valid completion found for item")
                    return None

                # Apply RFT processing with API calls
                question_type = item.get("type", "numeric")
                question_details = item.get("question", {})
                title = question_details.get("title", "")
                cutoff_iso = item.get("cutoff_iso")
                actual_answer = item.get("actual_answer", "")
                open_time = item.get("open_time", "")

                print(
                    f"🔍 DEBUG: About to call get_forecast_reason for: {title[:50]}..."
                )

                # Get forecast reason using API call
                try:
                    forecast_reason = await get_forecast_reason(
                        title, actual_answer, open_time
                    )
                    item["forecast_reason"] = forecast_reason
                    print(
                        f"check DEBUG: Successfully got forecast reason for: {title[:50]}..."
                    )
                except Exception as e:
                    print(f"⚠️ Failed to get forecast reason for {title[:50]}...: {e}")
                    item["forecast_reason"] = (
                        "Research and analysis based on available data"
                    )

                # Use the original RFT processing with API calls
                messages = await simplify_messages_for_rft_with_api_calls(
                    completion, question_type, question_details, title, cutoff_iso
                )
                if messages:
                    # Create new item with processed messages in the correct format for RFT
                    new_item = item.copy()
                    new_item["messages"] = messages
                    # Remove final_completion as it's not needed for RFT
                    if "final_completion" in new_item:
                        del new_item["final_completion"]
                    return new_item
                return None

            # Process all items in parallel
            import asyncio

            tasks = [process_single_item_rft(item) for item in selected_items]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out None results and exceptions
            processed_items = []
            for result in results:
                if isinstance(result, Exception):
                    print(f"⚠️ Error processing item: {result}")
                elif result is not None:
                    processed_items.append(result)

            selected_items = processed_items
            print(
                f"check Processed {len(selected_items)} items for RFT with parallel API calls"
            )

            # Run moderation check on RFT items
            selected_items = await run_moderation_check_async(selected_items)
            print(f"check After moderation: {len(selected_items)} items remain")

        # Convert back to lines
        lines = [json.dumps(item) + "\n" for item in selected_items]
        n = len(lines)
    else:
        lines, n = await build_jsonl_records(
            items,
            include_tools=not args.no_tools,
            mode=mode,
            include_extra_fields=(args.include_extra_fields or mode == "rft"),
            fold_system_messages=args.fold_system_messages,
            test_edit=args.test_edit,
            workers=args.workers,
        )

    # Optional validation dataset
    val_lines: List[str] = []
    val_n = 0
    if args.validation_raw:
        val_raw = Path(args.validation_raw).expanduser().resolve()
        if not val_raw.exists():
            raise FileNotFoundError(f"Validation raw file not found: {val_raw}")
        val_items = load_raw_items(val_raw)
        val_lines, val_n = await build_jsonl_records(
            val_items,
            include_tools=not args.no_tools,
            mode=mode,
            include_extra_fields=args.include_extra_fields,
            fold_system_messages=args.fold_system_messages,
            test_edit=args.test_edit,
            workers=args.workers,
        )
    elif args.val_split and args.val_split > 0.0:
        # shuffle and split
        rng = random.Random(args.seed)
        idxs = list(range(len(lines)))
        rng.shuffle(idxs)
        cut = max(1, int(len(lines) * float(args.val_split)))
        val_idxs = set(idxs[:cut])
        new_lines: List[str] = []
        for i, line in enumerate(lines):
            if i in val_idxs:
                val_lines.append(line)
            else:
                new_lines.append(line)
        lines = new_lines
        n = len(lines)
        val_n = len(val_lines)

    # Pretty print first 5 samples for debugging
    # print(f"\n{'='*80}")
    # print("DEBUG: First 5 training samples")
    # print(f"{'='*80}")
    # for i, line in enumerate(lines[:5], 1):
    #     try:
    #         sample = json.loads(line)
    #         print(f"\n--- Sample {i} ---")
    #         print(json.dumps(sample, indent=2, ensure_ascii=False))
    #     except json.JSONDecodeError as e:
    #         print(f"\n--- Sample {i} (JSON Error) ---")
    #         print(f"Error: {e}")
    #         print(f"Raw line: {line[:200]}...")
    # print(f"{'='*80}")

    # Write files and output paths at the very end
    write_jsonl(lines, out_path)
    print(f"Wrote {n} training examples to {out_path}")

    validation_out_path: Optional[Path] = None
    if val_lines:
        validation_out_path = (
            Path(args.validation_out).expanduser().resolve()
            if args.validation_out
            else out_path.with_name(out_path.stem + ".val.jsonl")
        )
        write_jsonl(val_lines, validation_out_path)
        print(f"Wrote {val_n} validation examples to {validation_out_path}")

    # Handle dry run (local evaluations) - skip for folder mode and --data flag
    if args.dry_run and not args.folder and not args.data:
        print(f"🔍 Running local evaluations on prepared data...")
        await run_local_evaluations(
            jsonl_path=out_path, model=args.model, limit=args.limit or 5
        )
        return
    elif args.dry_run and args.folder:
        print("⚠️ Skipping dry run for folder mode")
    elif args.dry_run and args.data and not args.evaluations:
        print("🔍 Running local evaluations on existing JSONL data...")
        await run_local_evaluations(
            jsonl_path=out_path, model=args.model, limit=args.limit or 5
        )
        return
    elif args.dry_run and args.data and args.evaluations:
        print(
            "⚠️ Skipping local evaluations for --data flag, proceeding to OpenAI upload"
        )

    # Handle OpenAI evaluations upload
    if args.evaluations:
        print(f"🔍 Uploading evaluations to OpenAI Evals framework...")
        await run_openai_evaluations_upload(
            jsonl_path=out_path, model=args.model, limit=args.limit or 5
        )

    if args.upload and args.folder is None:
        try:
            # Run moderation check before uploading (unless disabled)
            if args.no_moderation:
                print("⚠️  Skipping moderation check (--no-moderation flag)")
                final_path = out_path
            else:
                print("🔍 Running moderation check before upload...")
                cleaned_path = out_path.with_suffix(".cleaned.jsonl")
                success, stats = run_moderation_check(out_path, cleaned_path)

                if not success:
                    print("ex Moderation check failed, aborting upload")
                    return

                if stats.get("skipped"):
                    print("⚠️  Moderation check skipped, using original file")
                    final_path = out_path
                else:
                    print(
                        f"check Moderation check complete: {stats['safe_examples']}/{stats['total_examples']} examples safe"
                    )
                    if stats["flagged_examples"] > 0:
                        print(
                            f"🚫 {stats['flagged_examples']} examples flagged and removed"
                        )
                    final_path = cleaned_path

            grader_config = None
            if args.grader:
                grader_config = json.loads(
                    Path(args.grader).read_text(encoding="utf-8")
                )
            elif mode == "rft":
                grader_config = default_rft_grader_config()

            response_format = None
            if args.response_format:
                response_format = json.loads(
                    Path(args.response_format).read_text(encoding="utf-8")
                )
            elif mode == "rft":
                response_format = default_rft_response_format()
            hyperparameters = None
            if args.hyperparameters:
                hyperparameters = json.loads(
                    Path(args.hyperparameters).read_text(encoding="utf-8")
                )

            # If uploading RFT and no validation provided/split, default to 10%
            if (
                mode == "rft"
                and validation_out_path is None
                and not (args.val_split and args.val_split > 0.0)
                and not args.validation_raw
            ):
                rng = random.Random(args.seed)
                idxs = list(range(len(lines)))
                rng.shuffle(idxs)
                cut = max(1, int(len(lines) * 0.1))
                val_idxs = set(idxs[:cut])
                new_lines: List[str] = []
                val_lines2: List[str] = []
                for i, line in enumerate(lines):
                    if i in val_idxs:
                        val_lines2.append(line)
                    else:
                        new_lines.append(line)
                lines = new_lines
                n = len(lines)
                validation_out_path = out_path.with_name(out_path.stem + ".val.jsonl")
                write_jsonl(val_lines2, validation_out_path)
                print(
                    f"Wrote {len(val_lines2)} validation examples to {validation_out_path}"
                )

            print(f"📁 Uploading training file: {final_path}")
            if validation_out_path and validation_out_path.exists():
                print(f"📁 Uploading validation file: {validation_out_path}")

            result = create_finetune_job(
                final_path,
                model=args.model,
                suffix=args.suffix,
                rft=(mode == "rft"),
                validation_jsonl_path=validation_out_path,
                grader_config=grader_config,
                response_format=response_format,
                hyperparameters=hyperparameters,
            )
            print(
                "Created fine-tune job:",
                json.dumps(result, indent=2),
            )

            # Monitor job if requested
            if args.monitor and "job_id" in result:
                print(f"\n🔍 Starting job monitoring...")
                try:
                    monitor_result = monitor_finetune_job(
                        result["job_id"], check_interval=args.monitor_interval
                    )
                    print(f"\n📊 Final monitoring result:")
                    print(json.dumps(monitor_result, indent=2))
                except Exception as monitor_error:
                    print(f"ex Error during monitoring: {monitor_error}")
                    print("Job was created successfully, but monitoring failed.")
        except Exception as e:
            print("Failed to create fine-tune job:", e)
            print(
                "The JSONL is prepared; you can upload/create the job later once configured."
            )
    elif args.upload and args.folder is not None and mode != "rft":
        print("⚠️ Skipping upload for folder mode (non-RFT)")
    elif args.upload and args.folder is not None and mode == "rft":
        print("🚀 Uploading RFT data from folder mode...")
        try:
            # Moderation check already done during RFT processing
            print("check Moderation check already completed during RFT processing")

            # Upload to OpenAI for fine-tuning
            print(f"📤 Uploading {out_path} to OpenAI for fine-tuning...")

            # Use the same upload logic as the non-RFT path
            grader_config = default_rft_grader_config()
            response_format = default_rft_response_format()

            # Use a model that supports RFT - use o4-mini for RFT
            rft_model = "o4-mini" if args.model == "o4-mini" else args.model

            # Create validation file for RFT (required by OpenAI)
            validation_path = out_path.parent / f"{out_path.stem}_validation.jsonl"
            if out_path.exists():
                # Read training data and split for validation
                with open(out_path, "r") as f:
                    lines = f.readlines()

                # Use 20% for validation (minimum 1, maximum 3 for small datasets)
                n_validation = max(1, min(3, len(lines) // 5))
                validation_lines = lines[:n_validation]
                training_lines = lines[n_validation:]

                # Write validation file
                with open(validation_path, "w") as f:
                    f.writelines(validation_lines)

                # Rewrite training file with remaining data
                with open(out_path, "w") as f:
                    f.writelines(training_lines)

                print(
                    f"📊 Created validation file with {len(validation_lines)} examples"
                )
                print(f"📊 Training file now has {len(training_lines)} examples")

            result = create_finetune_job(
                out_path,
                model=rft_model,
                suffix=args.suffix,
                rft=True,
                validation_jsonl_path=validation_path,
                grader_config=grader_config,
                response_format=response_format,
                hyperparameters=None,
            )
            print(f"check Fine-tuning job created:")
            print(json.dumps(result, indent=2))

            # Monitor the job if requested (always monitor RFT jobs)
            if (args.monitor or mode == "rft") and "job_id" in result:
                print(f"\n🔍 Starting job monitoring...")
                try:
                    monitor_result = monitor_finetune_job(
                        result["job_id"], check_interval=args.monitor_interval
                    )
                    print(f"\n📊 Final monitoring result:")
                    print(json.dumps(monitor_result, indent=2))
                except Exception as monitor_error:
                    print(f"ex Error during monitoring: {monitor_error}")
                    print("Job was created successfully, but monitoring failed.")
        except Exception as e:
            print("Failed to create fine-tune job:", e)
            print(
                "The JSONL is prepared; you can upload/create the job later once configured."
            )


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
        return None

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


async def run_local_evaluations(
    jsonl_path: Path,
    model: str = "o4-mini-2025-04-16",
    limit: int = 10,
    workers: int = 20,
) -> None:
    """Run local evaluations to test and debug graders."""
    print(f"🔍 Running local evaluations to test graders...")
    print(f"📁 Using data from: {jsonl_path}")
    print(f"🤖 Using model: {model}")
    print(f"🔢 Limited to: {limit} examples")

    try:
        import openai
        from openai import OpenAI
    except ImportError:
        print("ex OpenAI package not installed. Install with: pip install openai")
        return

    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ex OPENAI_API_KEY not set. Please set your OpenAI API key.")
        return

    client = OpenAI(api_key=api_key)

    # Load the JSONL data
    print(f"📊 Loading evaluation data...")
    samples = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= limit:
                break
            if line.strip():
                try:
                    sample = json.loads(line)
                    samples.append(sample)
                except json.JSONDecodeError as e:
                    print(f"⚠️  Skipping invalid JSON on line {i+1}: {e}")
                    continue

    print(f"check Loaded {len(samples)} samples for evaluation")

    if not samples:
        print("ex No valid samples found for evaluation")
        return

    # Test each grader using default RFT grader config
    grader_config = default_rft_grader_config()

    # Store all results for comprehensive table
    all_results = {}
    sample_details = []  # Store detailed info for each sample

    # Initialize results storage for each grader
    for grader_id, config in grader_config["graders"].items():
        grader_name = config["name"]
        all_results[grader_name] = []

    # Iterate through samples first, then graders inside each sample
    for i, sample in enumerate(samples):
        print(f"\n{'='*80}")
        print(f"📋 Processing Sample {i+1}/{len(samples)}")
        print(f"{'='*80}")

        # Extract necessary data from sample
        messages = sample.get("messages", [])
        if not messages:
            print("ex No messages found in sample")
            continue

        # Get item metadata
        metadata = sample.get("metadata", {})
        question_title = metadata.get("title", "Unknown Question")
        question_type = metadata.get("type", "unknown")
        actual_answer = sample.get("actual_answer", "unknown")
        forecast_reason = sample.get("forecast_reason", "No forecast reason available")

        print(f"📋 Question: {question_title}")
        print(f"📋 Type: {question_type}")
        print(f"📋 Actual Answer: {actual_answer}")

        # Run completion once per sample
        completion_result = await get_completion_with_reasoning(messages=messages)
        completion = completion_result.get("content", "")
        print(f"📝 Completion length: {len(completion)} chars")
        print(f"🔍 Completion preview: {completion[:200]}...")

        # Store sample details
        sample_details.append(
            {
                "question": question_title,
                "type": question_type,
                "actual_answer": actual_answer,
                "completion": completion,
            }
        )

        # Now iterate through graders for this sample
        for grader_id, config in grader_config["graders"].items():
            grader_name = config["name"]
            grader_type = config["type"]
            print(f"\n--- Testing {grader_name} (Type: {grader_type}) ---")

            # Prepare grader input based on grader type
            if grader_type == "python":
                # This is a Python grader - execute the Python function directly
                print(f"🐍 Executing Python grader: {grader_name}")
                try:
                    # Use the Python grader source from the config
                    python_source = config.get("source", "")
                    if not python_source:
                        print(f"ex No source code found for Python grader {grader_id}")
                        all_results[grader_name].append(0.0)
                        continue

                    exec_globals = {}
                    exec(python_source, exec_globals)

                    # Prepare sample data for the grader
                    sample_dict = {"output_text": completion, "messages": messages}

                    # Call the grade function
                    if "grade" in exec_globals:
                        score = exec_globals["grade"](sample_dict, sample)
                        print(f"check Python grader score: {score}")
                        all_results[grader_name].append(score)

                        # Store extracted forecast for the first grader (Python grader)
                        if grader_id == list(grader_config["graders"].keys())[0]:
                            # Try to get the extracted forecast from the grader's execution
                            if "extracted_forecast" in exec_globals:
                                sample_details[i]["extracted_forecast"] = exec_globals[
                                    "extracted_forecast"
                                ]
                            else:
                                sample_details[i][
                                    "extracted_forecast"
                                ] = "Not extracted"
                    else:
                        print("ex No grade function found in Python grader")
                        all_results[grader_name].append(0.0)

                except Exception as e:
                    print(f"ex Python grader error: {e}")
                    all_results[grader_name].append(0.0)
            elif grader_type == "score_model":
                # This is a model grader - use the prompt template
                print(f"🤖 Calling model grader: {grader_name}")
                grader_prompt_template = config["input"][0]["content"]
                grader_input = grader_prompt_template.replace(
                    "{{item.title}}", question_title
                )
                grader_input = grader_input.replace("{{item.type}}", question_type)
                grader_input = grader_input.replace(
                    "{{item.actual_answer}}", str(actual_answer)
                )
                grader_input = grader_input.replace(
                    "{{item.forecast_reason}}", forecast_reason
                )
                grader_input = grader_input.replace(
                    "{{sample.output_text}}", completion
                )
                grader_input = grader_input.replace(
                    "{{sample.choices[0].message.reasoning_content}}",
                    "No reasoning content available",
                )

                try:
                    # Use shared completion function
                    grader_messages = [{"role": "user", "content": grader_input}]
                    result = await get_completion_with_reasoning(
                        messages=grader_messages, model="openrouter/openai/o4-mini"
                    )

                    if not result["success"]:
                        print(
                            f"ex Error calling grader: {result.get('error', 'Unknown error')}"
                        )
                        all_results[grader_name].append(0.0)
                        continue

                    score_text = result["content"].strip()
                    reasoning_content = result["reasoning_content"]

                    print(f"📊 Grader response: {score_text}")

                    # Display reasoning if available
                    if reasoning_content:
                        print(f"🧠 Grader reasoning: {reasoning_content}")
                    else:
                        print(f"🧠 Grader reasoning: No reasoning content available")

                    # Try to extract numeric score
                    import re

                    score_match = re.search(r"(\d*\.?\d+)", score_text)
                    if score_match:
                        score = float(score_match.group(1))
                        if 0.0 <= score <= 1.0:
                            print(f"check Extracted score: {score}")
                            all_results[grader_name].append(score)
                        else:
                            print(f"⚠️  Score out of range: {score}")
                            all_results[grader_name].append(0.0)
                    else:
                        print(f"⚠️  Could not extract numeric score from: {score_text}")
                        all_results[grader_name].append(0.0)

                except Exception as e:
                    print(f"ex Error calling grader: {e}")
                    all_results[grader_name].append(0.0)
            else:
                print(f"⚠️  Unsupported grader type: {grader_type}")
                all_results[grader_name].append(0.0)

    # Print summary for each grader
    print(f"\n{'='*80}")
    print(f"📊 GRADER RESULTS SUMMARY")
    print(f"{'='*80}")

    for grader_name, results in all_results.items():
        if results:
            avg_score = sum(results) / len(results)
            min_score = min(results)
            max_score = max(results)
            print(f"\n📊 {grader_name} Results Summary:")
            print(f"   Average Score: {avg_score:.3f}")
            print(f"   Min Score: {min_score:.3f}")
            print(f"   Max Score: {max_score:.3f}")
            print(f"   Total Samples: {len(results)}")
        else:
            print(f"\nex No valid results for {grader_name}")

    # Print comprehensive results table
    print(f"\n{'='*120}")
    print(f"📊 COMPREHENSIVE EVALUATION RESULTS TABLE")
    print(f"{'='*120}")

    if all_results and sample_details:
        # Get grader names
        grader_names = list(all_results.keys())

        # Print detailed table for each sample
        for i, sample_detail in enumerate(sample_details):
            print(f"\n{'─'*120}")
            print(f"📋 SAMPLE {i+1}")
            print(f"{'─'*120}")

            # Question details
            print(f"❓ Question: {sample_detail['question']}")
            print(f"📊 Type: {sample_detail['type']}")
            print(f"check Actual Answer: {sample_detail['actual_answer']}")

            # Completion preview (truncated)
            completion_preview = (
                sample_detail["completion"][:300] + "..."
                if len(sample_detail["completion"]) > 300
                else sample_detail["completion"]
            )
            print(f"📝 Completion Preview: {sample_detail['completion']}")

            # Scores table
            print(f"\n📈 SCORES:")
            print(f"{'Grader':<25} {'Score':<8} {'Weight':<8}")
            print(f"{'─'*41}")

            sample_scores = []
            combined_score = 0.0

            for j, grader_name in enumerate(grader_names):
                if i < len(all_results[grader_name]):
                    score = all_results[grader_name][i]
                    sample_scores.append(score)

                    # Determine weight based on grader type
                    if "Python" in grader_name:
                        weight = 0.5
                    elif "Reasoning" in grader_name:
                        weight = 0.3
                    elif "Research" in grader_name:
                        weight = 0.2
                    else:
                        weight = 0.0

                    combined_score += weight * score

                    print(f"{grader_name:<25} {score:<8.3f} {weight:<8.1f}")
                else:
                    print(f"{grader_name:<25} {'N/A':<8} {'0.0':<8}")

            print(f"{'─'*41}")
            print(f"{'COMBINED SCORE':<25} {combined_score:<8.3f} {'1.0':<8}")

        # Print question-by-question summary table
        print(f"\n{'='*150}")
        print(f"📊 QUESTION-BY-QUESTION SUMMARY TABLE")
        print(f"{'='*150}")

        # Create header
        header = f"{'Question':<40} {'Type':<12} {'Extracted':<20} {'Actual':<20}"
        for grader_name in grader_names:
            header += f"{grader_name[:15]:<16}"
        header += f"{'Combined':<12}"
        print(header)
        print("-" * len(header))

        # Print each question's data
        combined_scores = []
        for i, sample_detail in enumerate(sample_details):
            # Truncate question for display
            question_display = (
                sample_detail["question"][:37] + "..."
                if len(sample_detail["question"]) > 40
                else sample_detail["question"]
            )

            # Format extracted forecast
            extracted_display = (
                str(sample_detail.get("extracted_forecast", "N/A"))[:17] + "..."
                if len(str(sample_detail.get("extracted_forecast", "N/A"))) > 20
                else str(sample_detail.get("extracted_forecast", "N/A"))
            )

            # Format actual answer
            actual_display = (
                str(sample_detail["actual_answer"])[:17] + "..."
                if len(str(sample_detail["actual_answer"])) > 20
                else str(sample_detail["actual_answer"])
            )

            row = f"{question_display:<40} {sample_detail['type']:<12} {extracted_display:<20} {actual_display:<20}"

            # Calculate combined score for this question
            combined_score = 0.0
            for grader_name in grader_names:
                if i < len(all_results[grader_name]):
                    score = all_results[grader_name][i]
                    row += f"{score:<16.3f}"

                    # Add to combined score with weights
                    if "Python" in grader_name:
                        combined_score += 0.5 * score
                    elif "Reasoning" in grader_name:
                        combined_score += 0.3 * score
                    elif "Research" in grader_name:
                        combined_score += 0.2 * score
                else:
                    row += f"{'N/A':<16}"

            row += f"{combined_score:<12.3f}"
            print(row)
            combined_scores.append(combined_score)

        print("-" * len(header))

        # Print overall statistics
        print(f"\n📈 OVERALL STATISTICS:")
        print(f"{'='*80}")

        for grader_name, results in all_results.items():
            if results:
                avg_score = sum(results) / len(results)
                min_score = min(results)
                max_score = max(results)
                print(f"\n🔍 {grader_name}:")
                print(f"   Average: {avg_score:.3f}")
                print(f"   Range: {min_score:.3f} - {max_score:.3f}")
                print(f"   Count: {len(results)}")

        if combined_scores:
            combined_avg = sum(combined_scores) / len(combined_scores)
            combined_min = min(combined_scores)
            combined_max = max(combined_scores)
            print(f"\n🎯 COMBINED SCORE:")
            print(f"   Average: {combined_avg:.3f}")
            print(f"   Range: {combined_min:.3f} - {combined_max:.3f}")
            print(f"   Count: {len(combined_scores)}")

    print(f"\ncheck Local evaluation complete!")


async def recreate_train_data_from_forecast_eval(
    forecast_eval_path: str,
    output_path: str,
    limit: Optional[int] = None,
    workers: int = 20,
) -> None:
    """
    Recreate train.jsonl from forecast_eval_20250913_115305.json with proper final user messages
    and Perplexity forecast reasons.

    Args:
        forecast_eval_path: Path to the forecast eval JSON file
        output_path: Path to output the recreated train.jsonl
        limit: Optional limit on number of examples to process
        workers: Number of parallel workers for processing API calls
    """
    print(f"🔄 Recreating train data from forecast eval...")
    print(f"📁 Source: {forecast_eval_path}")
    print(f"📁 Output: {output_path}")
    print(f"👥 Using {workers} parallel workers")

    # Load the forecast eval data
    with open(forecast_eval_path, "r", encoding="utf-8") as f:
        forecast_data = json.load(f)

    print(f"📊 Loaded {len(forecast_data)} examples from forecast eval")

    if limit:
        forecast_data = forecast_data[:limit]
        print(f"🔢 Limited to {len(forecast_data)} examples")

    # Process items in parallel batches
    import asyncio
    from asyncio import Semaphore

    semaphore = Semaphore(workers)

    async def process_single_item(
        item: Dict[str, Any], index: int
    ) -> Optional[Dict[str, Any]]:
        """Process a single item with rate limiting."""
        async with semaphore:
            try:
                # Extract the final completion messages
                final_completion = item.get("final_completion", [])
                if not final_completion:
                    print(f"⚠️  Skipping item {index+1}: no final_completion")
                    return None

                # Get question details
                question = item.get("question", {})
                question_type = question.get("type", "binary")
                question_title = question.get("title", "Unknown Question")
                actual_answer = item.get("actual_answer", "unknown")

                # Create proper messages structure
                messages = []

                # Add all messages from final_completion except the last user message
                for j, msg in enumerate(final_completion[:-1]):
                    messages.append({"role": msg["role"], "content": msg["content"]})

                # Create the proper final user message using _get_final_user_message_for_type
                final_user_message = _get_final_user_message_for_type(
                    question_type, question.get("scaling", {})
                )
                messages.append({"role": "user", "content": final_user_message})

                # Get forecast reason from Perplexity API
                forecast_reason = "No forecast reason available"
                try:
                    # Extract open_time from the first user message if available
                    open_time = "2025-04-23T20:00:00Z"  # Default fallback
                    if final_completion and final_completion[0].get("role") == "user":
                        content = final_completion[0].get("content", "")
                        if "Today is" in content:
                            import re

                            time_match = re.search(r"Today is ([^Z]+Z)", content)
                            if time_match:
                                open_time = time_match.group(1)

                    forecast_reason = await get_forecast_reason(
                        question_title, actual_answer, open_time
                    )
                    if index % 50 == 0:  # Only print progress for every 50th item
                        print(
                            f"check Got forecast reason for: {question_title[:50]}..."
                        )
                except Exception as e:
                    print(
                        f"⚠️  Failed to get forecast reason for {question_title[:50]}...: {e}"
                    )
                    forecast_reason = f"Error getting forecast reason: {str(e)}"

                # Create the recreated sample
                recreated_sample = {
                    "messages": messages,
                    "tools": [
                        {
                            "type": "function",
                            "function": {
                                "name": "call_perplexity",
                                "description": "Calls the Perplexity API for research and analysis on a query.",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "query": {
                                            "type": "string",
                                            "description": "Search query or prompt.",
                                        },
                                        "model": {
                                            "type": "string",
                                            "description": "Perplexity model to use.",
                                            "default": "sonar-reasoning-pro",
                                        },
                                        "reasoning": {
                                            "type": "string",
                                            "description": "Brief reason for the call to aid chain-of-thought structuring (no private info).",
                                            "default": "No reasoning provided",
                                        },
                                    },
                                    "required": ["query"],
                                    "additionalProperties": False,
                                },
                            },
                        },
                        {
                            "type": "function",
                            "function": {
                                "name": "call_asknews",
                                "description": "Calls the AskNews API to get relevant news articles for a query.",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "query": {
                                            "type": "string",
                                            "description": "News query or topic.",
                                        },
                                        "n_articles": {
                                            "type": "integer",
                                            "description": "Maximum number of articles to return.",
                                            "default": 5,
                                            "minimum": 1,
                                            "maximum": 50,
                                        },
                                        "reasoning": {
                                            "type": "string",
                                            "description": "Brief reason for the call to aid chain-of-thought structuring (no private info).",
                                            "default": "No reasoning provided",
                                        },
                                    },
                                    "required": ["query"],
                                    "additionalProperties": False,
                                },
                            },
                        },
                        {
                            "type": "function",
                            "function": {
                                "name": "calculator",
                                "description": "A safe calculator for basic arithmetic operations.",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "expression": {
                                            "type": "string",
                                            "description": "Mathematical expression using + - * / ( ) and numbers.",
                                        },
                                        "reasoning": {
                                            "type": "string",
                                            "description": "Brief reason for the calculation (no private info).",
                                            "default": "No reasoning provided",
                                        },
                                    },
                                    "required": ["expression"],
                                    "additionalProperties": False,
                                },
                            },
                        },
                    ],
                    "metadata": {
                        "post_id": item.get("post_id"),
                        "question_id": item.get("question_id"),
                        "type": question_type,
                    },
                    "title": question_title,
                    "type": question_type,
                    "actual_answer": actual_answer,
                    "forecast_reason": forecast_reason,
                    "extra_details": {},
                    "question": question,
                    "scaling": question.get("scaling", {}),
                    "community_forecast": {},
                }

                return recreated_sample

            except Exception as e:
                print(f"⚠️  Error processing item {index+1}: {e}")
                return None

    # Process all items in parallel
    print(f"🚀 Starting parallel processing with {workers} workers...")
    tasks = [process_single_item(item, i) for i, item in enumerate(forecast_data)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Filter out None results and exceptions
    recreated_samples = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"⚠️  Exception in item {i+1}: {result}")
        elif result is not None:
            recreated_samples.append(result)

    # Write the recreated samples to JSONL
    with open(output_path, "w", encoding="utf-8") as f:
        for sample in recreated_samples:
            f.write(json.dumps(sample) + "\n")

    print(f"check Successfully recreated {len(recreated_samples)} samples")
    print(f"📁 Saved to: {output_path}")


async def enrich_sample_for_graders(sample: Dict[str, Any]) -> Dict[str, Any]:
    """Enrich sample with required fields for graders."""
    enriched = sample.copy()

    # Extract fields from messages and metadata
    messages = sample.get("messages", [])
    metadata = sample.get("metadata", {})

    # Extract title from existing data or first user message
    title = enriched.get("title", "Unknown Question")
    if title == "Unknown Question" and messages and messages[0].get("role") == "user":
        content = messages[0].get("content", "")
        if "Title:" in content:
            title_line = [
                line for line in content.split("\n") if line.startswith("Title:")
            ]
            if title_line:
                title = title_line[0].replace("Title:", "").strip()

    # Extract type from metadata or existing data
    question_type = metadata.get("type", enriched.get("type", "unknown"))

    # Extract actual answer from existing data or use placeholder
    actual_answer = enriched.get("actual_answer", "unknown")

    # Extract open_time from metadata or use a default
    open_time = metadata.get("open_time", "2025-04-23T20:00:00Z")

    # Get forecast reason - use existing one if available, otherwise get from Perplexity API
    forecast_reason = enriched.get("forecast_reason", "No forecast reason available")

    # Only call Perplexity API if we don't already have a forecast reason
    if not forecast_reason or forecast_reason == "No forecast reason available":
        if title and actual_answer and open_time:
            try:
                forecast_reason = await get_forecast_reason(
                    title, actual_answer, open_time
                )
                print(f"check Got forecast reason for: {title[:50]}...")
            except Exception as e:
                print(f"⚠️  Failed to get forecast reason for {title[:50]}...: {e}")
                forecast_reason = f"Error getting forecast reason: {str(e)}"
    else:
        print(f"check Using existing forecast reason for: {title[:50]}...")

    # Preserve original question structure if it exists, otherwise create minimal one
    original_question = enriched.get("question", {})
    if original_question and isinstance(original_question, dict):
        # Preserve the full question structure including scaling, options, etc.
        question_data = original_question.copy()
        # Ensure type is set correctly
        question_data["type"] = question_type
    else:
        # Create minimal question structure
        question_data = {"id": metadata.get("question_id"), "type": question_type}

    # Preserve original scaling if it exists
    original_scaling = enriched.get("scaling", {})
    scaling_data = original_scaling if original_scaling else {}

    # Add required fields
    enriched.update(
        {
            "title": title,
            "type": question_type,
            "actual_answer": actual_answer,
            "forecast_reason": forecast_reason,
            "extra_details": enriched.get("extra_details", {}),
            "question": question_data,
            "scaling": scaling_data,
            "community_forecast": enriched.get("community_forecast", {}),
        }
    )

    return enriched


async def run_openai_evaluations_upload(
    jsonl_path: Path, model: str = "o4-mini-2025-04-16", limit: int = 10
) -> None:
    """Upload evaluations to OpenAI Evals framework."""
    print(f"🔍 Uploading evaluations to OpenAI Evals framework...")
    print(f"📁 Using data from: {jsonl_path}")
    print(f"🤖 Using model: {model}")
    print(f"🔢 Limited to: {limit} examples")

    try:
        import openai
        from openai import OpenAI
    except ImportError:
        print("ex OpenAI package not installed. Install with: pip install openai")
        return

    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ex OPENAI_API_KEY not set. Please set your OpenAI API key.")
        return

    client = OpenAI(api_key=api_key)

    # Load the JSONL data
    print(f"📊 Loading evaluation data...")
    samples = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if line.strip():
                try:
                    sample = json.loads(line)

                    # Enrich the sample with required fields for graders
                    enriched_sample = await enrich_sample_for_graders(sample)
                    samples.append(enriched_sample)

                    # Apply limit after enrichment
                    if limit and len(samples) >= limit:
                        break
                except json.JSONDecodeError as e:
                    print(f"⚠️  Skipping invalid JSON on line {i+1}: {e}")
                    continue

    print(f"check Loaded {len(samples)} samples for evaluation")

    if not samples:
        print("ex No valid samples found for evaluation")
        return

    # Get the default grader configuration
    grader_config = default_rft_grader_config()
    eval_name = (
        f"forecast_grader_eval_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )

    print(f"📝 Creating eval configuration...")
    print(f"📋 Eval name: {eval_name}")
    print(f"📋 Number of graders: {len(grader_config['graders'])}")

    # Implement actual OpenAI Evals upload
    try:
        print(f"🚀 Creating evaluation to OpenAI...")

        # Create the evaluation using the correct OpenAI Evals API structure
        eval_response = client.evals.create(
            name=eval_name,
            data_source_config={
                "type": "custom",
                "include_sample_schema": True,
                "item_schema": {
                    "type": "object",
                    "properties": {
                        "messages": {"type": "array"},
                        "metadata": {"type": "object"},
                        "title": {"type": "string"},
                        "type": {"type": "string"},
                        "actual_answer": {"type": "string"},
                        "forecast_reason": {"type": "string"},
                        "extra_details": {"type": "object"},
                        "question": {"type": "object"},
                        "scaling": {"type": "object"},
                        "community_forecast": {"type": "object"},
                    },
                    "required": ["messages", "metadata"],
                },
            },
            testing_criteria=[
                # Python grader
                {
                    "type": "python",
                    "name": "python_grader",
                    "source": grader_config["graders"]["python_grader"]["source"],
                },
                # Reasoning grader (score_model)
                {
                    "type": "score_model",
                    "name": "reasoning_grader",
                    "model": model,
                    "input": [
                        {
                            "type": "message",
                            "role": "user",
                            "content": {
                                "type": "input_text",
                                "text": "You are a strict reasoning quality evaluator. Score ONLY the soundness of logical reasoning (0.0-1.0). Do NOT evaluate forecast accuracy or external knowledge.\n\n**PRIMARY FOCUS: Clear Reasoning Path from World Knowledge to Forecast Numbers**\n\nYour main task is to evaluate whether there is a clear, logical path from the world knowledge/facts presented to the specific numbers in the final forecast. The more violations or errors in this reasoning chain, the lower the score should be.\n\n**SCORING RANGES:**\n\n**0.9-1.00: PERFECT REASONING**\n- Every single number in the forecast has explicit, step-by-step derivation from the evidence\n- Perfect logical chain: world knowledge → analysis → quantitative reasoning → specific forecast numbers\n\n**0.7-0.89: GOOD REASONING**\n- Most numbers have clear derivation from evidence\n- Minor gaps or assumptions in the reasoning chain\n- Generally logical progression from facts to forecast\n\n**0.5-0.69: FAIR REASONING**\n- Some numbers have clear derivation, others are less clear\n- Moderate gaps or questionable assumptions\n- Partial logical progression\n\n**0.3-0.49: POOR REASONING**\n- Many numbers lack clear derivation from evidence\n- Significant gaps or illogical assumptions\n- Weak connection between facts and forecast\n\n**0.0-0.29: VERY POOR REASONING**\n- Numbers appear arbitrary or completely disconnected from evidence\n- Major logical errors or contradictions\n- No clear path from knowledge to forecast\n\n**OUTPUT:**\nProvide ONLY a single number between 0.0 and 1.0 representing the quality of the reasoning.\n\nQuestion: {{item.title}}\nType: {{item.type}}\nForecast Reason: {{item.forecast_reason}}\nMessages: {{item.messages}}",
                            },
                        }
                    ],
                },
                # Research steps grader (score_model)
                {
                    "type": "score_model",
                    "name": "research_steps_grader",
                    "model": model,
                    "input": [
                        {
                            "type": "message",
                            "role": "user",
                            "content": {
                                "type": "input_text",
                                "text": "You are a research quality evaluator. Score ONLY the quality of proposed next research steps (0.0-1.0). Do NOT evaluate forecast accuracy or external knowledge.\n\n**PRIMARY FOCUS: Quality of Next Research Steps**\n\nYour main task is to evaluate whether the proposed next research steps would meaningfully improve the forecast accuracy. The more actionable, specific, and relevant the research directions, the higher the score should be.\n\n**SCORING RANGES:**\n\n**0.9-1.00: EXCELLENT RESEARCH STEPS**\n- Highly specific, actionable research directions that directly address key uncertainties\n- Clear connection between proposed research and forecast improvement\n- Realistic and feasible research approaches\n\n**0.7-0.89: GOOD RESEARCH STEPS**\n- Generally specific and actionable research directions\n- Good connection to forecast improvement\n- Mostly realistic approaches\n\n**0.5-0.69: FAIR RESEARCH STEPS**\n- Some specific and actionable directions\n- Moderate connection to forecast improvement\n- Some realistic approaches\n\n**0.3-0.49: POOR RESEARCH STEPS**\n- Vague or less actionable directions\n- Weak connection to forecast improvement\n- Limited realistic approaches\n\n**0.0-0.29: VERY POOR RESEARCH STEPS**\n- Very vague or non-actionable directions\n- No clear connection to forecast improvement\n- Unrealistic or irrelevant approaches\n\n**OUTPUT:**\nProvide ONLY a single number between 0.0 and 1.0 representing the quality of the proposed research steps.\n\nQuestion: {{item.title}}\nType: {{item.type}}\nForecast Reason: {{item.forecast_reason}}\nMessages: {{item.messages}}",
                            },
                        }
                    ],
                },
            ],
        )

        print(f"check Successfully created evaluation: {eval_response.id}")
        print(f"📋 Evaluation name: {eval_response.name}")
        print(
            f"📊 Status: {eval_response.status if hasattr(eval_response, 'status') else 'created'}"
        )
        print(f"🔗 View at: https://platform.openai.com/evals/{eval_response.id}")

        # Store the eval ID for potential monitoring
        eval_id = eval_response.id

        # Create evaluation run with the actual data
        print(f"🚀 Creating evaluation run with {len(samples)} samples...")
        run_response = client.evals.runs.create(
            eval_id,
            name=f"run_{eval_name}",
            data_source={
                "type": "completions",
                "input_messages": {
                    "type": "item_reference",
                    "item_reference": "item.messages",
                },
                "model": model,
                "source": {
                    "type": "file_content",
                    "content": [{"item": sample} for sample in samples],
                },
            },
        )

        print(f"check Successfully created evaluation run: {run_response.id}")
        print(f"📋 Run name: {run_response.name}")
        print(
            f"📊 Run status: {run_response.status if hasattr(run_response, 'status') else 'created'}"
        )
        print(
            f"🔗 View run at: https://platform.openai.com/evals/{eval_id}/runs/{run_response.id}"
        )

        # Show evaluation details
        print(f"📋 Evaluation Details:")
        print(f"  - ID: {eval_id}")
        print(f"  - Name: {eval_response.name}")
        print(f"  - Data Source: {eval_response.data_source_config.type}")
        print(f"  - Testing Criteria: {len(eval_response.testing_criteria)}")

        # Show what was uploaded
        print(f"📊 Upload Summary:")
        print(f"  - Samples: {len(samples)}")
        print(f"  - Graders: {len(grader_config['graders'])}")
        if samples:
            sample = samples[0]
            print(f"  - Sample keys: {list(sample.keys())}")
            if "messages" in sample:
                print(f"  - Messages count: {len(sample['messages'])}")

        print(f"check Evaluation uploaded successfully!")
        print(f"📋 Eval ID: {eval_id}")
        print(
            f"📋 Ready for runs with {len(samples)} samples and {len(grader_config['graders'])} graders"
        )

        # Monitor the evaluation run status until completion
        print(f"\n🔍 Monitoring evaluation run status until completion...")
        run_id = run_response.id
        import time

        while True:
            try:
                # Retrieve the current run status
                run_status = client.evals.runs.retrieve(eval_id=eval_id, run_id=run_id)
                status = (
                    run_status.status if hasattr(run_status, "status") else "unknown"
                )

                print(f"📊 Current Run Status: {status}")

                if status in ["completed", "failed", "cancelled"]:
                    break
                elif status in ["queued", "in_progress", "running"]:
                    print(
                        f"⏳ Evaluation in progress... waiting 15 seconds before next check"
                    )
                    time.sleep(15)
                else:
                    print(f"⚠️  Unknown status: {status}. Waiting 15 seconds...")
                    time.sleep(15)

            except Exception as e:
                print(f"⚠️  Error checking run status: {e}. Retrying in 15 seconds...")
                time.sleep(15)

        # Print final results
        print(f"\n🎯 Evaluation Run Completed!")
        print(f"📊 Final Status: {status}")

        if status == "completed":
            try:
                # Retrieve and display the results using output_items.list
                print(f"\n📈 Retrieving evaluation results...")
                output_items = client.evals.runs.output_items.list(
                    eval_id=eval_id, run_id=run_id
                )

                print(f"\n🏆 EVALUATION RESULTS:")
                print(f"=" * 50)

                # Display output items
                print(
                    f"📊 Output Items Count: {len(output_items.data) if hasattr(output_items, 'data') else 'unknown'}"
                )

                if hasattr(output_items, "data") and output_items.data:
                    print(f"\n📋 Sample Results (showing first 3):")
                    for i, item in enumerate(output_items.data[:3]):
                        print(f"  Sample {i+1}:")
                        print(f"    - Item ID: {getattr(item, 'id', 'N/A')}")
                        print(f"    - Status: {getattr(item, 'status', 'N/A')}")
                        if hasattr(item, "results") and item.results:
                            print(f"    - Grader Results:")
                            for result in item.results:
                                grader_name = getattr(result, "name", "Unknown")
                                score = getattr(result, "score", "N/A")
                                passed = getattr(result, "passed", "N/A")
                                print(
                                    f"      * {grader_name}: {score} (passed: {passed})"
                                )
                        if hasattr(item, "sample") and item.sample:
                            sample = item.sample
                            if hasattr(sample, "output") and sample.output:
                                output_content = (
                                    sample.output[0].content
                                    if sample.output
                                    else "No output"
                                )
                                print(f"    - Model Output: {output_content[:100]}...")

                print(f"=" * 50)

            except Exception as e:
                print(f"⚠️  Could not retrieve detailed results: {e}")
                print(
                    f"🔗 View results manually at: https://platform.openai.com/evals/{eval_id}/runs/{run_id}"
                )
        else:
            print(f"ex Evaluation failed with status: {status}")
            print(
                f"🔗 Check details at: https://platform.openai.com/evals/{eval_id}/runs/{run_id}"
            )

        # Show testing criteria details
        print(f"\n📋 Testing Criteria Details:")
        try:
            eval_status = client.evals.retrieve(eval_id)
            for i, criteria in enumerate(eval_status.testing_criteria):
                print(f"  {i+1}. {criteria.name} ({criteria.type})")
        except Exception as e:
            print(f"⚠️  Could not retrieve testing criteria: {e}")

    except Exception as e:
        print(f"ex Error uploading to OpenAI Evals: {e}")
        print(f"📋 Would upload eval: {eval_name}")
        print(
            f"📋 With {len(samples)} samples and {len(grader_config['graders'])} graders"
        )

        # Show detailed error information
        import traceback

        print(f"🔍 Error details: {traceback.format_exc()}")

    print(f"\ncheck OpenAI Evals upload complete!")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
