"""Git utilities for capturing commit information."""

import subprocess
from typing import Optional


def get_commit_hash() -> Optional[str]:
    """
    Get current git commit hash.

    Returns:
        Commit hash (short 7-char version) or None if not in git repo

    Example:
        >>> commit = get_commit_hash()
        >>> print(commit)  # e.g., "a1b2c3d"
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short=7", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return None


def get_git_status() -> Optional[str]:
    """
    Get git status summary (for detecting uncommitted changes).

    Returns:
        "clean" if no changes, "dirty" if uncommitted changes, None if not git repo
    """
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        )
        return "clean" if not result.stdout.strip() else "dirty"
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return None
