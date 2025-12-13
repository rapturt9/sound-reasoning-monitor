"""
SDK Authentication Configuration.

This module handles environment setup for Claude Agent SDK authentication.
It must be imported BEFORE any claude_agent_sdk imports to properly configure auth.

Authentication priority:
1. ANTHROPIC_API_KEY (preferred for subprocess compatibility)
2. CLAUDE_CODE_OAUTH_TOKEN (fallback, but has subprocess issues)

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

    Clears problematic env vars that cause JWT errors in subprocesses.
    Should be called once before importing claude_agent_sdk.
    """
    global _auth_configured

    if _auth_configured:
        return

    # Vars that interfere with subprocess auth
    # These cause "JWT is missing" errors because file descriptors
    # don't work in subprocesses
    vars_to_clear = [
        "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",  # FD doesn't work in subprocess
        "CLAUDE_CODE_WEBSOCKET_AUTH_FILE_DESCRIPTOR",  # FD doesn't work in subprocess
        "CLAUDE_CODE_REMOTE",  # Prevents remote auth mode expectations
        "CLAUDE_CODE_ENTRYPOINT",  # Prevents special entrypoint handling
        "ANTHROPIC_BASE_URL",  # Let CLI use default endpoint
    ]

    # If ANTHROPIC_API_KEY is set, also clear OAuth token to force API key auth
    if os.environ.get("ANTHROPIC_API_KEY"):
        vars_to_clear.append("CLAUDE_CODE_OAUTH_TOKEN")

    for var in vars_to_clear:
        if var in os.environ:
            del os.environ[var]

    _auth_configured = True


def get_sdk_env() -> Dict[str, str]:
    """
    Get environment dict to pass to ClaudeAgentOptions.env.

    Returns dict with appropriate auth credentials for subprocess.
    Prefers ANTHROPIC_API_KEY over CLAUDE_CODE_OAUTH_TOKEN.
    """
    sdk_env = {}

    # Prefer API key (works better in subprocesses)
    if "ANTHROPIC_API_KEY" in os.environ:
        sdk_env["ANTHROPIC_API_KEY"] = os.environ["ANTHROPIC_API_KEY"]
    # Fallback to OAuth token if no API key
    elif "CLAUDE_CODE_OAUTH_TOKEN" in os.environ:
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
