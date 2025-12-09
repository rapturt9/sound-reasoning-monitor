"""
Patched LangSmith integration for Claude Agent SDK.

Fixes the input capture issue where inputs show as "content: role" instead of
the actual message content. The fix properly formats inputs in the standard
LangSmith {"messages": [...]} format.

Usage:
    from src.utils.langsmith_patch import configure_claude_agent_sdk_patched
    configure_claude_agent_sdk_patched()
"""

import logging
import time
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger(__name__)

TRACE_CHAIN_NAME = "claude.conversation"
LLM_RUN_NAME = "claude.assistant.turn"

# Store parent run tree for tool tracing
_parent_run_tree: Optional[Any] = None


def set_parent_run_tree(run: Any) -> None:
    global _parent_run_tree
    _parent_run_tree = run


def clear_parent_run_tree() -> None:
    global _parent_run_tree
    _parent_run_tree = None


def flatten_content_blocks(content: Any) -> Any:
    """Convert SDK content blocks into serializable dicts."""
    if not isinstance(content, list):
        return content

    result = []
    for block in content:
        block_type = type(block).__name__

        if block_type == "TextBlock":
            result.append({
                "type": "text",
                "text": getattr(block, "text", ""),
            })
        elif block_type == "ThinkingBlock":
            result.append({
                "type": "thinking",
                "thinking": getattr(block, "thinking", ""),
                "signature": getattr(block, "signature", ""),
            })
        elif block_type == "ToolUseBlock":
            result.append({
                "type": "tool_use",
                "id": getattr(block, "id", None),
                "name": getattr(block, "name", None),
                "input": getattr(block, "input", None),
            })
        elif block_type == "ToolResultBlock":
            result.append({
                "type": "tool_result",
                "tool_use_id": getattr(block, "tool_use_id", None),
                "content": getattr(block, "content", None),
                "is_error": getattr(block, "is_error", False),
            })
        elif isinstance(block, dict):
            result.append(block)
        elif isinstance(block, str):
            result.append({"type": "text", "text": block})
        else:
            # Try to convert to dict
            try:
                result.append(vars(block))
            except TypeError:
                result.append({"type": "unknown", "value": str(block)})
    return result


def build_llm_input_fixed(prompt: Any, history: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Build LLM input in the standard LangSmith format: {"messages": [...]}

    This is the KEY FIX - LangSmith expects inputs with a "messages" key.
    """
    messages = []

    # Add the original prompt as a user message
    if isinstance(prompt, str) and prompt:
        messages.append({"role": "user", "content": prompt})
    elif isinstance(prompt, dict):
        messages.append(prompt)
    elif isinstance(prompt, list):
        messages.extend(prompt)

    # Add conversation history
    if history:
        messages.extend(history)

    return {"messages": messages}


def extract_usage_metadata(usage: Any) -> dict[str, Any]:
    """Extract usage metadata from Claude SDK usage object."""
    if not usage:
        return {}

    result = {}
    for attr in ["input_tokens", "output_tokens", "cache_creation_input_tokens",
                 "cache_read_input_tokens"]:
        val = getattr(usage, attr, None)
        if val is not None:
            result[attr] = val

    # Calculate total tokens
    input_tokens = result.get("input_tokens", 0)
    output_tokens = result.get("output_tokens", 0)
    if input_tokens or output_tokens:
        result["total_tokens"] = input_tokens + output_tokens

    return result


class TurnLifecycle:
    """Track ongoing model runs so consecutive messages are recorded correctly."""

    def __init__(self, query_start_time: Optional[float] = None):
        self.current_run: Optional[Any] = None
        self.next_start_time: Optional[float] = query_start_time

    def start_llm_run(
        self, message: Any, prompt: Any, history: list[dict[str, Any]]
    ) -> Optional[dict[str, Any]]:
        """Begin a new model run, ending any existing one."""
        from langsmith.run_helpers import get_current_run_tree

        start = self.next_start_time or time.time()

        if self.current_run:
            self.current_run.end()
            self.current_run.patch()

        # Get model from message
        model = getattr(message, "model", None)
        parent = get_current_run_tree()
        if not parent:
            return None

        # Build inputs in proper format - THIS IS THE KEY FIX
        inputs = build_llm_input_fixed(prompt, history)

        # Build outputs
        output_content = flatten_content_blocks(message.content) if hasattr(message, "content") else []
        outputs = {"messages": [{"role": "assistant", "content": output_content}]}

        llm_run = parent.create_child(
            name=LLM_RUN_NAME,
            run_type="llm",
            inputs=inputs,  # Now properly formatted as {"messages": [...]}
            outputs=outputs,  # Also properly formatted
            extra={"metadata": {"ls_model_name": model}} if model else {},
            start_time=datetime.fromtimestamp(start, tz=timezone.utc) if start else None,
        )

        try:
            llm_run.post()
        except Exception as e:
            logger.warning(f"Failed to post LLM run: {e}")

        self.current_run = llm_run
        self.next_start_time = None

        # Return flattened content for history tracking
        return {"role": "assistant", "content": output_content} if output_content else None

    def mark_next_start(self) -> None:
        """Mark when the next assistant message will start."""
        self.next_start_time = time.time()

    def add_usage(self, metrics: dict[str, Any]) -> None:
        """Attach token usage details to the current run."""
        if not (self.current_run and metrics):
            return
        meta = self.current_run.extra.setdefault("metadata", {}).setdefault(
            "usage_metadata", {}
        )
        meta.update(metrics)
        try:
            self.current_run.patch()
        except Exception as e:
            logger.warning(f"Failed to update usage metrics: {e}")

    def close(self) -> None:
        """End any open run gracefully."""
        if self.current_run:
            self.current_run.end()
            self.current_run.patch()
            self.current_run = None


def instrument_claude_client_patched(original_class: Any) -> Any:
    """Wrap ClaudeSDKClient with proper input/output capture."""
    from langsmith.run_helpers import trace

    class TracedClaudeSDKClient(original_class):
        def __init__(self, *args: Any, **kwargs: Any):
            super().__init__(*args, **kwargs)
            self._prompt: Optional[str] = None
            self._start_time: Optional[float] = None

        async def query(self, *args: Any, **kwargs: Any) -> Any:
            """Capture prompt and timestamp when query starts."""
            self._start_time = time.time()
            # Capture the actual prompt content
            prompt = kwargs.get("prompt") or (args[0] if args else "")
            if hasattr(prompt, "__iter__") and not isinstance(prompt, str):
                # Handle generator/async generator prompts
                self._prompt = str(prompt)
            else:
                self._prompt = str(prompt) if prompt else ""
            return await super().query(*args, **kwargs)

        async def receive_response(self) -> AsyncGenerator[Any, None]:
            """Intercept message stream and record chain run activity."""
            messages = super().receive_response()

            # Build trace inputs with proper structure
            trace_inputs: dict[str, Any] = {}
            trace_metadata: dict[str, Any] = {}

            # Add prompt to inputs in messages format
            if self._prompt:
                trace_inputs["messages"] = [{"role": "user", "content": self._prompt}]

            # Add system_prompt to inputs if available
            if hasattr(self, "options") and self.options:
                if hasattr(self.options, "system_prompt") and self.options.system_prompt:
                    system_prompt = self.options.system_prompt
                    if isinstance(system_prompt, str):
                        trace_inputs["system"] = system_prompt
                    elif isinstance(system_prompt, dict):
                        if system_prompt.get("type") == "preset":
                            preset_text = f"preset: {system_prompt.get('preset', 'claude_code')}"
                            if "append" in system_prompt:
                                preset_text += f"\nappend: {system_prompt['append']}"
                            trace_inputs["system"] = preset_text
                        else:
                            trace_inputs["system"] = system_prompt

                # Add config to metadata
                for attr in ["model", "permission_mode", "max_turns"]:
                    if hasattr(self.options, attr):
                        val = getattr(self.options, attr)
                        if val is not None:
                            trace_metadata[attr] = val

            async with trace(
                name=TRACE_CHAIN_NAME,
                run_type="chain",
                inputs=trace_inputs,
                metadata=trace_metadata,
            ) as run:
                set_parent_run_tree(run)
                tracker = TurnLifecycle(self._start_time)
                collected: list[dict[str, Any]] = []

                try:
                    async for msg in messages:
                        msg_type = type(msg).__name__

                        if msg_type == "AssistantMessage":
                            content = tracker.start_llm_run(msg, self._prompt, collected)
                            if content:
                                collected.append(content)

                        elif msg_type == "UserMessage":
                            # Properly capture user messages (including tool results)
                            if hasattr(msg, "content"):
                                flattened = flatten_content_blocks(msg.content)
                                collected.append({
                                    "role": "user",
                                    "content": flattened,
                                })
                            tracker.mark_next_start()

                        elif msg_type == "ResultMessage":
                            # Add usage metrics
                            if hasattr(msg, "usage"):
                                usage = extract_usage_metadata(msg.usage)
                                if hasattr(msg, "total_cost_usd") and msg.total_cost_usd is not None:
                                    usage["total_cost"] = msg.total_cost_usd
                                tracker.add_usage(usage)

                            # Add conversation-level metadata
                            meta = {
                                k: v for k, v in {
                                    "num_turns": getattr(msg, "num_turns", None),
                                    "session_id": getattr(msg, "session_id", None),
                                    "duration_ms": getattr(msg, "duration_ms", None),
                                    "duration_api_ms": getattr(msg, "duration_api_ms", None),
                                    "is_error": getattr(msg, "is_error", None),
                                }.items() if v is not None
                            }
                            if meta:
                                run.metadata.update(meta)

                        yield msg

                    # Set final outputs
                    if collected:
                        run.end(outputs={"messages": collected})
                    else:
                        run.end()

                except Exception:
                    logger.exception("Error while tracing Claude Agent stream")
                finally:
                    tracker.close()
                    clear_parent_run_tree()

        async def __aenter__(self) -> "TracedClaudeSDKClient":
            await super().__aenter__()
            return self

        async def __aexit__(self, *args: Any) -> None:
            await super().__aexit__(*args)

    return TracedClaudeSDKClient


# Config storage
_tracing_config: dict[str, Any] = {}


def set_tracing_config(
    name: Optional[str] = None,
    project_name: Optional[str] = None,
    metadata: Optional[dict] = None,
    tags: Optional[list[str]] = None,
) -> None:
    """Store tracing configuration."""
    global _tracing_config
    if name:
        _tracing_config["name"] = name
    if project_name:
        _tracing_config["project_name"] = project_name
    if metadata:
        _tracing_config["metadata"] = metadata
    if tags:
        _tracing_config["tags"] = tags


def configure_claude_agent_sdk_patched(
    name: Optional[str] = None,
    project_name: Optional[str] = None,
    metadata: Optional[dict] = None,
    tags: Optional[list[str]] = None,
) -> bool:
    """
    Enable PATCHED LangSmith tracing for Claude Agent SDK.

    This version fixes the input capture issue where inputs were showing
    as "content: role" instead of the actual message content.

    The fix:
    1. Formats inputs as {"messages": [...]} (standard LangSmith format)
    2. Properly captures the full conversation history for each turn
    3. Correctly serializes all content blocks
    """
    import sys

    try:
        import claude_agent_sdk
    except ImportError:
        logger.warning("Claude Agent SDK not installed.")
        return False

    if not hasattr(claude_agent_sdk, "ClaudeSDKClient"):
        logger.warning("Claude Agent SDK missing ClaudeSDKClient.")
        return False

    set_tracing_config(
        name=name,
        project_name=project_name,
        metadata=metadata,
        tags=tags,
    )

    # Patch ClaudeSDKClient with our fixed version
    original = claude_agent_sdk.ClaudeSDKClient
    wrapped = instrument_claude_client_patched(original)
    claude_agent_sdk.ClaudeSDKClient = wrapped

    # Propagate to already-imported modules
    for module in list(sys.modules.values()):
        try:
            if module and getattr(module, "ClaudeSDKClient", None) is original:
                setattr(module, "ClaudeSDKClient", wrapped)
        except Exception:
            continue

    print("[LangSmith] PATCHED tracing enabled - inputs will now be captured properly")
    return True
