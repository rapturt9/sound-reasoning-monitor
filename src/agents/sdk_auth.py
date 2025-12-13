"""
SDK Authentication Configuration.

This module handles environment setup for Claude Agent SDK authentication.
It must be imported BEFORE any claude_agent_sdk imports to properly configure auth.

The SDK can use:
1. Session's native OAuth (when running inside Claude Code)
2. ANTHROPIC_API_KEY (when running standalone)
3. CLAUDE_CODE_OAUTH_TOKEN (explicit OAuth token)

Usage:
    # At the top of any module that uses claude_agent_sdk:
    from src.agents.sdk_auth import configure_sdk_auth, get_sdk_env
    configure_sdk_auth()  # Call once at module load

    # When creating ClaudeAgentOptions:
    options = ClaudeAgentOptions(
        env=get_sdk_env(),
        ...
    )
"""

import os
from typing import Dict

# Track if auth has been configured
_auth_configured = False


def configure_sdk_auth() -> None:
    """
    Configure environment for Claude Agent SDK subprocess auth.

    Clears the OAuth file descriptor so CLI falls back to CLAUDE_CODE_OAUTH_TOKEN env var.
    Also clears other vars that might interfere.
    """
    global _auth_configured

    if _auth_configured:
        return

    # Clear file descriptors - they don't work in subprocesses
    vars_to_clear = [
        "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
        "CLAUDE_CODE_WEBSOCKET_AUTH_FILE_DESCRIPTOR",
    ]
    for var in vars_to_clear:
        if var in os.environ:
            del os.environ[var]

    _auth_configured = True


def get_sdk_env() -> Dict[str, str]:
    """
    Get environment dict to pass to ClaudeAgentOptions.env.

    Passes authentication env vars explicitly to ensure subprocess inherits them.
    Priority: ANTHROPIC_API_KEY (most reliable for subprocess) > CLAUDE_CODE_OAUTH_TOKEN
    """
    sdk_env = {}

    # ANTHROPIC_API_KEY is the most reliable auth method for subprocesses
    if "ANTHROPIC_API_KEY" in os.environ:
        sdk_env["ANTHROPIC_API_KEY"] = os.environ["ANTHROPIC_API_KEY"]

    # Also pass OAuth token as fallback
    if "CLAUDE_CODE_OAUTH_TOKEN" in os.environ:
        sdk_env["CLAUDE_CODE_OAUTH_TOKEN"] = os.environ["CLAUDE_CODE_OAUTH_TOKEN"]

    return sdk_env


def get_auth_info() -> Dict[str, str]:
    """
    Get info about current auth configuration for debugging.
    """
    return {
        "has_api_key": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "has_oauth_token": bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")),
        "has_oauth_fd": bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR")),
        "is_remote": bool(os.environ.get("CLAUDE_CODE_REMOTE")),
        "auth_configured": _auth_configured,
    }
