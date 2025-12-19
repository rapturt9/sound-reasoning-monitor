"""
Agent hooks for forecaster orchestration.

Hooks:
- stop: Unified stop hook preventing early termination
- monitoring: Web date information for backtesting
- validation: Path and submission enforcement
- llm_validation: LLM-based reasoning quality checks
"""

from .stop import create_stop_hook
from .monitoring import create_web_date_info_hook
from .validation import create_path_validation_hook, create_submission_enforcement_hook
from .llm_validation import create_llm_stop_hook, check_stop_with_llm

__all__ = [
    "create_stop_hook",
    "create_web_date_info_hook",
    "create_path_validation_hook",
    "create_submission_enforcement_hook",
    "create_llm_stop_hook",
    "check_stop_with_llm",
]
