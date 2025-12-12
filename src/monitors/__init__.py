"""
Sound Reasoning Monitor - Modular reasoning critique for forecasting agents.

This module provides trajectory logging and reasoning critique for ForecasterAgent.
It's designed to be easily added or removed from the forecasting pipeline.

Monitors:
    - ReasoningMonitor: Critiques forecast reasoning before submission
    - SubagentStopMonitor: Validates subagent outputs for date cutoff violations

Usage:
    from src.monitors import ReasoningMonitor, SubagentStopMonitor

    # ReasoningMonitor - critiques forecast submissions
    reasoning_monitor = ReasoningMonitor(
        question=question,
        model="openrouter/openai/gpt-4o-mini",
    )

    # SubagentStopMonitor - validates subagent outputs (for backtesting)
    subagent_monitor = SubagentStopMonitor(
        date_cutoff=question.published_time,
        question_text=question.question_text,
        model="haiku",
    )

    # Add to hooks
    hooks = {
        "PreToolUse": [
            HookMatcher(matcher="mcp__forecaster__submit_forecast", hooks=[reasoning_monitor.hook]),
        ],
        "SubagentStop": [
            HookMatcher(matcher=None, hooks=[subagent_monitor.hook]),
        ],
    }
"""

from .reasoning_monitor import (
    ReasoningMonitor,
    critique_trajectory,
    CRITIC_SYSTEM_PROMPT,
)

from .subagent_monitor import (
    SubagentStopMonitor,
    validate_subagent_output,
)

__all__ = [
    "ReasoningMonitor",
    "critique_trajectory",
    "CRITIC_SYSTEM_PROMPT",
    "SubagentStopMonitor",
    "validate_subagent_output",
]
