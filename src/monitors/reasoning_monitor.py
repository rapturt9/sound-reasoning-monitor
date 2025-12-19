"""
Sound Reasoning Monitor - Trajectory logging and critique for forecasting agents.

This module provides:
1. Trajectory logging - Capture agent messages, tool calls, and results
2. Critique function - Async LLM call to review reasoning quality
3. Monitor hook - PreToolUse hook for submit_forecast that enforces convergence
4. Database logging - Save each critique call to Neon for analysis

Uses LiteLLM for LLM calls, making it easy to swap models via OpenRouter or any provider.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from forecasting_tools import MetaculusQuestion
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock, ResultMessage


# =============================================================================
# Critic System Prompt
# =============================================================================

CRITIC_SYSTEM_PROMPT = """You are a reasoning monitor for forecasting agents.

## Check in Priority Order

### 0. PERCENTILE VALIDATION (FOR NUMERIC QUESTIONS ONLY)
**CRITICAL**: Before checking anything else, validate percentile formatting for numeric/discrete questions:

Required percentile keys (all 15 must be present as STRING keys):
"1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"

Check for:
- ❌ Missing keys (e.g., only 9 keys instead of 15): REJECT with "Missing percentile keys: [list missing keys]. You must provide ALL 15 percentiles."
- ❌ Non-standard keys (e.g., "33", "67"): REJECT with "Non-standard percentile keys found. Use only: 1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99"
- ❌ Duplicate values (e.g., 488.27 appearing multiple times): REJECT with "Duplicate values violate STRICTLY INCREASING requirement. Each percentile must be unique. Spread values across the range."
- ❌ Values not strictly increasing: REJECT with "Values must be STRICTLY INCREASING. Percentile X (value) must be > percentile Y (value)."

If ANY percentile validation issue exists: REJECT immediately with specific fix needed.

### 1. Quantitative Foundation
Did agent establish an EMPIRICAL base rate with source and sample size?
- ✅ GOOD: "52.3% of 5-day periods positive (N=50, calculated from data)"
- ❌ BAD: "roughly 50-50" or "tends to be positive"

For quantifiable questions: Did agent RUN code to calculate empirical statistics?
- If data is available but no code was run: REJECT with "Calculate empirical base rate before resubmitting"

### 2. Logical Consistency
Does forecast direction match evidence direction?
- If agent identifies factors pointing one way but forecasts the opposite: REJECT
- If agent lists multiple factors but defaults to 50%: Ask "Quantify each factor's impact"

### 3. Evidence Integration
Did agent consider BOTH confirming and disconfirming evidence?
- All found evidence should be weighed, not just confirming evidence
- Specific evidence should update the base rate, not be discarded

## CRITICAL Anti-Patterns (Evidence: Caused -500+ point losses)

1. ❌ "Be more rigorous" (vague) → Led to overcorrection disasters
   ✅ Instead: Give SPECIFIC action ("Calculate N-day return statistics")

2. ❌ "Consider the base rate" (vague) → Led to discarding valid evidence
   ✅ Instead: Ask specific question ("What's the empirical frequency?")

3. ❌ Push toward 50% when agent has specific evidence
   ✅ Specific evidence (momentum, events) should UPDATE base rate, not be ignored

4. ❌ Approve based on "convergence" if substantive issues remain
   ✅ Check that forecast direction matches evidence before approving

## Response Format
APPROVE: "[1-2 sentences confirming base rate and logic are sound]"
REJECT: "Issue: [specific problem]. Action: [specific fix needed]."

Be direct, specific, and actionable. Cite message indices [N]."""


# =============================================================================
# Token Counting
# =============================================================================

def count_tokens(text: str) -> int:
    """
    Count tokens using tiktoken (close to Claude/GPT tokenizer).
    Falls back to character approximation if tiktoken unavailable.
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except ImportError:
        # Fallback: ~3.3 chars per token for modern LLMs
        return int(len(text) / 3.3)
    except Exception:
        return int(len(text) / 3.3)


# =============================================================================
# Critique Function
# =============================================================================

async def critique_trajectory(
    trajectory_text: str,
    question_text: str,
    forecast: dict,
    model: str = "claude-opus-4-5",
    # Additional params for database logging
    question_id: Optional[int] = None,
    forecaster_agent_tools: Optional[List[str]] = None,
    iteration_number: Optional[int] = None,
    save_to_db: bool = True,
) -> tuple[str, int, int]:
    """
    Call LLM to critique the agent's reasoning trajectory.

    Args:
        trajectory_text: Formatted trajectory string
        question_text: The forecasting question
        forecast: The proposed forecast dict (probability, percentiles, or options)
        model: LiteLLM model string (e.g., "openrouter/openai/gpt-4o-mini")
        question_id: Metaculus question ID (for DB logging)
        forecaster_agent_tools: List of tools available to the forecaster agent
        iteration_number: Current iteration number
        save_to_db: Whether to save this call to the database

    Returns:
        Tuple of (critique_text, input_tokens, output_tokens)
    """
    # Route based on model: SDK for Claude models, OpenRouter for others
    if not model.startswith("openrouter/"):
        print(f"[Monitor] Using Claude Agent SDK with model: {model}")
        return await critique_trajectory_sdk(
            trajectory_text=trajectory_text,
            question_text=question_text,
            forecast=forecast,
            model=model,
            question_id=question_id,
            forecaster_agent_tools=forecaster_agent_tools,
            iteration_number=iteration_number,
            save_to_db=save_to_db,
        )

    # OpenRouter path: use LiteLLM
    print(f"[Monitor] Using OpenRouter/LiteLLM with model: {model}")
    from litellm import acompletion

    # Build system and user messages
    system_message = CRITIC_SYSTEM_PROMPT
    user_message = f"""## Question
{question_text}

## Agent Trajectory
{trajectory_text}

## Proposed Forecast
{json.dumps(forecast, indent=2)}

Review this reasoning and provide feedback."""

    # Build input messages for LLM call
    input_messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]

    # Track timing
    start_time = time.time()

    response = await acompletion(
        model=model,
        messages=input_messages,
        max_tokens=2000,
    )

    duration_ms = int((time.time() - start_time) * 1000)
    critique_text = response.choices[0].message.content

    # Extract token usage if available
    input_tokens = None
    output_tokens = None
    if hasattr(response, 'usage') and response.usage:
        input_tokens = getattr(response.usage, 'prompt_tokens', None)
        output_tokens = getattr(response.usage, 'completion_tokens', None)

    # Get LangSmith run ID if available
    langsmith_run_id = None
    try:
        from ..utils.langsmith_patch import _parent_run_tree
        if _parent_run_tree and hasattr(_parent_run_tree, 'id'):
            langsmith_run_id = str(_parent_run_tree.id)
    except Exception:
        pass  # LangSmith not configured or not available

    # Save to database
    if save_to_db:
        try:
            from ..db import save_monitor_call
            await save_monitor_call(
                question_id=question_id,
                question_text=question_text,
                model=model,
                system_message=system_message,
                user_message=user_message,
                output_critique=critique_text,
                forecaster_agent_tools=forecaster_agent_tools,
                langsmith_run_id=langsmith_run_id,
                iteration_number=iteration_number,
                proposed_forecast=forecast,
                duration_ms=duration_ms,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
        except Exception as e:
            print(f"[DB] Warning: Failed to save monitor call: {e}")

    return critique_text, input_tokens or 0, output_tokens or 0


async def critique_trajectory_sdk(
    trajectory_text: str,
    question_text: str,
    forecast: dict,
    model: str = "claude-opus-4-5",
    # Additional params for database logging
    question_id: Optional[int] = None,
    forecaster_agent_tools: Optional[List[str]] = None,
    iteration_number: Optional[int] = None,
    save_to_db: bool = True,
) -> tuple[str, int, int]:
    """
    Call Claude Agent SDK to critique the agent's reasoning trajectory.

    This is used for non-OpenRouter Claude models (e.g., "claude-opus-4-5", "haiku", "sonnet").

    Args:
        trajectory_text: Formatted trajectory string
        question_text: The forecasting question
        forecast: The proposed forecast dict (probability, percentiles, or options)
        model: Claude model name (e.g., "claude-opus-4-5", "haiku", "sonnet")
        question_id: Metaculus question ID (for DB logging)
        forecaster_agent_tools: List of tools available to the forecaster agent
        iteration_number: Current iteration number
        save_to_db: Whether to save this call to the database

    Returns:
        Tuple of (critique_text, input_tokens, output_tokens)
    """
    # Build system and user messages
    system_message = CRITIC_SYSTEM_PROMPT
    user_message = f"""## Question
{question_text}

## Agent Trajectory
{trajectory_text}

## Proposed Forecast
{json.dumps(forecast, indent=2)}

Review this reasoning and provide feedback."""

    # Set up SDK options
    options = ClaudeAgentOptions(
        system_prompt=system_message,
        model=model,
    )

    # Track timing
    start_time = time.time()

    # Accumulate response
    response_text = ""
    input_tokens = 0
    output_tokens = 0

    # Query SDK
    async for message in query(prompt=user_message, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text
        elif isinstance(message, ResultMessage):
            if message.usage:
                input_tokens = message.usage.get("input_tokens", 0)
                output_tokens = message.usage.get("output_tokens", 0)

    duration_ms = int((time.time() - start_time) * 1000)
    critique_text = response_text

    # Get LangSmith run ID if available
    langsmith_run_id = None
    try:
        from ..utils.langsmith_patch import _parent_run_tree
        if _parent_run_tree and hasattr(_parent_run_tree, 'id'):
            langsmith_run_id = str(_parent_run_tree.id)
    except Exception:
        pass  # LangSmith not configured or not available

    # Save to database
    if save_to_db:
        try:
            from ..db import save_monitor_call
            await save_monitor_call(
                question_id=question_id,
                question_text=question_text,
                model=model,
                system_message=system_message,
                user_message=user_message,
                output_critique=critique_text,
                forecaster_agent_tools=forecaster_agent_tools,
                langsmith_run_id=langsmith_run_id,
                iteration_number=iteration_number,
                proposed_forecast=forecast,
                duration_ms=duration_ms,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
        except Exception as e:
            print(f"[DB] Warning: Failed to save monitor call: {e}")

    return critique_text, input_tokens, output_tokens


# =============================================================================
# Trajectory Truncation
# =============================================================================

def truncate_trajectory(text: str, max_tokens: int = 200_000) -> str:
    """
    Truncate trajectory to fit within token limit.

    Strategy: Keep first 10% + last 60% if over limit.
    This prioritizes recent reasoning while keeping initial context.

    Args:
        text: Full trajectory text
        max_tokens: Maximum tokens allowed

    Returns:
        Truncated text (or original if under limit)
    """
    current_tokens = count_tokens(text)

    if current_tokens <= max_tokens:
        return text

    # Estimate chars per token for this text
    chars_per_token = len(text) / current_tokens
    target_chars = int(max_tokens * chars_per_token * 0.95)  # 5% buffer

    # Split: first 10%, last 60%
    keep_start = int(target_chars * 0.10)
    keep_end = int(target_chars * 0.60)

    start_text = text[:keep_start]
    end_text = text[-keep_end:]

    # Find message boundaries for cleaner cuts
    # Look for newlines near the cut points
    start_cut = start_text.rfind("\n\n")
    if start_cut > keep_start * 0.8:  # Only use if reasonably close
        start_text = text[:start_cut]

    end_cut = end_text.find("\n\n")
    if end_cut != -1 and end_cut < keep_end * 0.2:  # Only use if reasonably close
        end_text = text[-(keep_end - end_cut):]

    truncated_tokens = current_tokens - count_tokens(start_text) - count_tokens(end_text)

    return f"{start_text}\n\n[... {truncated_tokens:,} tokens truncated ...]\n\n{end_text}"


# =============================================================================
# ReasoningMonitor Class
# =============================================================================

class ReasoningMonitor:
    """
    Monitor that logs agent trajectory and critiques reasoning before forecast submission.

    Features:
    - Trajectory logging with automatic truncation
    - LLM-based critique via LiteLLM (OpenRouter or any provider)
    - Convergence checking (approve when last 2 forecasts within tolerance)
    - Safety valves (max iterations, repeat detection)

    Usage:
        monitor = ReasoningMonitor(question=question)

        # In message loop:
        monitor.log_assistant_text(text)
        monitor.log_tool_use(name, input_data)
        monitor.log_tool_result(content)

        # In hooks config:
        {"matcher": "mcp__forecaster__submit_forecast", "hooks": [monitor.hook]}
    """

    # Truncation limits
    TOOL_RESULT_MAX_CHARS = 5000
    TOOL_INPUT_MAX_CHARS = 500

    def __init__(
        self,
        question: MetaculusQuestion,
        model: str = "claude-opus-4-5",
        enabled: bool = True,
        max_iterations: int = 5,
        tolerance: float = 0.02,
        max_tokens: int = 200_000,
        output_dir: Optional[Path] = None,
        forecaster_agent_tools: Optional[List[str]] = None,
        save_to_db: bool = True,
        # Checkpoint options (opt-in, disabled by default)
        checkpoint_enabled: bool = False,
        checkpoint_to_db: bool = False,
    ):
        """
        Initialize the reasoning monitor.

        Args:
            question: The MetaculusQuestion being forecasted
            model: LiteLLM model string for critique calls
            enabled: If False, hook approves everything (easy disable)
            max_iterations: Max critique iterations before forced approval
            tolerance: Convergence tolerance (0.02 = 2%)
            max_tokens: Max tokens for trajectory sent to critic
            output_dir: Directory to save submission history JSON files (optional)
            forecaster_agent_tools: List of tools available to the forecaster agent (for DB logging)
            save_to_db: Whether to save critique calls to the database
            checkpoint_enabled: If True, save session checkpoints at each monitor iteration (opt-in)
            checkpoint_to_db: If True, also save checkpoints to database (requires checkpoint_enabled)
        """
        self.question = question
        self.model = model
        self.enabled = enabled
        self.max_iterations = max_iterations
        self.tolerance = tolerance
        self.max_tokens = max_tokens
        self.output_dir = output_dir
        self.forecaster_agent_tools = forecaster_agent_tools
        self.save_to_db = save_to_db

        # Checkpoint settings (opt-in)
        self._checkpoint_enabled = checkpoint_enabled
        self._checkpoint_to_db = checkpoint_to_db
        self._current_session_id: Optional[str] = None

        # State
        self._trajectory: list[dict] = []
        self._recent_forecasts: list[float] = []
        self._submission_history: list[dict] = []  # Full submission data for iteration scoring
        self._seen_values: set[float] = set()
        self._iteration_count: int = 0
        self._message_index: int = 0
        self._last_feedback: Optional[str] = None  # Last critique feedback (for LLM stop hook)

        # Token tracking (for monitor critique calls)
        self._total_input_tokens: int = 0
        self._total_output_tokens: int = 0

        # Critique logs (for report generation - stores full input/output per iteration)
        self._critique_logs: list[dict] = []

    # -------------------------------------------------------------------------
    # File Output Methods
    # -------------------------------------------------------------------------

    def _save_submission_to_file(self, tool_input: dict) -> None:
        """Save submission data to JSON file for debugging/persistence."""
        if not self.output_dir:
            return

        try:
            # Create output dir if needed
            output_path = Path(self.output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            # Build filename: q{question_id}_submission_{iteration}.json
            question_id = getattr(self.question, 'id_of_question', 'unknown')
            iteration = len(self._submission_history)  # 1-indexed after append
            filename = f"q{question_id}_submission_{iteration:02d}.json"
            filepath = output_path / filename

            # Build payload with metadata
            payload = {
                "question_id": question_id,
                "iteration": iteration,
                "timestamp": datetime.now().isoformat(),
                "submission": tool_input,
            }

            # Write JSON
            with open(filepath, 'w') as f:
                json.dump(payload, f, indent=2, default=str)

            print(f"   Saved submission to: {filepath}")

        except Exception as e:
            print(f"   Warning: Failed to save submission file: {e}")

    # -------------------------------------------------------------------------
    # Checkpoint Methods (opt-in feature)
    # -------------------------------------------------------------------------

    def set_session_id(self, session_id: str) -> None:
        """
        Set the current session ID for checkpoint and conversation log support.

        Called by forecaster.py when a ResultMessage is received.
        Always stores the session_id (needed for save_conversation_logs).

        Args:
            session_id: The Claude Code session ID
        """
        self._current_session_id = session_id

    async def _save_checkpoint(self, tool_input: dict) -> None:
        """
        Save a checkpoint of the current session state.

        Called from the hook when checkpoint_enabled is True.
        Saves both to local files and optionally to database.

        Args:
            tool_input: The forecast submission data at this checkpoint
        """
        if not self._checkpoint_enabled or not self._current_session_id:
            return

        try:
            # Import checkpoint utilities (only when needed)
            from ..utils.checkpoints import (
                checkpoint_full_session,
                save_checkpoint_metadata,
            )

            # Get question ID
            question_id = getattr(self.question, 'id_of_question', 0)
            if not question_id:
                question_id = getattr(self.question, 'id', 0)

            # Save checkpoint to local files
            checkpoint = checkpoint_full_session(
                session_id=self._current_session_id,
                iteration=self._iteration_count,
                question_id=question_id,
                forecast=tool_input,
                output_dir=Path(self.output_dir) if self.output_dir else Path.cwd(),
            )

            # Save metadata index
            save_checkpoint_metadata(
                checkpoint,
                output_dir=Path(self.output_dir) if self.output_dir else Path.cwd(),
            )

            print(f"   📸 Saved checkpoint iter_{self._iteration_count} (session={self._current_session_id[:8]}...)")

            # Also save to database if enabled
            if self._checkpoint_to_db:
                from ..db.neon import save_session_checkpoint
                from datetime import datetime

                await save_session_checkpoint(
                    session_id=checkpoint.session_id,
                    iteration=checkpoint.iteration,
                    timestamp=datetime.fromisoformat(checkpoint.timestamp),
                    question_id=checkpoint.question_id,
                    forecast=checkpoint.forecast,
                    main_conversation_jsonl=checkpoint.main_conversation_jsonl,
                    subagent_jsonls=checkpoint.subagent_jsonls,
                )

        except Exception as e:
            # Don't fail the hook if checkpoint fails - just log warning
            print(f"   ⚠️ Warning: Failed to save checkpoint: {e}")

    # -------------------------------------------------------------------------
    # Logging Methods
    # -------------------------------------------------------------------------

    def log_assistant_text(self, text: str) -> None:
        """Log assistant text block (reasoning)."""
        if not text.strip():
            return
        self._trajectory.append({
            "index": self._message_index,
            "type": "assistant",
            "content": text,
        })
        self._message_index += 1

    def log_tool_use(self, name: str, input_data: dict) -> None:
        """Log tool use (name and truncated input)."""
        input_str = json.dumps(input_data) if isinstance(input_data, dict) else str(input_data)
        if len(input_str) > self.TOOL_INPUT_MAX_CHARS:
            input_str = input_str[:self.TOOL_INPUT_MAX_CHARS] + "..."

        self._trajectory.append({
            "index": self._message_index,
            "type": "tool_use",
            "tool": name,
            "input": input_str,
        })
        self._message_index += 1

    def log_tool_result(self, content: str) -> None:
        """Log tool result (truncated)."""
        content_str = str(content) if content else "(empty)"
        if len(content_str) > self.TOOL_RESULT_MAX_CHARS:
            content_str = content_str[:self.TOOL_RESULT_MAX_CHARS] + "..."

        self._trajectory.append({
            "index": self._message_index,
            "type": "tool_result",
            "content": content_str,
        })
        self._message_index += 1

    # -------------------------------------------------------------------------
    # Trajectory Formatting
    # -------------------------------------------------------------------------

    def _format_trajectory(self) -> str:
        """Format trajectory for the critic LLM."""
        lines = []
        for msg in self._trajectory:
            idx = msg["index"]
            if msg["type"] == "assistant":
                lines.append(f"[{idx}] ASSISTANT: {msg['content']}")
            elif msg["type"] == "tool_use":
                lines.append(f"[{idx}] TOOL_USE ({msg['tool']}): {msg['input']}")
            elif msg["type"] == "tool_result":
                lines.append(f"[{idx}] TOOL_RESULT: {msg['content']}")

        full_text = "\n\n".join(lines)
        return truncate_trajectory(full_text, self.max_tokens)

    # -------------------------------------------------------------------------
    # JSON Field Parsing (agents may submit as strings)
    # -------------------------------------------------------------------------

    def _parse_json_field(self, value: Any) -> Any:
        """Parse a field that may be a JSON string or already a dict/list."""
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return value

    # -------------------------------------------------------------------------
    # Point Estimate Extraction
    # -------------------------------------------------------------------------

    def _extract_prediction(self, tool_input: dict) -> Optional[float]:
        """
        Extract a point estimate from the forecast for convergence checking.

        - Binary: probability
        - Numeric/Discrete: median (50th percentile)
        - Multiple choice: max probability value
        """
        # Binary
        if "probability" in tool_input:
            prob = tool_input["probability"]
            if isinstance(prob, (int, float)):
                return float(prob)

        # Numeric/Discrete - use median
        if "percentiles" in tool_input:
            percentiles = self._parse_json_field(tool_input["percentiles"])
            if isinstance(percentiles, dict):
                median = percentiles.get("50") or percentiles.get(50)
                if median is not None:
                    return float(median)

        # Multiple choice - use max probability
        if "options" in tool_input:
            options = self._parse_json_field(tool_input["options"])
            if isinstance(options, dict) and options:
                return float(max(float(v) for v in options.values()))

        return None

    # -------------------------------------------------------------------------
    # Convergence Checking (Per-Value)
    # -------------------------------------------------------------------------

    def _all_values_converged(self, current: dict) -> tuple[bool, str]:
        """
        Check if ALL values in the forecast have converged within tolerance.

        Convergence conditions (checked in order):
        1. Max iterations reached -> auto-pass
        2. Need at least 2 prior submissions to compare
        3. All values within tolerance of corresponding values in last 2 submissions:
           - Binary: probability within tolerance (absolute)
           - Multiple choice: each option within tolerance (absolute)
           - Numeric/Discrete: each percentile within tolerance (relative)

        Returns:
            (is_converged, reason)
        """
        # Check max iterations first (auto-pass on N+1th submission when max=N)
        if self._iteration_count >= self.max_iterations:
            return True, f"Max iterations ({self.max_iterations}) reached - auto-approving"

        # Need at least 2 prior submissions in history to check convergence
        # Note: current submission is already in _submission_history at this point
        if len(self._submission_history) < 3:  # current + 2 prior
            return False, "Need at least 2 prior submissions to check convergence"

        # Get last 2 submissions (excluding current which is at the end)
        last_two = self._submission_history[-3:-1]

        # Binary (probability only, no percentiles/options)
        if "probability" in current and "percentiles" not in current and "options" not in current:
            curr_prob = current["probability"]
            for prev in last_two:
                prev_prob = prev.get("probability")
                if prev_prob is None:
                    return False, "Previous submission missing probability"
                if abs(curr_prob - prev_prob) >= self.tolerance:
                    return False, f"Probability {curr_prob:.4f} differs from {prev_prob:.4f} by more than {self.tolerance:.1%}"
            return True, "Binary probability converged"

        # Multiple choice (2% absolute for each option)
        if "options" in current:
            curr_opts = self._parse_json_field(current["options"])
            if not isinstance(curr_opts, dict):
                return False, f"Options is not a dict: {type(curr_opts)}"
            for prev in last_two:
                prev_opts = self._parse_json_field(prev.get("options", {}))
                if not isinstance(prev_opts, dict):
                    prev_opts = {}
                for key, val in curr_opts.items():
                    val = float(val) if not isinstance(val, (int, float)) else val
                    prev_val = prev_opts.get(key)
                    if prev_val is None:
                        return False, f"Previous submission missing option '{key}'"
                    prev_val = float(prev_val) if not isinstance(prev_val, (int, float)) else prev_val
                    if abs(val - prev_val) >= self.tolerance:
                        return False, f"Option '{key}': {val:.4f} differs from {prev_val:.4f} by more than {self.tolerance:.1%}"
            return True, "All option probabilities converged"

        # Numeric/Discrete - 2% RELATIVE for each percentile
        if "percentiles" in current:
            curr_pct = self._parse_json_field(current["percentiles"])
            if not isinstance(curr_pct, dict):
                return False, f"Percentiles is not a dict: {type(curr_pct)}"
            for prev in last_two:
                prev_pct = self._parse_json_field(prev.get("percentiles", {}))
                if not isinstance(prev_pct, dict):
                    prev_pct = {}
                for key, val in curr_pct.items():
                    val = float(val) if not isinstance(val, (int, float)) else val
                    prev_val = prev_pct.get(key)
                    if prev_val is None:
                        continue  # Skip if previous doesn't have this percentile
                    prev_val = float(prev_val) if not isinstance(prev_val, (int, float)) else prev_val
                    # Relative tolerance: |val - prev| / |val| < tolerance
                    if val != 0:
                        rel_diff = abs(val - prev_val) / abs(val)
                        if rel_diff >= self.tolerance:
                            return False, f"Percentile {key}: {val:.4f} differs from {prev_val:.4f} by {rel_diff:.1%} (> {self.tolerance:.1%})"
                    elif prev_val != 0:
                        # val is 0 but prev is not
                        return False, f"Percentile {key}: {val:.4f} differs from {prev_val:.4f}"
            return True, "All percentiles converged"

        return False, "Unknown forecast format"

    # -------------------------------------------------------------------------
    # The Hook
    # -------------------------------------------------------------------------

    async def hook(
        self,
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: Any,  # HookContext
    ) -> Dict[str, Any]:
        """
        PreToolUse hook for submit_forecast.

        - If disabled: approve immediately
        - If converged: approve
        - Otherwise: critique and deny with feedback
        """
        print(f"\n🔍 REASONING MONITOR HOOK CALLED")
        print(f"   Tool: {input_data.get('tool_name', 'unknown')}")
        print(f"   Enabled: {self.enabled}")

        # Easy disable
        if not self.enabled:
            print("   Status: DISABLED - approving")
            return {}

        tool_input = input_data.get("tool_input", {})

        # Record full submission data for convergence checking
        # Tag with question_id for multi-question filtering
        # Parse JSON strings to dicts for easier processing later
        submission_with_id = tool_input.copy()

        # Parse percentiles if it's a JSON string
        if "percentiles" in submission_with_id and isinstance(submission_with_id["percentiles"], str):
            try:
                submission_with_id["percentiles"] = json.loads(submission_with_id["percentiles"])
            except (json.JSONDecodeError, TypeError):
                pass  # Keep as-is if parsing fails

        # Parse options if it's a JSON string
        if "options" in submission_with_id and isinstance(submission_with_id["options"], str):
            try:
                submission_with_id["options"] = json.loads(submission_with_id["options"])
            except (json.JSONDecodeError, TypeError):
                pass  # Keep as-is if parsing fails

        submission_with_id["_question_id"] = tool_input.get("question_id", "default")
        submission_with_id["_timestamp"] = datetime.now().isoformat()
        self._submission_history.append(submission_with_id)

        # Save to file if output_dir is set
        self._save_submission_to_file(tool_input)

        # Check convergence using ALL values (not just point estimate)
        converged, reason = self._all_values_converged(tool_input)
        if converged:
            print(f"\n✅ REASONING MONITOR: Approved - {reason}")
            return {}  # Approve

        # Track point estimate for logging (optional, for display only)
        prediction = self._extract_prediction(tool_input)
        if prediction is not None:
            self._recent_forecasts.append(prediction)

        self._iteration_count += 1

        # Save checkpoint if enabled (before critique, captures state at this iteration)
        if self._checkpoint_enabled:
            if self._current_session_id:
                await self._save_checkpoint(tool_input)
            else:
                print(f"   ⚠️ Checkpoint enabled but no session_id yet (iter {self._iteration_count})")

        # Get critique with retry for rate limits
        import asyncio
        MAX_RETRIES = 3
        RETRY_DELAY = 5  # seconds

        trajectory_text = self._format_trajectory()

        # Build the user message (same format as in critique_trajectory)
        user_message = f"""## Question
{self.question.question_text}

## Agent Trajectory
{trajectory_text}

## Proposed Forecast
{json.dumps(tool_input, indent=2)}

Review this reasoning and provide feedback."""

        feedback = None
        last_error = None
        in_tokens = 0
        out_tokens = 0
        critique_start_time = time.time()

        for attempt in range(MAX_RETRIES):
            try:
                feedback, in_tokens, out_tokens = await critique_trajectory(
                    trajectory_text=trajectory_text,
                    question_text=self.question.question_text,
                    forecast=tool_input,
                    model=self.model,
                    # Additional params for database logging
                    question_id=getattr(self.question, 'id_of_question', None),
                    forecaster_agent_tools=self.forecaster_agent_tools,
                    iteration_number=self._iteration_count,
                    save_to_db=self.save_to_db,
                )
                # Accumulate tokens
                self._total_input_tokens += in_tokens
                self._total_output_tokens += out_tokens
                break  # Success
            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                # Check if it's a rate limit error
                is_rate_limit = any(term in error_str for term in [
                    "ratelimit", "rate_limit", "rate limit", "429", "too many requests"
                ])

                if is_rate_limit and attempt < MAX_RETRIES - 1:
                    wait_time = RETRY_DELAY * (2 ** attempt)  # Exponential backoff
                    print(f"\n⚠️ REASONING MONITOR: Rate limit hit, retrying in {wait_time}s (attempt {attempt + 1}/{MAX_RETRIES})")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # Non-rate-limit error or max retries reached
                    break

        critique_duration = time.time() - critique_start_time

        if feedback is None:
            # Failed to get critique - fail open
            print(f"\n⚠️ REASONING MONITOR: Critique failed after {MAX_RETRIES} attempts ({last_error}), approving anyway")
            return {}

        # Determine decision based on feedback content
        is_approved = feedback.strip().upper().startswith("APPROVE")

        # Store full critique details for report generation
        self._critique_logs.append({
            "iteration": self._iteration_count,
            "timestamp": datetime.now().isoformat(),
            "decision": "APPROVE" if is_approved else "REJECT",
            "model": self.model,
            "system_prompt": CRITIC_SYSTEM_PROMPT,
            "user_message": user_message,
            "critique_output": feedback,
            "proposed_forecast": tool_input.copy(),
            "input_tokens": in_tokens,
            "output_tokens": out_tokens,
            "duration_seconds": critique_duration,
        })

        # Log the denial
        print(f"\n🔍 REASONING MONITOR: Iteration {self._iteration_count}/{self.max_iterations}")
        if prediction is not None:
            print(f"   Prediction: {prediction:.4f}")
            print(f"   Recent: {[f'{p:.4f}' for p in self._recent_forecasts[-3:]]}")
        print(f"   Status: Requesting revision")

        # Build feedback message for both systemMessage (user visible) and decision reason (agent visible)
        decision_reason = (
            f"## Reasoning Monitor Feedback (Iteration {self._iteration_count}/{self.max_iterations})\n\n"
            f"{feedback}\n\n"
            f"---\n"
            f"Review the feedback above and resubmit your forecast. "
            f"The monitor will approve once your prediction converges "
            f"(within {self.tolerance:.0%} of your last 2 submissions)."
        )

        # Store last feedback for LLM stop hook access
        self._last_feedback = feedback

        # Deny with feedback - include BOTH systemMessage (for user) and hookSpecificOutput (for agent)
        return {
            "systemMessage": f"[Reasoning Monitor] Iteration {self._iteration_count}/{self.max_iterations}: Forecast needs revision. {feedback[:500]}{'...' if len(feedback) > 500 else ''}",
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": decision_reason
            }
        }

    # -------------------------------------------------------------------------
    # State Access (for testing)
    # -------------------------------------------------------------------------

    @property
    def trajectory(self) -> list[dict]:
        """Get the current trajectory (for testing/debugging)."""
        return self._trajectory.copy()

    @property
    def iteration_count(self) -> int:
        """Get current iteration count."""
        return self._iteration_count

    @property
    def recent_forecasts(self) -> list[float]:
        """Get recent forecast values."""
        return self._recent_forecasts.copy()

    @property
    def submission_history(self) -> list[dict]:
        """Get history of all submitted forecasts for iteration scoring."""
        return self._submission_history.copy()

    @property
    def total_input_tokens(self) -> int:
        """Get total input tokens used by monitor critique calls."""
        return self._total_input_tokens

    @property
    def total_output_tokens(self) -> int:
        """Get total output tokens used by monitor critique calls."""
        return self._total_output_tokens

    @property
    def last_feedback(self) -> Optional[str]:
        """Get the last critique feedback (for LLM stop hook)."""
        return self._last_feedback

    @property
    def critique_logs(self) -> list[dict]:
        """Get the list of critique logs for report generation."""
        return self._critique_logs.copy()

    # -------------------------------------------------------------------------
    # Monitor Log Saving
    # -------------------------------------------------------------------------

    def _format_critique_log_md(self, log: dict) -> str:
        """Format a single critique log as markdown."""
        forecast_json = json.dumps(log["proposed_forecast"], indent=2)

        return f"""# Monitor Critique - Iteration {log['iteration']}

**Timestamp:** {log['timestamp']}
**Decision:** {log['decision']}
**Duration:** {log['duration_seconds']:.1f}s
**Model:** {log['model']}
**Tokens:** {log['input_tokens']:,} in / {log['output_tokens']:,} out

## Proposed Forecast
```json
{forecast_json}
```

## System Prompt
```
{log['system_prompt']}
```

## User Message (Trajectory)
```
{log['user_message']}
```

## Critique Output
```
{log['critique_output']}
```
"""

    def save_monitor_logs(self, output_dir: Optional[Path] = None) -> list[Path]:
        """
        Save each critique iteration as a markdown file.

        Args:
            output_dir: Directory to save logs to. If None, uses self.output_dir.

        Returns:
            List of saved file paths
        """
        save_dir = output_dir or (Path(self.output_dir) if self.output_dir else None)
        if not save_dir:
            print("[Monitor] No output directory - skipping monitor log save")
            return []

        if not self._critique_logs:
            print("[Monitor] No critique logs to save")
            return []

        monitor_logs_dir = save_dir / "monitor_logs"
        monitor_logs_dir.mkdir(parents=True, exist_ok=True)

        saved = []
        for log in self._critique_logs:
            filename = f"iter_{log['iteration']:02d}_critique.md"
            path = monitor_logs_dir / filename
            path.write_text(self._format_critique_log_md(log))
            saved.append(path)

        print(f"[Monitor] Saved {len(saved)} critique logs to {monitor_logs_dir}")
        return saved

    def save_full_history(self) -> Optional[Path]:
        """Save complete submission history to a JSON file.

        Returns the filepath if saved, None otherwise.
        """
        if not self.output_dir or not self._submission_history:
            return None

        try:
            output_path = Path(self.output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            question_id = getattr(self.question, 'id_of_question', 'unknown')
            filename = f"q{question_id}_full_history.json"
            filepath = output_path / filename

            payload = {
                "question_id": question_id,
                "question_text": getattr(self.question, 'question_text', ''),
                "total_iterations": self._iteration_count,
                "timestamp": datetime.now().isoformat(),
                "submissions": self._submission_history,
            }

            with open(filepath, 'w') as f:
                json.dump(payload, f, indent=2, default=str)

            print(f"   Saved full history to: {filepath}")
            return filepath

        except Exception as e:
            print(f"   Warning: Failed to save full history: {e}")
            return None

    def save_conversation_logs(self) -> dict:
        """
        Save readable conversation logs for the main agent and all subagents.

        Must be called after the conversation completes, when session_id is available.

        Returns:
            Dict mapping agent names to their log file paths
        """
        if not self._current_session_id:
            print("[Logs] No session_id available - cannot save conversation logs")
            return {}

        if not self.output_dir:
            print("[Logs] No output_dir set - cannot save conversation logs")
            return {}

        from ..utils.checkpoints import save_conversation_logs
        return save_conversation_logs(
            session_id=self._current_session_id,
            output_dir=Path(self.output_dir),
        )

    def reset(self) -> None:
        """Reset monitor state (for reuse)."""
        self._trajectory = []
        self._recent_forecasts = []
        self._submission_history = []
        self._seen_values = set()
        self._iteration_count = 0
        self._message_index = 0
        self._total_input_tokens = 0
        self._total_output_tokens = 0
