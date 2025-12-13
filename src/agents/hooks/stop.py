"""
Unified stop hook - prevents stopping before all forecasts are submitted.

This hook is question-count agnostic: works for 1 or N questions.
"""

from typing import Dict, Any, Optional
from forecasting_tools import MetaculusQuestion
from claude_agent_sdk import HookContext


def create_stop_hook(
    questions: Dict[str, MetaculusQuestion],
    submission_results: Dict[str, Dict[str, Any]],
    max_attempts: int = 3,
):
    """
    Create unified stop hook that prevents stopping before all questions have forecasts.

    This replaces both:
    - create_stop_without_forecast_hook (single question)
    - create_stop_without_forecast_hook_multi (multiple questions)

    Args:
        questions: Dict mapping question_id to question object
        submission_results: Dict that will be populated with submissions
        max_attempts: Maximum number of stop attempts before allowing stop

    Returns:
        Hook function
    """
    # Track stop attempts
    stop_attempts = {"count": 0}

    async def hook(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """
        Check if all questions have been forecasted before allowing stop.

        Returns:
            {"decision": "block" or omitted, "systemMessage": optional_message}
        """
        # Find missing forecasts
        missing = [qid for qid in questions.keys() if qid not in submission_results]

        if missing:
            stop_attempts["count"] += 1

            if stop_attempts["count"] >= max_attempts:
                # After max attempts, allow stop but warn
                print(f"⚠️ [Stop Hook] Max attempts ({max_attempts}) exceeded - allowing stop. Missing: {', '.join(missing)}")
                return {}  # Allow stop

            # Build helpful error message
            num_total = len(questions)
            num_submitted = len(submission_results)

            error_msg = f"""Cannot stop - forecasts incomplete ({num_submitted}/{num_total} submitted).

Missing forecasts for: {', '.join(missing)}

You MUST call submit_forecast for each question:
"""
            for qid in missing:
                q = questions[qid]
                qtype = q.__class__.__name__.replace("Question", "").lower()
                error_msg += f"\n- '{qid}': [{qtype}] {q.question_text[:60]}..."

            error_msg += f"\n\nAttempt {stop_attempts['count']}/{max_attempts}"

            return {
                "decision": "block",
                "systemMessage": error_msg
            }

        # All forecasts submitted - allow stop
        return {}  # Allow stop

    return hook
