"""
Web date information hook for backtesting date cutoff enforcement.

Provides date context for WebSearch and WebFetch tool results.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from claude_agent_sdk import HookContext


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
