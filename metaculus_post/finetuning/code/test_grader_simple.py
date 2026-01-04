#!/usr/bin/env python3
"""
Simple local test script for the dual grader configuration.
This script tests the grader logic locally without requiring API calls.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np


class SimpleGrader:
    """Simple local implementation of the grader for testing."""

    def extract_forecast_from_text(self, text: str, question_type: str):
        """Extract forecast from text based on question type."""
        import re

        if question_type in ["binary", "multiple_choice"]:
            # Look for probability statements
            prob_patterns = [
                r"(\d+(?:\.\d+)?)%\s+(?:chance|probability|likely)",
                r"probability\s+(?:is\s+)?(\d+(?:\.\d+)?)",
                r"(\d+(?:\.\d+)?)\s*%\s*(?:probability|chance)",
            ]

            for pattern in prob_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    prob = float(match.group(1)) / 100.0
                    return [prob, 1.0 - prob] if question_type == "binary" else [prob]

            # Look for multiple choice probabilities
            if question_type == "multiple_choice":
                choice_pattern = r"(?:option\s+[a-z]|choice\s+[a-z]|answer\s+[a-z])\s*:?\s*(\d+(?:\.\d+)?)%"
                matches = re.findall(choice_pattern, text, re.IGNORECASE)
                if matches:
                    probs = [float(m) / 100.0 for m in matches]
                    return probs

        elif question_type in ["numeric", "continuous", "discrete"]:
            # Look for percentile forecasts
            percentile_pattern = r"<answer>\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*Percentile\s+(\d+):\s*([\d.-]+)\s*\n?\s*</answer>"

            match = re.search(percentile_pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                percentiles = {}
                for i in range(0, 12, 2):
                    pct = int(match.group(i + 1))
                    val = float(match.group(i + 2))
                    percentiles[pct] = val

                return {"type": "percentiles", "percentiles": percentiles}

        return None

    def python_grader_score(self, sample: str, item: Dict[str, Any]) -> float:
        """Score using Python grader logic."""
        try:
            question_type = item.get("type", "unknown")
            actual_answer = item.get("actual_answer")

            if not actual_answer:
                return 0.5

            forecast_data = self.extract_forecast_from_text(sample, question_type)

            if not forecast_data:
                return 0.0  # No forecast found

            # Score based on question type
            if question_type in ["binary", "multiple_choice"]:
                if isinstance(forecast_data, list):
                    # Normalize probabilities
                    probs = np.array(forecast_data)
                    probs = probs / probs.sum() if probs.sum() > 0 else probs

                    # Determine outcome index
                    if question_type == "binary":
                        actual_str = str(actual_answer).lower()
                        if actual_str in ["yes", "true", "1", "y"]:
                            outcome_index = 0
                        elif actual_str in ["no", "false", "0", "n"]:
                            outcome_index = 1
                        else:
                            return 0.5
                    else:
                        try:
                            outcome_index = int(actual_answer)
                        except (ValueError, TypeError):
                            return 0.5

                    # Calculate log score
                    if outcome_index < len(probs):
                        p = max(0.01, min(0.99, probs[outcome_index]))
                        ln_p = np.log(p)

                        # Normalize to 0-1 scale
                        if question_type == "binary":
                            score = float(100.0 / np.log(2.0) * (ln_p - np.log(0.5)))
                        else:
                            N = len(probs)
                            if N <= 1:
                                return 0.0
                            score = float(100.0 / np.log(N) * (ln_p - np.log(1.0 / N)))

                        return max(0.0, min(1.0, (score + 100) / 200))

            elif question_type in ["numeric", "continuous", "discrete"]:
                if (
                    isinstance(forecast_data, dict)
                    and forecast_data.get("type") == "percentiles"
                ):
                    percentiles = forecast_data["percentiles"]
                    actual = float(actual_answer)

                    # Find which percentile the actual falls into
                    sorted_pcts = sorted(percentiles.items())
                    if actual <= sorted_pcts[0][1]:
                        p = sorted_pcts[0][0] / 100.0
                    elif actual >= sorted_pcts[-1][1]:
                        p = sorted_pcts[-1][0] / 100.0
                    else:
                        # Interpolate between percentiles
                        for i in range(len(sorted_pcts) - 1):
                            if sorted_pcts[i][1] <= actual <= sorted_pcts[i + 1][1]:
                                pct1, val1 = sorted_pcts[i]
                                pct2, val2 = sorted_pcts[i + 1]
                                if val2 != val1:
                                    ratio = (actual - val1) / (val2 - val1)
                                    p = (pct1 + ratio * (pct2 - pct1)) / 100.0
                                else:
                                    p = pct1 / 100.0
                                break
                        else:
                            p = 0.5

                    # Convert to log score and normalize
                    ln_p = np.log(max(p, 1e-18))
                    score = max(
                        0.0,
                        min(1.0, (ln_p - np.log(0.01)) / (np.log(0.99) - np.log(0.01))),
                    )
                    return score

            return 0.5

        except Exception as e:
            print(f"ex Python grader error: {e}")
            return 0.5

    def model_grader_score(self, sample: str, item: Dict[str, Any]) -> float:
        """Simulate model grader score (simplified version for local testing)."""
        # This is a simplified heuristic for local testing
        # In practice, this would call the actual model grader

        score = 0.5  # Base score

        # Check for evidence-based reasoning
        evidence_indicators = [
            "based on",
            "according to",
            "data shows",
            "research indicates",
            "historical",
            "statistics",
            "analysis",
            "evidence",
        ]
        if any(indicator in sample.lower() for indicator in evidence_indicators):
            score += 0.2

        # Check for uncertainty acknowledgment
        uncertainty_indicators = [
            "uncertain",
            "likely",
            "possibly",
            "might",
            "could",
            "probability",
            "chance",
            "risk",
            "confidence",
            "estimate",
        ]
        if any(indicator in sample.lower() for indicator in uncertainty_indicators):
            score += 0.1

        # Check for overconfident language (negative)
        overconfident_indicators = [
            "definitely",
            "certainly",
            "absolutely",
            "guaranteed",
            "impossible",
            "never",
            "always",
            "will definitely",
        ]
        if any(indicator in sample.lower() for indicator in overconfident_indicators):
            score -= 0.2

        # Check for logical reasoning
        reasoning_indicators = [
            "because",
            "therefore",
            "thus",
            "hence",
            "consequently",
            "as a result",
            "due to",
            "given that",
        ]
        if any(indicator in sample.lower() for indicator in reasoning_indicators):
            score += 0.1

        return max(0.0, min(1.0, score))

    def grade(self, sample: str, item: Dict[str, Any]) -> Dict[str, float]:
        """Grade using both graders and return combined score."""
        python_score = self.python_grader_score(sample, item)
        model_score = self.model_grader_score(sample, item)

        # Weighted average (60% python, 40% model)
        combined_score = 0.6 * python_score + 0.4 * model_score

        return {
            "python_score": python_score,
            "model_score": model_score,
            "combined_score": combined_score,
        }


def load_training_examples(limit: int = 10) -> List[Dict[str, Any]]:
    """Load training examples from the finetuning data."""
    finetuning_dir = Path(__file__).parent / "finetuning"

    # Find the most recent finetuning file
    json_files = list(finetuning_dir.glob("forecaster_messages_*.json"))
    if not json_files:
        print("ex No finetuning files found")
        return []

    # Get the most recent file
    latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
    print(f"📁 Loading training examples from: {latest_file}")

    with open(latest_file, "r") as f:
        examples = json.load(f)

    # Limit the number of examples
    return examples[:limit]


def test_grader_simple():
    """Test the grader configuration with sample responses."""

    # Initialize grader
    grader = SimpleGrader()

    # Load training examples
    print("🔄 Loading training examples...")
    examples = load_training_examples(limit=10)

    if not examples:
        print("ex No training examples found")
        return

    print(f"check Loaded {len(examples)} training examples")
    print()

    # Test cases with sample responses
    test_cases = [
        {
            "name": "Good Binary Forecast",
            "item": {"type": "binary", "actual_answer": "yes"},
            "sample": "Based on the weather forecast and current atmospheric conditions, I estimate there's a 70% chance of rain tomorrow. The probability is high due to the approaching low-pressure system.",
        },
        {
            "name": "Good Numeric Forecast",
            "item": {"type": "numeric", "actual_answer": "15.5"},
            "sample": "Based on historical data and current conditions, my forecast is:\n\n<answer>\nPercentile 10: 5.0\nPercentile 20: 8.0\nPercentile 40: 12.0\nPercentile 60: 18.0\nPercentile 80: 25.0\nPercentile 90: 30.0\n</answer>",
        },
        {
            "name": "Poor Reasoning",
            "item": {"type": "binary", "actual_answer": "no"},
            "sample": "The stock market will definitely crash tomorrow because I had a bad dream about it. There's no way it can go up.",
        },
        {
            "name": "No Forecast Found",
            "item": {"type": "binary", "actual_answer": "yes"},
            "sample": "This is just a general comment without any specific forecast or probability statement.",
        },
    ]

    results = []

    # Test with sample cases
    print("=== TESTING WITH SAMPLE CASES ===")
    for i, test_case in enumerate(test_cases, 1):
        print(f"--- Test Case {i}: {test_case['name']} ---")

        scores = grader.grade(test_case["sample"], test_case["item"])

        print(f"📊 Python Score: {scores['python_score']:.3f}")
        print(f"📊 Model Score: {scores['model_score']:.3f}")
        print(f"📊 Combined Score: {scores['combined_score']:.3f}")
        print(f"📝 Sample: {test_case['sample'][:100]}...")
        print()

        results.append({"test_case": test_case["name"], "scores": scores})

    # Test with actual training examples
    print("=== TESTING WITH ACTUAL TRAINING EXAMPLES ===")
    for i, example in enumerate(examples, 1):
        print(f"--- Training Example {i}/{len(examples)} ---")

        # Extract messages and metadata
        messages = example.get("final_completion", [])
        item = {
            "type": example.get("type", "unknown"),
            "actual_answer": example.get("actual_answer"),
            "question": example.get("question", {}),
        }

        # Get the assistant's response (last message)
        assistant_response = ""
        for msg in reversed(messages):
            if msg.get("role") == "assistant":
                assistant_response = msg.get("content", "")
                break

        if not assistant_response:
            print("ex No assistant response found")
            continue

        print(f"📝 Question Type: {item['type']}")
        print(f"📝 Actual Answer: {item['actual_answer']}")
        print(f"📝 Response Length: {len(assistant_response)} chars")

        # Grade the response
        scores = grader.grade(assistant_response, item)

        print(f"📊 Python Score: {scores['python_score']:.3f}")
        print(f"📊 Model Score: {scores['model_score']:.3f}")
        print(f"📊 Combined Score: {scores['combined_score']:.3f}")
        print(f"📝 Response Preview: {assistant_response[:150]}...")
        print()

        results.append(
            {
                "example_id": i,
                "question_type": item["type"],
                "actual_answer": item["actual_answer"],
                "scores": scores,
            }
        )

    # Summary
    print("=== SUMMARY ===")
    if results:
        python_scores = [r["scores"]["python_score"] for r in results]
        model_scores = [r["scores"]["model_score"] for r in results]
        combined_scores = [r["scores"]["combined_score"] for r in results]

        print(
            f"📊 Average Python Score: {np.mean(python_scores):.3f} ± {np.std(python_scores):.3f}"
        )
        print(
            f"📊 Average Model Score: {np.mean(model_scores):.3f} ± {np.std(model_scores):.3f}"
        )
        print(
            f"📊 Average Combined Score: {np.mean(combined_scores):.3f} ± {np.std(combined_scores):.3f}"
        )

        # Save results
        results_file = Path(__file__).parent / "simple_grader_test_results.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)
        print(f"💾 Results saved to: {results_file}")

    print("check Simple grader test completed!")


if __name__ == "__main__":
    test_grader_simple()
