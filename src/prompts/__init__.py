"""Prompt management utilities for loading and formatting prompt templates."""

from pathlib import Path
from functools import lru_cache


PROMPTS_DIR = Path(__file__).parent


@lru_cache(maxsize=50)
def load_prompt(category: str, name: str, **kwargs) -> str:
    """Load and format a prompt template.

    Args:
        category: The prompt category (e.g., 'system', 'subagents', 'questions', 'tools')
        name: The prompt name (e.g., 'forecaster', 'scorer')
        **kwargs: Variables to format into the template using str.format()

    Returns:
        The loaded prompt template, formatted with any provided kwargs.

    Raises:
        FileNotFoundError: If the prompt file doesn't exist at {category}/{name}.txt

    Example:
        >>> load_prompt('system', 'forecaster')
        >>> load_prompt('questions', 'template', max_tokens=1000)
    """
    path = PROMPTS_DIR / category / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt not found: {path}")

    template = path.read_text()
    if kwargs:
        return template.format(**kwargs)
    return template


__all__ = ["load_prompt", "PROMPTS_DIR"]
