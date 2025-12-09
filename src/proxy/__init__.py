"""
Anthropic-to-OpenRouter proxy module.

This module provides an embedded proxy server that translates Anthropic API
requests to OpenRouter/LiteLLM format, enabling use of any OpenRouter model
with ClaudeSDKClient.
"""

from .anthropic_proxy import (
    start_proxy_server,
    stop_proxy_server,
    get_usage_stats,
    reset_usage_stats,
)

__all__ = [
    "start_proxy_server",
    "stop_proxy_server",
    "get_usage_stats",
    "reset_usage_stats",
]
