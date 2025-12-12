#!/usr/bin/env python3
"""
Test that the simplified prompts load correctly.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.prompts import load_prompt

def test_prompt_loading():
    """Test that all prompts load without errors."""
    print("Testing prompt loading...")
    print()

    # Test subagent prompts
    prompts_to_test = [
        ("subagents", "research_agent"),
        ("subagents", "analyst_agent"),
        ("subagents", "disconfirming_agent"),
        ("system", "orchestrator"),
        ("system", "forecaster"),
        ("tools", "submit_forecast_binary"),
        ("tools", "submit_forecast_numeric"),
        ("tools", "submit_forecast_mc"),
    ]

    all_passed = True
    for category, name in prompts_to_test:
        try:
            prompt = load_prompt(category, name)
            lines = len(prompt.split('\n'))
            print(f"✓ {category}/{name}: {lines} lines")
        except Exception as e:
            print(f"✗ {category}/{name}: ERROR - {e}")
            all_passed = False

    print()
    if all_passed:
        print("All prompts loaded successfully!")
        return 0
    else:
        print("Some prompts failed to load.")
        return 1

if __name__ == "__main__":
    sys.exit(test_prompt_loading())
