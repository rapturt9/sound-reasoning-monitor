#!/usr/bin/env python3
"""
Local test script for the dual grader configuration.
This script:
1. Loads training examples from the finetuning data
2. Runs o4-mini model completions via OpenRouter
3. Tests the grader configuration locally
4. Provides detailed scoring analysis
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import requests

# Add the parent directory to the path to import from utils
sys.path.append(str(Path(__file__).parent.parent))
from utils import get_model_client_given_model_id


class ModelClient:
    """Client for model completions using utils function."""

    def __init__(self, model_id: str = "openai/o4-mini"):
        self.model_id = model_id
        self.client = get_model_client_given_model_id(model_id, caching=True)

    async def get_completion(self, messages: List[Dict[str, str]]) -> Optional[str]:
        """Get completion from the model."""
        try:
            # Convert messages to the format expected by the client
            from autogen_core.models._types import (
                AssistantMessage,
                SystemMessage,
                UserMessage,
            )

            formatted_messages = []
            for msg in messages:
                if msg["role"] == "user":
                    formatted_messages.append(
                        UserMessage(content=msg["content"], source="user")
                    )
                elif msg["role"] == "assistant":
                    formatted_messages.append(
                        AssistantMessage(content=msg["content"], source="assistant")
                    )
                elif msg["role"] == "system":
                    formatted_messages.append(
                        SystemMessage(content=msg["content"], source="system")
                    )

            # Get completion using the client's create method
            response = await self.client.create(
                messages=formatted_messages,
                extra_create_args={
                    "max_tokens": 2000,
                    "temperature": 0.7,
                    "top_p": 0.9,
                },
            )

            if response and response.content:
                return response.content
            else:
                print("ex No response from model")
                return None

        except Exception as e:
            print(f"ex Error calling model: {e}")
            return None


class LocalGrader:
    """Local implementation of the grader for testing."""

    def __init__(self):
        self.python_grader_code = self._load_python_grader_code()

    def _load_python_grader_code(self) -> str:
        """Load the Python grader code from the config."""
        config_path = Path(__file__).parent / "final_dual_grader_config.json"
        with open(config_path, "r") as f:
            config = json.load(f)

        return config["graders"]["python_forecast_scorer"]["source"]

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

    async def model_grader_score(self, sample: str, item: Dict[str, Any]) -> float:
        """Get model grader score using o4-mini."""
        try:
            # Create model grader client
            grader_client = get_model_client_given_model_id(
                "openai/o4-mini", caching=True
            )

            # Prepare the grader prompt
            system_prompt = """You are an expert forecasting methodology evaluator. Score responses 0.0-1.0 based on reasoning quality and forecasting best practices.

**SCORING RUBRIC:**

**EXCELLENT (0.9-1.0):**
- Comprehensive evidence-based analysis with specific data
- Explicit uncertainty quantification and calibration
- Multiple scenario consideration with clear reasoning
- Proper forecasting terminology and concepts
- Acknowledges limitations and alternative outcomes
- Clear logical progression from evidence to conclusion

**GOOD (0.7-0.89):**
- Good evidence-based reasoning with some specific data
- Some uncertainty acknowledgment
- Considers multiple factors or scenarios
- Generally sound logical reasoning
- Uses appropriate forecasting language
- Minor gaps in analysis

**FAIR (0.5-0.69):**
- Basic evidence-based reasoning
- Limited uncertainty consideration
- Some logical reasoning with gaps
- May rely on general knowledge without specific data
- Adequate but not sophisticated analysis

**POOR (0.3-0.49):**
- Weak or superficial reasoning
- Little uncertainty acknowledgment
- Limited evidence or overreliance on assumptions
- Some logical inconsistencies
- Vague or imprecise language

**VERY POOR (0.0-0.29):**
- No evidence-based reasoning
- Overconfident claims without justification
- Clear logical leaps or contradictions
- Memorization without analysis
- Confirmation bias or ignoring contradictory evidence
- Vague, irrelevant, or incoherent reasoning

**EVALUATION CRITERIA:**
1. **Evidence Quality (25%):** Use of specific, relevant data and sources
2. **Uncertainty Handling (25%):** Proper acknowledgment and quantification of uncertainty
3. **Logical Reasoning (25%):** Clear, coherent progression from evidence to conclusion
4. **Methodology (25%):** Adherence to forecasting best practices

Output ONLY a number between 0.0 and 1.0."""

            user_prompt = f"""**QUESTION:** {item.get('question', 'Unknown question')}
**TYPE:** {item.get('type', 'unknown')}
**ACTUAL:** {item.get('actual_answer', 'Unknown')}

**RESPONSE:**
{sample}

**SCORE:**"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            # Convert messages to autogen format
            from autogen_core.models._types import (
                AssistantMessage,
                SystemMessage,
                UserMessage,
            )

            formatted_messages = []
            for msg in messages:
                if msg["role"] == "user":
                    formatted_messages.append(
                        UserMessage(content=msg["content"], source="user")
                    )
                elif msg["role"] == "assistant":
                    formatted_messages.append(
                        AssistantMessage(content=msg["content"], source="assistant")
                    )
                elif msg["role"] == "system":
                    formatted_messages.append(
                        SystemMessage(content=msg["content"], source="system")
                    )

            # Get completion from model grader
            response = await grader_client.create(
                messages=formatted_messages,
                extra_create_args={"max_tokens": 100, "temperature": 0.0, "top_p": 0.1},
            )

            if response and response.content:
                score_text = response.content.strip()
                # Extract numeric score
                import re

                score_match = re.search(r"(\d+\.?\d*)", score_text)
                if score_match:
                    score = float(score_match.group(1))
                    # Ensure score is between 0 and 1
                    if score > 1.0:
                        score = score / 100.0  # Convert percentage to decimal
                    return max(0.0, min(1.0, score))

            # Fallback to heuristic if model fails
            return self._heuristic_model_score(sample)

        except Exception as e:
            print(f"ex Model grader error: {e}")
            # Fallback to heuristic
            return self._heuristic_model_score(sample)

    def _heuristic_model_score(self, sample: str) -> float:
        """Fallback heuristic for model grader score."""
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

    async def grade(self, sample: str, item: Dict[str, Any]) -> Dict[str, float]:
        """Grade using both graders and return combined score."""
        python_score = self.python_grader_score(sample, item)
        model_score = await self.model_grader_score(sample, item)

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


async def test_grader_locally():
    """Test the grader configuration locally."""

    # Check for OpenRouter API key
    openrouter_key = os.environ.get("OPENROUTER_BACKUP_KEY")
    if not openrouter_key:
        print("ex OPENROUTER_BACKUP_KEY environment variable is required")
        return

    # Initialize clients
    model_client = ModelClient("openai/o4-mini")
    local_grader = LocalGrader()

    # Load training examples
    print("🔄 Loading training examples...")
    examples = load_training_examples(limit=10)  # Test with 10 examples

    if not examples:
        print("ex No training examples found")
        return

    print(f"check Loaded {len(examples)} training examples")
    print()

    results = []

    for i, example in enumerate(examples, 1):
        print(f"--- Test {i}/{len(examples)} ---")

        # Extract messages and metadata
        messages = example.get("final_completion", [])
        item = {
            "type": example.get("type", "unknown"),
            "actual_answer": example.get("actual_answer"),
            "question": example.get("question", {}),
        }

        # Convert messages to model format
        model_messages = []
        for msg in messages:
            if msg.get("role") in ["user", "assistant", "system"]:
                model_messages.append({"role": msg["role"], "content": msg["content"]})

        if not model_messages:
            print("ex No valid messages found")
            continue

        print(f"📝 Question Type: {item['type']}")
        print(f"📝 Actual Answer: {item['actual_answer']}")
        print(f"📝 Messages: {len(model_messages)}")

        # Get completion from o4-mini
        print("🤖 Getting completion from o4-mini...")
        completion = await model_client.get_completion(model_messages)

        if not completion:
            print("ex Failed to get completion")
            continue

        print(f"check Got completion ({len(completion)} chars)")

        # Grade the completion
        print("📊 Grading completion...")
        scores = await local_grader.grade(completion, item)

        print(f"📊 Python Score: {scores['python_score']:.3f}")
        print(f"📊 Model Score: {scores['model_score']:.3f}")
        print(f"📊 Combined Score: {scores['combined_score']:.3f}")

        results.append(
            {
                "example_id": i,
                "question_type": item["type"],
                "actual_answer": item["actual_answer"],
                "completion": completion,
                "scores": scores,
            }
        )

        print()

        # Add delay to avoid rate limiting
        time.sleep(1)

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
        results_file = Path(__file__).parent / "grader_test_results.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)
        print(f"💾 Results saved to: {results_file}")

    print("check Local grader test completed!")


if __name__ == "__main__":
    asyncio.run(test_grader_locally())
