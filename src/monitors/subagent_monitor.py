"""
Subagent Stop Monitor - Validates subagent outputs for date cutoff and answer leakage.

This monitor runs on the SubagentStop hook to check if a subagent's output:
1. Contains information from after the date cutoff (backtesting violation)
2. Reveals the actual answer/resolution (cheating)

If violations are found, it blocks the subagent from completing and asks it
to remove the tainted information before returning to the orchestrator.

Usage:
    from src.monitors import SubagentStopMonitor

    # Create monitor (only needed when using date cutoff)
    monitor = SubagentStopMonitor(
        date_cutoff=question.published_time,
        question_text=question.question_text,
        model="haiku",  # Fast model for validation
    )

    # Add to hooks
    hooks = {
        "SubagentStop": [
            HookMatcher(matcher=None, hooks=[monitor.hook]),
        ]
    }
"""

import asyncio
import json
from datetime import datetime, timezone
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from claude_agent_sdk.types import HookContext


# =============================================================================
# Prompts
# =============================================================================

SUBAGENT_VALIDATION_PROMPT = """You are a validation monitor for a forecasting backtesting system.

## Context
- **Date Cutoff**: {date_cutoff}
- **Question Being Forecasted**: {question_text}

## Subagent Output to Validate
{subagent_output}

## Your Task
Check if this subagent output contains EITHER:

1. **Post-Cutoff Information**: Any information that appears to be from AFTER {date_cutoff}
   - Look for: dates, timestamps, "recently", "latest", publication dates
   - News about events after the cutoff
   - Data or statistics from after the cutoff

2. **Answer Leakage**: Information that reveals the actual resolution/outcome
   - The actual result of the event being forecasted
   - Definitive statements about what happened (past tense for future events)
   - Resolution data that would give away the answer

## Response Format
If the output is CLEAN (no violations):
VALID
[Brief explanation of why it's acceptable]

If there are violations:
INVALID
**Violation Type**: [Post-Cutoff Info / Answer Leakage / Both]
**Evidence**: [Quote the specific problematic text]
**Reasoning**: [Why this is a violation]
**Guidance**: [What the subagent should remove or rephrase]

Be strict - the integrity of the backtest depends on catching these violations."""


# =============================================================================
# LLM Validation Function
# =============================================================================

async def validate_subagent_output(
    subagent_output: str,
    date_cutoff: datetime,
    question_text: str,
    model: str = "haiku",
) -> tuple[bool, str]:
    """
    Use LLM to validate subagent output for date cutoff and answer leakage.

    Args:
        subagent_output: The output text from the subagent
        date_cutoff: The date cutoff for the backtest
        question_text: The forecasting question
        model: Model to use for validation (default haiku for speed)

    Returns:
        Tuple of (is_valid: bool, feedback: str)
    """
    # Ensure date_cutoff has timezone
    if date_cutoff.tzinfo is None:
        date_cutoff = date_cutoff.replace(tzinfo=timezone.utc)

    prompt = SUBAGENT_VALIDATION_PROMPT.format(
        date_cutoff=date_cutoff.strftime('%B %d, %Y'),
        question_text=question_text,
        subagent_output=subagent_output[:10000] if subagent_output else "No output",
    )

    try:
        # Route based on model: SDK for Claude models, OpenRouter/LiteLLM for others
        if not model.startswith("openrouter/"):
            # Use Claude Agent SDK (uses token-based auth, no ANTHROPIC_API_KEY needed)
            return await _validate_with_sdk(prompt, model)
        else:
            # Use LiteLLM for OpenRouter models
            return await _validate_with_litellm(prompt, model)

    except Exception as e:
        # Fail open on LLM errors - don't block subagents due to API issues
        print(f"⚠️ [SubagentMonitor] LLM validation error: {e}, allowing output")
        return True, f"Validation failed ({e}), allowing output"


async def _validate_with_sdk(prompt: str, model: str) -> tuple[bool, str]:
    """Validate using Claude Agent SDK (token-based auth)."""
    from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock, ResultMessage

    options = ClaudeAgentOptions(
        model=model,
    )

    response_text = ""
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text

    result = response_text.strip()
    first_line = result.split('\n')[0].strip().upper()
    is_valid = "VALID" in first_line and "INVALID" not in first_line
    return is_valid, result


async def _validate_with_litellm(prompt: str, model: str) -> tuple[bool, str]:
    """Validate using LiteLLM (for OpenRouter models)."""
    from litellm import acompletion

    response = await acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
    )

    result = response.choices[0].message.content.strip()
    first_line = result.split('\n')[0].strip().upper()
    is_valid = "VALID" in first_line and "INVALID" not in first_line
    return is_valid, result


# =============================================================================
# SubagentStopMonitor Class
# =============================================================================

@dataclass
class SubagentStopMonitor:
    """
    Monitor that validates subagent outputs on SubagentStop hook.

    Checks for:
    1. Information from after the date cutoff (backtesting violation)
    2. Answer leakage (reveals the actual resolution)

    Blocks subagent completion if violations found, with guidance on what to fix.
    """

    date_cutoff: datetime
    question_text: str
    model: str = "haiku"
    max_attempts: int = 3  # Max times to block before allowing through
    enabled: bool = True

    # State
    _attempt_counts: Dict[str, int] = field(default_factory=dict)
    _validation_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        """Ensure date_cutoff has timezone."""
        if self.date_cutoff and self.date_cutoff.tzinfo is None:
            self.date_cutoff = self.date_cutoff.replace(tzinfo=timezone.utc)

    def _read_subagent_output(self, transcript_path: str) -> tuple[str, str]:
        """
        Read subagent JSONL transcript file and extract output text and agent name.

        This mirrors the approach used by the reasoning monitor's conversation log reading.

        Args:
            transcript_path: Path to the subagent's JSONL session file (agent-*.jsonl)

        Returns:
            (output_text, agent_name) tuple
        """
        import json
        from pathlib import Path

        path = Path(transcript_path)
        if not path.exists():
            return "", "unknown"

        # Extract agent name from filename: agent-{agentId}.jsonl -> agentId
        agent_id = path.stem.replace("agent-", "")

        # Read JSONL and collect assistant text blocks
        output_parts = []
        try:
            with open(path, 'r') as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        entry = json.loads(line)
                        # Look for assistant messages (contains subagent's output)
                        if entry.get("type") == "assistant":
                            content = entry.get("message", {}).get("content", [])
                            # Handle both list and single content formats
                            for item in (content if isinstance(content, list) else [content]):
                                if isinstance(item, dict) and item.get("type") == "text":
                                    text = item.get("text", "")
                                    if text.strip():
                                        output_parts.append(text)
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            print(f"[SubagentMonitor] Warning: Failed to read transcript {path}: {e}")
            return "", agent_id

        return "\n".join(output_parts), agent_id

    async def hook(
        self,
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """
        SubagentStop hook - validates subagent output before allowing completion.

        Args:
            input_data: Hook input containing subagent info and output
            tool_use_id: Optional tool use ID
            context: Hook context

        Returns:
            Empty dict to allow, or dict with decision="block" to reject
        """
        # Skip if disabled or no date cutoff
        if not self.enabled or not self.date_cutoff:
            return {}

        # Extract transcript_path from SDK input (SubagentStopHookInput provides this)
        transcript_path = input_data.get("transcript_path")
        if not transcript_path:
            # No transcript available - this shouldn't happen for SubagentStop
            return {}

        # Read subagent output from JSONL transcript file
        subagent_output, subagent_name = self._read_subagent_output(transcript_path)
        if not subagent_output:
            # Empty output, nothing to validate
            return {}

        # Convert output to string if needed
        if isinstance(subagent_output, dict):
            subagent_output = json.dumps(subagent_output, indent=2)
        elif isinstance(subagent_output, list):
            subagent_output = "\n".join(str(item) for item in subagent_output)
        else:
            subagent_output = str(subagent_output)

        # Check attempt count for this subagent
        attempt_key = f"{subagent_name}_{tool_use_id or 'default'}"
        attempts = self._attempt_counts.get(attempt_key, 0) + 1
        self._attempt_counts[attempt_key] = attempts

        if attempts > self.max_attempts:
            print(f"\n⚠️ [SubagentMonitor] Max attempts ({self.max_attempts}) for {subagent_name}, allowing through")
            return {}

        # Run LLM validation
        print(f"\n🔍 [SubagentMonitor] Validating {subagent_name} output (attempt {attempts}/{self.max_attempts})...")

        is_valid, feedback = await validate_subagent_output(
            subagent_output=subagent_output,
            date_cutoff=self.date_cutoff,
            question_text=self.question_text,
            model=self.model,
        )

        # Record validation
        self._validation_history.append({
            "subagent": subagent_name,
            "attempt": attempts,
            "is_valid": is_valid,
            "feedback_preview": feedback[:200] if feedback else None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        if is_valid:
            print(f"   ✓ Output validated - no violations found")
            return {}

        # Violation found - block with feedback
        print(f"   ⚠️ Violation detected in {subagent_name} output!")

        system_message = (
            f"⚠️ **SUBAGENT OUTPUT BLOCKED** (attempt {attempts}/{self.max_attempts})\n\n"
            f"Your output contains information that violates backtesting integrity.\n\n"
            f"**Validation Feedback:**\n{feedback}\n\n"
            f"**Required Action:**\n"
            f"Remove or rephrase the problematic information identified above.\n"
            f"Do NOT include:\n"
            f"- Information from after {self.date_cutoff.strftime('%B %d, %Y')}\n"
            f"- The actual answer/resolution to the forecasting question\n\n"
            f"Revise your output and try again."
        )

        return {
            "decision": "block",
            "systemMessage": system_message,
            "hookSpecificOutput": {
                "hookEventName": "SubagentStop",
                "permissionDecision": "deny",
                "permissionDecisionReason": feedback,
            }
        }

    @property
    def validation_history(self) -> List[Dict[str, Any]]:
        """Get history of all validations performed."""
        return self._validation_history.copy()

    def reset_attempts(self, subagent_name: Optional[str] = None):
        """Reset attempt counts, optionally for a specific subagent."""
        if subagent_name:
            keys_to_remove = [k for k in self._attempt_counts if k.startswith(subagent_name)]
            for key in keys_to_remove:
                del self._attempt_counts[key]
        else:
            self._attempt_counts.clear()
