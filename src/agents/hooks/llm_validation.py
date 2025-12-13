"""
LLM-based stop validation hook.

Uses an LLM to check if the agent has adequately addressed reasoning monitor feedback
before allowing the agent to stop.
"""

import json
from typing import Any, Dict, Optional

from claude_agent_sdk import HookContext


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
