"""
Validation hooks for path and submission enforcement.

These hooks ensure:
- File operations stay within allowed directories
- Forecasts are submitted via the proper tool (not direct file writes)
"""

from pathlib import Path
from typing import Any, Dict, Optional

from claude_agent_sdk import HookContext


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
