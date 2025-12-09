"""
Sound Reasoning Monitor - Modular reasoning critique for forecasting agents.

This module provides trajectory logging and reasoning critique for ForecasterAgent.
It's designed to be easily added or removed from the forecasting pipeline.

Usage:
    from src.monitors import ReasoningMonitor

    # Create monitor
    monitor = ReasoningMonitor(
        question=question,
        model="openrouter/openai/gpt-4o-mini",  # Any LiteLLM-supported model
    )

    # Log messages during agent loop
    monitor.log_assistant_text(text)
    monitor.log_tool_use(name, input_data)
    monitor.log_tool_result(content)

    # Add to hooks
    hooks = {
        "PreToolUse": [
            {"matcher": "mcp__forecaster__submit_forecast", "hooks": [monitor.hook]},
        ]
    }
"""

from .reasoning_monitor import (
    ReasoningMonitor,
    critique_trajectory,
    CRITIC_SYSTEM_PROMPT,
)

__all__ = [
    "ReasoningMonitor",
    "critique_trajectory",
    "CRITIC_SYSTEM_PROMPT",
]
