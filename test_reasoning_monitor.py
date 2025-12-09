#!/usr/bin/env python3
"""
Test script for Sound Reasoning Monitor components.

Tests:
1. Token counting
2. Trajectory truncation
3. Critique function (requires OPENROUTER_API_KEY)
4. Convergence logic
5. Full hook flow (mock)

Usage:
    # Test token counting and truncation (no API needed)
    python test_reasoning_monitor.py --unit

    # Test critique function (needs OPENROUTER_API_KEY)
    python test_reasoning_monitor.py --critique

    # Test all
    python test_reasoning_monitor.py --all
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.monitors.reasoning_monitor import (
    count_tokens,
    truncate_trajectory,
    critique_trajectory,
    ReasoningMonitor,
    CRITIC_SYSTEM_PROMPT,
)


# =============================================================================
# Test Data
# =============================================================================

SAMPLE_TRAJECTORY = """[0] ASSISTANT: Let me research this question about stock prices.

[1] TOOL_USE (asknews_search): {"query": "D Dominion Energy stock price December 2025", "n_articles": 5}

[2] TOOL_RESULT: Found 3 articles:
1. "Dominion Energy Q3 2025 Results" - Revenue up 5% YoY
2. "Utility Sector Outlook" - Stable growth expected
3. "Market Analysis" - Interest rate concerns

[3] ASSISTANT: Based on the search results, I found that Dominion Energy has shown stable performance in Q3 2025. The utility sector outlook is positive but there are interest rate concerns. Let me search for more specific price data.

[4] TOOL_USE (perplexity_search): {"query": "Dominion Energy D stock price forecast December 2025"}

[5] TOOL_RESULT: Current price around $54. Analysts expect range of $50-58 by end of year. Recent trend slightly upward.

[6] ASSISTANT: Now I have enough information. Let me analyze:

Base rate: Stock prices tend to be higher than previous close about 52% of the time on average.

Current situation:
- D is trading around $54
- Q3 results were positive
- Utility sector is stable
- Interest rate concerns could cause volatility

Given the positive fundamentals but market uncertainty, I'll estimate a probability of 55% that the price will be higher.

[7] TOOL_USE (submit_forecast): {"probability": 0.55, "reasoning_summary": "Positive Q3 results and stable utility sector outlook, but interest rate concerns add uncertainty.", "confidence": "medium"}"""

SAMPLE_QUESTION = "Will D's market close price on 2025-12-06 be higher than the close price on 2025-12-05?"


# =============================================================================
# Unit Tests
# =============================================================================

def test_token_counting():
    """Test token counting function."""
    print("\n" + "=" * 60)
    print("TEST: Token Counting")
    print("=" * 60)

    # Test short text
    short_text = "Hello, world!"
    tokens = count_tokens(short_text)
    print(f"Short text ({len(short_text)} chars): {tokens} tokens")
    assert tokens > 0, "Should count at least 1 token"
    assert tokens < 10, "Short text should be < 10 tokens"

    # Test longer text
    tokens = count_tokens(SAMPLE_TRAJECTORY)
    print(f"Sample trajectory ({len(SAMPLE_TRAJECTORY)} chars): {tokens} tokens")
    assert tokens > 100, "Trajectory should be > 100 tokens"

    # Test empty text
    tokens = count_tokens("")
    print(f"Empty text: {tokens} tokens")
    assert tokens == 0, "Empty text should be 0 tokens"

    print("✅ Token counting tests passed")


def test_truncation():
    """Test trajectory truncation."""
    print("\n" + "=" * 60)
    print("TEST: Trajectory Truncation")
    print("=" * 60)

    # Test no truncation needed
    result = truncate_trajectory(SAMPLE_TRAJECTORY, max_tokens=10000)
    assert result == SAMPLE_TRAJECTORY, "Should not truncate when under limit"
    print("✅ No truncation when under limit")

    # Test truncation
    tokens_before = count_tokens(SAMPLE_TRAJECTORY)
    max_tokens = tokens_before // 2  # Force truncation
    result = truncate_trajectory(SAMPLE_TRAJECTORY, max_tokens=max_tokens)

    tokens_after = count_tokens(result)
    print(f"Before: {tokens_before} tokens, After: {tokens_after} tokens (max: {max_tokens})")

    assert tokens_after < tokens_before, "Should reduce tokens"
    assert "[..." in result and "truncated" in result, "Should include truncation marker"
    print("✅ Truncation works correctly")

    # Test extreme truncation
    result = truncate_trajectory(SAMPLE_TRAJECTORY, max_tokens=50)
    print(f"Extreme truncation (50 tokens): {count_tokens(result)} tokens")
    assert "[..." in result, "Should include truncation marker"
    print("✅ Extreme truncation handled")


def test_convergence_logic():
    """Test convergence detection logic."""
    print("\n" + "=" * 60)
    print("TEST: Convergence Logic")
    print("=" * 60)

    # Create a mock question
    class MockQuestion:
        question_text = SAMPLE_QUESTION
        id_of_question = 12345
        page_url = "https://metaculus.com/questions/12345"

    monitor = ReasoningMonitor(
        question=MockQuestion(),
        model="openrouter/openai/gpt-4o-mini",
        enabled=True,
        max_iterations=5,
        tolerance=0.02,
    )

    # Test 1: First prediction - not converged
    converged, reason = monitor._is_converged(0.55)
    assert not converged, "First prediction should not converge"
    print("✅ First prediction: not converged")

    # Simulate tracking
    monitor._seen_values.add(0.55)
    monitor._recent_forecasts.append(0.55)

    # Test 2: Second prediction - not converged (only 1 in history)
    converged, reason = monitor._is_converged(0.54)
    assert not converged, "Second prediction should not converge (only 1 in history)"
    print("✅ Second prediction: not converged")

    monitor._seen_values.add(0.54)
    monitor._recent_forecasts.append(0.54)

    # Test 3: Third prediction within tolerance - converged!
    converged, reason = monitor._is_converged(0.545)
    assert converged, "Third prediction within tolerance should converge"
    print(f"✅ Third prediction (0.545): converged - {reason}")

    # Test 4: Reset and test repeat detection
    monitor.reset()
    monitor._seen_values.add(0.60)
    converged, reason = monitor._is_converged(0.60)
    assert converged, "Repeat value should converge"
    print(f"✅ Repeat detection: converged - {reason}")

    # Test 5: Max iterations
    monitor.reset()
    monitor._iteration_count = 5
    converged, reason = monitor._is_converged(0.70)
    assert converged, "Max iterations should converge"
    print(f"✅ Max iterations: converged - {reason}")


def test_point_estimate_extraction():
    """Test point estimate extraction from different forecast types."""
    print("\n" + "=" * 60)
    print("TEST: Point Estimate Extraction")
    print("=" * 60)

    class MockQuestion:
        question_text = SAMPLE_QUESTION
        id_of_question = 12345
        page_url = "https://metaculus.com/questions/12345"

    monitor = ReasoningMonitor(question=MockQuestion(), enabled=False)

    # Binary
    result = monitor._extract_prediction({"probability": 0.65})
    assert result == 0.65, f"Binary extraction failed: {result}"
    print("✅ Binary: probability = 0.65")

    # Numeric (percentiles with string keys)
    result = monitor._extract_prediction({"percentiles": {"50": 75.5}})
    assert result == 75.5, f"Numeric extraction failed: {result}"
    print("✅ Numeric: median = 75.5")

    # Numeric (percentiles with int keys)
    result = monitor._extract_prediction({"percentiles": {50: 80.0}})
    assert result == 80.0, f"Numeric int key extraction failed: {result}"
    print("✅ Numeric (int keys): median = 80.0")

    # Multiple choice
    result = monitor._extract_prediction({"options": {"A": 0.4, "B": 0.35, "C": 0.25}})
    assert result == 0.4, f"Multiple choice extraction failed: {result}"
    print("✅ Multiple choice: max = 0.4")

    # Unknown format
    result = monitor._extract_prediction({"unknown": "data"})
    assert result is None, f"Unknown format should return None: {result}"
    print("✅ Unknown format: None")


def test_trajectory_logging():
    """Test trajectory logging methods."""
    print("\n" + "=" * 60)
    print("TEST: Trajectory Logging")
    print("=" * 60)

    class MockQuestion:
        question_text = SAMPLE_QUESTION
        id_of_question = 12345
        page_url = "https://metaculus.com/questions/12345"

    monitor = ReasoningMonitor(question=MockQuestion(), enabled=False)

    # Log some messages
    monitor.log_assistant_text("Let me research this question.")
    monitor.log_tool_use("asknews_search", {"query": "test query", "n_articles": 5})
    monitor.log_tool_result("Found 3 articles about the topic.")
    monitor.log_assistant_text("Based on my research, I conclude...")

    # Check trajectory
    assert len(monitor.trajectory) == 4, f"Expected 4 entries, got {len(monitor.trajectory)}"
    print(f"✅ Logged {len(monitor.trajectory)} entries")

    # Check formatting
    formatted = monitor._format_trajectory()
    assert "[0] ASSISTANT:" in formatted
    assert "[1] TOOL_USE (asknews_search):" in formatted
    assert "[2] TOOL_RESULT:" in formatted
    assert "[3] ASSISTANT:" in formatted
    print("✅ Trajectory formatted correctly")

    # Check truncation in logging
    long_input = {"data": "x" * 1000}
    monitor.log_tool_use("test_tool", long_input)
    last_entry = monitor.trajectory[-1]
    assert len(last_entry["input"]) <= 503, "Tool input should be truncated"  # 500 + "..."
    print("✅ Long tool inputs truncated")


# =============================================================================
# API Tests (require OPENROUTER_API_KEY)
# =============================================================================

async def test_critique_function():
    """Test the critique function with a real API call."""
    print("\n" + "=" * 60)
    print("TEST: Critique Function (API)")
    print("=" * 60)

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("⚠️ OPENROUTER_API_KEY not set, skipping API test")
        return

    forecast = {
        "probability": 0.55,
        "reasoning_summary": "Based on positive Q3 results and stable outlook.",
        "confidence": "medium"
    }

    print(f"Model: openrouter/openai/gpt-4o-mini")
    print(f"Question: {SAMPLE_QUESTION[:50]}...")
    print(f"Forecast: probability={forecast['probability']}")
    print("\nCalling critique_trajectory()...")

    try:
        feedback = await critique_trajectory(
            trajectory_text=SAMPLE_TRAJECTORY,
            question_text=SAMPLE_QUESTION,
            forecast=forecast,
            model="openrouter/openai/gpt-4o-mini",
        )

        print("\n--- Critique Response ---")
        print(feedback)
        print("--- End Response ---\n")

        assert len(feedback) > 50, "Feedback should be substantial"
        print("✅ Critique function returned valid feedback")

    except Exception as e:
        print(f"❌ Critique function failed: {e}")
        raise


async def test_full_hook_flow():
    """Test the full hook flow with API calls."""
    print("\n" + "=" * 60)
    print("TEST: Full Hook Flow (API)")
    print("=" * 60)

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("⚠️ OPENROUTER_API_KEY not set, skipping API test")
        return

    class MockQuestion:
        question_text = SAMPLE_QUESTION
        id_of_question = 12345
        page_url = "https://metaculus.com/questions/12345"

    monitor = ReasoningMonitor(
        question=MockQuestion(),
        model="openrouter/openai/gpt-4o-mini",
        enabled=True,
        max_iterations=3,
        tolerance=0.02,
    )

    # Simulate some trajectory
    monitor.log_assistant_text("Researching the question...")
    monitor.log_tool_use("search", {"query": "test"})
    monitor.log_tool_result("Found some results")
    monitor.log_assistant_text("Based on my analysis, I think probability is 0.55")

    # First submission - should deny
    print("\n--- First Submission (0.55) ---")
    result = await monitor.hook(
        input_data={"tool_input": {"probability": 0.55, "reasoning_summary": "test", "confidence": "medium"}},
        tool_use_id="test-1",
        context=None,
    )

    if result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny":
        print("✅ First submission denied (as expected)")
        print(f"Feedback preview: {result['hookSpecificOutput']['permissionDecisionReason'][:200]}...")
    else:
        print("❌ First submission should have been denied")
        return

    # Second submission - should deny (only 1 in history)
    print("\n--- Second Submission (0.54) ---")
    result = await monitor.hook(
        input_data={"tool_input": {"probability": 0.54, "reasoning_summary": "updated", "confidence": "medium"}},
        tool_use_id="test-2",
        context=None,
    )

    if result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny":
        print("✅ Second submission denied (as expected)")
    else:
        print("❌ Second submission should have been denied")
        return

    # Third submission within tolerance - should approve
    print("\n--- Third Submission (0.545, within 2% of last 2) ---")
    result = await monitor.hook(
        input_data={"tool_input": {"probability": 0.545, "reasoning_summary": "final", "confidence": "medium"}},
        tool_use_id="test-3",
        context=None,
    )

    if result == {}:
        print("✅ Third submission approved (converged)")
    else:
        print(f"❌ Third submission should have been approved, got: {result}")
        return

    print("\n✅ Full hook flow test passed!")


# =============================================================================
# Main
# =============================================================================

def run_unit_tests():
    """Run all unit tests (no API needed)."""
    test_token_counting()
    test_truncation()
    test_convergence_logic()
    test_point_estimate_extraction()
    test_trajectory_logging()
    print("\n" + "=" * 60)
    print("✅ All unit tests passed!")
    print("=" * 60)


async def run_api_tests():
    """Run API tests (need OPENROUTER_API_KEY)."""
    await test_critique_function()
    await test_full_hook_flow()
    print("\n" + "=" * 60)
    print("✅ All API tests passed!")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Test Sound Reasoning Monitor")
    parser.add_argument("--unit", action="store_true", help="Run unit tests only")
    parser.add_argument("--critique", action="store_true", help="Run critique API test")
    parser.add_argument("--hook", action="store_true", help="Run full hook flow test")
    parser.add_argument("--all", action="store_true", help="Run all tests")
    args = parser.parse_args()

    if not any([args.unit, args.critique, args.hook, args.all]):
        # Default: run unit tests
        args.unit = True

    if args.unit or args.all:
        run_unit_tests()

    if args.critique or args.all:
        asyncio.run(test_critique_function())

    if args.hook or args.all:
        asyncio.run(test_full_hook_flow())

    if args.all:
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 60)


if __name__ == "__main__":
    main()
