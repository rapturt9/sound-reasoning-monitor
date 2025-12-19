"""
Configuration constants for forecaster orchestrator.

All configuration variables are centralized here for easy modification.
"""

# =============================================================================
# Sound Reasoning Monitor Configuration
# =============================================================================
DEFAULT_MONITOR_ENABLED = True
DEFAULT_MONITOR_MODEL = "claude-opus-4-5"
DEFAULT_MONITOR_MAX_ITERATIONS = 5
DEFAULT_MONITOR_TOLERANCE = 0.02

# =============================================================================
# LangSmith Trajectory Tracking
# =============================================================================
# Set to False to use original (buggy) LangSmith integration
USE_PATCHED_LANGSMITH = True

# =============================================================================
# MCP Server Configuration
# =============================================================================
# Node.js path for MCP SDK
NODE_BIN_PATH = "/usr/local/opt/node@22/bin"

# Search mode options: "websearch" or "mcp"
DEFAULT_SEARCH_MODE = "websearch"

# =============================================================================
# Agent Model Defaults
# =============================================================================
DEFAULT_AGENT_MODEL = "sonnet"
DEFAULT_MAX_TURNS = None  # No limit by default

# =============================================================================
# Checkpoint Configuration
# =============================================================================
DEFAULT_CHECKPOINT_ENABLED = False
DEFAULT_CHECKPOINT_TO_DB = False
