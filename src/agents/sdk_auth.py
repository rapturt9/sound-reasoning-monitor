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

    When running inside a Claude Code session, we let the SDK use the
    session's native OAuth authentication. No env vars are modified.
    """
    global _auth_configured

    if _auth_configured:
        return

    # Don't modify any auth env vars - let SDK use session's native auth
    # The SDK should inherit OAuth from the parent Claude Code session

    _auth_configured = True


def get_sdk_env() -> Dict[str, str]:
    """
    Get environment dict to pass to ClaudeAgentOptions.env.

    Returns empty dict to let SDK use inherited session auth.
    """
    # Don't pass any explicit auth - let SDK inherit from session
    return {}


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
