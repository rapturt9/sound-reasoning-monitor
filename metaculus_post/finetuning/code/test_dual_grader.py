#!/usr/bin/env python3
"""
Test script for the dual grader configuration.
This demonstrates how to use both Python-based and model-based scorers.
"""

import json
import sys
from pathlib import Path


def test_grader_config():
    """Test the dual grader configuration with sample data."""

    # Load the grader configuration
    config_path = Path(__file__).parent / "dual_grader_config.json"
    with open(config_path, "r") as f:
        grader_config = json.load(f)

    print("=== DUAL GRADER CONFIGURATION ===")
    print(f"Configuration type: {grader_config['type']}")
    print(f"Number of graders: {len(grader_config['graders'])}")
    print()

    # Display grader details
    for grader_name, grader_config in grader_config["graders"].items():
        print(f"** {grader_name} **")
        print(f"  Name: {grader_config['name']}")
        print(f"  Type: {grader_config['type']}")

        if grader_config["type"] == "score_python":
            print(
                f"  Python code length: {len(grader_config['python_code'])} characters"
            )
            print("  Features:")
            print("    - Extracts forecasts using regex patterns")
            print("    - Supports percentile, binary, and multiple choice forecasts")
            print("    - Uses proper log scoring rules")
            print("    - Normalizes scores to [0,1] range")
        elif grader_config["type"] == "score_model":
            print(f"  Model: {grader_config['model']}")
            print("  Features:")
            print("    - Evaluates forecasting methodology")
            print("    - Checks for proper reasoning practices")
            print("    - Identifies common forecasting pitfalls")
            print("    - Scores reasoning quality 0.0-1.0")

        print()

    # Display output calculation method
    print("** OUTPUT CALCULATION **")
    if "calculate_output" in grader_config:
        calc_config = grader_config["calculate_output"]
        if isinstance(calc_config, dict):
            print(f"Method: {calc_config.get('type', 'unknown')}")
            if "weights" in calc_config:
                print("Weights:")
                for grader, weight in calc_config["weights"].items():
                    print(f"  {grader}: {weight}")
        else:
            print(f"Method: {calc_config}")
    else:
        print("Method: Default (single grader output)")
    print()

    # Show usage example
    print("=== USAGE EXAMPLE ===")
    print("To use this grader configuration with prepare_finetune.py:")
    print()
    print("python -m metac_bot_template.openevolve.training_data.prepare_finetune \\")
    print("    /path/to/your/training_data.json \\")
    print("    --model o4-mini \\")
    print("    --rft \\")
    print(
        "    --grader metac_bot_template/openevolve/training_data/dual_grader_config.json \\"
    )
    print("    --upload")
    print()

    # Show simplified version info
    simple_config_path = Path(__file__).parent / "simplified_dual_grader_config.json"
    if simple_config_path.exists():
        print("=== SIMPLIFIED VERSION AVAILABLE ===")
        print("A simplified version is also available at:")
        print(
            "  metac_bot_template/openevolve/training_data/simplified_dual_grader_config.json"
        )
        print()
        print("The simplified version:")
        print("  - Has cleaner, more readable Python code")
        print("  - Focuses on core functionality")
        print("  - Easier to debug and modify")
        print("  - Same dual-scorer approach with 60/40 weighting")


def show_scoring_details():
    """Show detailed information about the scoring mechanisms."""

    print("=== SCORING MECHANISM DETAILS ===")
    print()

    print("** PYTHON FORECAST SCORER (60% weight) **")
    print("This scorer extracts forecasts and applies proper scoring rules:")
    print()
    print("1. FORECAST EXTRACTION:")
    print("   - Percentile forecasts: <answer>Percentile 10: XX.X...</answer>")
    print("   - Binary probabilities: '70% chance', 'probability is 0.3'")
    print("   - Multiple choice: 'Option A: 60%', 'Choice B has 40%'")
    print()
    print("2. SCORING RULES:")
    print("   - Binary: Log score = y*ln(p) + (1-y)*ln(1-p)")
    print("   - Numeric: Interpolates actual value into percentile distribution")
    print("   - Multiple choice: Log score based on probability of correct choice")
    print("   - All scores normalized to [0,1] range")
    print()

    print("** MODEL METHODOLOGY SCORER (40% weight) **")
    print("This scorer evaluates the quality of forecasting reasoning:")
    print()
    print("GOOD PRACTICES (rewarded):")
    print("  ✓ Evidence-based reasoning with specific data")
    print("  ✓ Explicit uncertainty acknowledgment")
    print("  ✓ Multiple scenario consideration")
    print("  ✓ Calibrated probability language")
    print("  ✓ Logical reasoning flow")
    print("  ✓ Relevant factor identification")
    print()
    print("BAD PRACTICES (penalized):")
    print("  ✗ Memorization without analysis")
    print("  ✗ Overconfident claims")
    print("  ✗ Logical leaps in reasoning")
    print("  ✗ Vague or generic statements")
    print("  ✗ Ignoring contradictory evidence")
    print("  ✗ Confirmation bias")
    print()

    print("** COMBINED SCORING **")
    print("Final score = 0.6 × Python_Score + 0.4 × Model_Score")
    print("This balances forecast accuracy (60%) with reasoning quality (40%)")


if __name__ == "__main__":
    test_grader_config()
    print()
    show_scoring_details()
