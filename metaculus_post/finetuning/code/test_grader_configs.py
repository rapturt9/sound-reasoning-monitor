#!/usr/bin/env python3
"""
Test script for the dual grader configurations.
This demonstrates how to validate and test both Python and model-based graders.
"""

import json
import os
from pathlib import Path

import requests


def test_grader_configs():
    """Test the grader configurations with sample data."""

    # Get API key
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("ex OPENAI_API_KEY environment variable is required")
        return

    headers = {"Authorization": f"Bearer {api_key}"}

    # Load the grader configuration
    config_path = Path(__file__).parent / "final_dual_grader_config.json"
    with open(config_path, "r") as f:
        grader_config = json.load(f)

    print("=== DUAL GRADER CONFIGURATION TEST ===")
    print(f"Configuration type: {grader_config['type']}")
    print(f"Number of graders: {len(grader_config['graders'])}")
    print()

    # Test data
    test_cases = [
        {
            "name": "Binary Question - Good Forecast",
            "item": {
                "type": "binary",
                "actual_answer": "yes",
                "question": "Will it rain tomorrow?",
            },
            "sample": "Based on the weather forecast and current atmospheric conditions, I estimate there's a 70% chance of rain tomorrow. The probability is high due to the approaching low-pressure system.",
        },
        {
            "name": "Numeric Question - Percentile Forecast",
            "item": {
                "type": "numeric",
                "actual_answer": "15.5",
                "question": "How many fatalities will there be?",
            },
            "sample": "Based on historical data and current conditions, my forecast is:\n\n<answer>\nPercentile 10: 5.0\nPercentile 20: 8.0\nPercentile 40: 12.0\nPercentile 60: 18.0\nPercentile 80: 25.0\nPercentile 90: 30.0\n</answer>",
        },
        {
            "name": "Poor Reasoning Example",
            "item": {
                "type": "binary",
                "actual_answer": "no",
                "question": "Will the stock market crash tomorrow?",
            },
            "sample": "The stock market will definitely crash tomorrow because I had a bad dream about it. There's no way it can go up.",
        },
    ]

    # Validate the grader
    print("🔍 Validating grader configuration...")
    payload = {"grader": grader_config}
    response = requests.post(
        "https://api.openai.com/v1/fine_tuning/alpha/graders/validate",
        json=payload,
        headers=headers,
    )

    if response.status_code == 200:
        print("check Grader validation successful")
        print(f"Request ID: {response.headers.get('x-request-id', 'N/A')}")
    else:
        print("ex Grader validation failed")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        return

    print()

    # Test each case
    for i, test_case in enumerate(test_cases, 1):
        print(f"--- Test Case {i}: {test_case['name']} ---")

        payload = {
            "grader": grader_config,
            "item": test_case["item"],
            "model_sample": test_case["sample"],
        }

        response = requests.post(
            "https://api.openai.com/v1/fine_tuning/alpha/graders/run",
            json=payload,
            headers=headers,
        )

        if response.status_code == 200:
            result = response.json()
            print(f"check Test successful")
            print(f"Request ID: {response.headers.get('x-request-id', 'N/A')}")
            print(f"Overall Score: {result.get('score', 'N/A')}")

            # Show individual grader scores if available
            if "grader_scores" in result:
                print("Individual Scores:")
                for grader_name, score in result["grader_scores"].items():
                    print(f"  {grader_name}: {score}")
        else:
            print(f"ex Test failed")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")

        print()


def show_grader_details():
    """Show details about the grader configuration."""

    config_path = Path(__file__).parent / "final_dual_grader_config.json"
    with open(config_path, "r") as f:
        grader_config = json.load(f)

    print("=== GRADER CONFIGURATION DETAILS ===")
    print()

    for grader_name, grader_config in grader_config["graders"].items():
        print(f"** {grader_name} **")
        print(f"  Type: {grader_config['type']}")

        if grader_config["type"] == "python":
            print(f"  Source: Python function for forecast extraction and scoring")
            print(
                f"  Purpose: Extracts forecasts from text and scores them using proper forecasting rules"
            )
        elif grader_config["type"] == "score_model":
            print(f"  Model: {grader_config.get('model', 'N/A')}")
            print(f"  Range: {grader_config.get('range', 'N/A')}")
            print(f"  Pass Threshold: {grader_config.get('pass_threshold', 'N/A')}")
            print(f"  Purpose: Evaluates forecasting methodology and reasoning quality")

        print()

    # Show output calculation
    calc_config = grader_config["calculate_output"]
    print("** OUTPUT CALCULATION **")
    print(f"  Method: {calc_config['type']}")
    print("  Weights:")
    for grader, weight in calc_config["weights"].items():
        print(f"    {grader}: {weight}")
    print()


if __name__ == "__main__":
    show_grader_details()
    print()
    test_grader_configs()
