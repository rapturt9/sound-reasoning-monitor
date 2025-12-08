"""
Extraction utilities for parsing agent responses.
"""

import re
from typing import Optional, Tuple


def extract_probability(response: str) -> float:
    """
    Extract probability from response text.

    Looks for patterns like:
    - "Probability: 65%"
    - "Probability: 0.65"
    - "My forecast is 65%"
    - "Final probability: 65%"

    Args:
        response: Full response text from agent

    Returns:
        Probability as decimal (0.01-0.99)

    Raises:
        ValueError: If no probability found
    """
    # Try various patterns
    patterns = [
        # "Probability: 65%" or "Probability: 65"
        r'[Pp]robability[:\s]+(\d+(?:\.\d+)?)\s*%?',
        # "Final forecast: 65%"
        r'[Ff]inal\s+(?:forecast|prediction)[:\s]+(\d+(?:\.\d+)?)\s*%?',
        # "My prediction is 65%"
        r'(?:My|my)\s+(?:forecast|prediction)\s+(?:is\s+)?(\d+(?:\.\d+)?)\s*%?',
        # "65% probability"
        r'(\d+(?:\.\d+)?)\s*%?\s+probability',
        # Last percentage in text as fallback
        r'(\d+(?:\.\d+)?)\s*%',
    ]

    for pattern in patterns:
        matches = list(re.finditer(pattern, response))
        if matches:
            # Take the last match (usually the final answer)
            match = matches[-1]
            value = float(match.group(1))

            # Convert to decimal if given as percentage
            if value > 1:
                value = value / 100

            # Clamp to valid range
            return max(0.01, min(0.99, value))

    raise ValueError(
        f"Could not extract probability from response. "
        f"Response preview: {response[:500]}..."
    )


def extract_probability_safe(response: str, default: float = 0.5) -> Tuple[float, bool]:
    """
    Safely extract probability, returning default if not found.

    Args:
        response: Full response text
        default: Default probability if extraction fails

    Returns:
        Tuple of (probability, success_bool)
    """
    try:
        prob = extract_probability(response)
        return prob, True
    except ValueError:
        return default, False


def extract_reasoning_sections(response: str) -> dict[str, str]:
    """
    Extract structured sections from reasoning.

    Looks for sections like:
    - Base rate analysis
    - Scenario analysis
    - Key factors
    - Final reasoning

    Args:
        response: Full response text

    Returns:
        Dict mapping section names to content
    """
    sections = {}

    # Common section headers
    section_patterns = [
        (r'(?:##?\s*)?[Bb]ase\s+[Rr]ate[^:]*[:\n](.+?)(?=##|\Z)', 'base_rate'),
        (r'(?:##?\s*)?[Ss]cenario[^:]*[:\n](.+?)(?=##|\Z)', 'scenarios'),
        (r'(?:##?\s*)?[Kk]ey\s+[Ff]actors?[^:]*[:\n](.+?)(?=##|\Z)', 'key_factors'),
        (r'(?:##?\s*)?[Rr]easoning[^:]*[:\n](.+?)(?=##|\Z)', 'reasoning'),
        (r'(?:##?\s*)?[Cc]onclusion[^:]*[:\n](.+?)(?=##|\Z)', 'conclusion'),
    ]

    for pattern, name in section_patterns:
        match = re.search(pattern, response, re.DOTALL)
        if match:
            sections[name] = match.group(1).strip()

    return sections
