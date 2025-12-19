#!/usr/bin/env python3
"""
Quick test of the forecaster with fast settings:
- max_turns = 2
- monitor_max_iterations = 1

This is useful for testing prompt changes without waiting for full forecasts.
"""

import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.metaculus import MetaculusClient
from src.agents.orchestrator import ForecasterAgent


async def main():
    print("=" * 70)
    print("FAST FORECASTER TEST")
    print("Settings: max_turns=2, monitor_max_iterations=1")
    print("=" * 70)
    print()

    # Use a simple binary question for testing
    test_url = "https://www.metaculus.com/questions/578/human-extinction-by-2100/"

    print(f"Fetching question: {test_url}")
    print()

    # Fetch question
    client = MetaculusClient()
    try:
        question = client.get_question_by_url(test_url)
    except Exception as e:
        print(f"Error fetching question: {e}")
        return 1

    print(f"Question: {question.question_text}")
    print(f"Type: {type(question).__name__}")
    print()

    # Create agent with fast settings
    print("Creating ForecasterAgent with fast settings...")
    agent = ForecasterAgent(
        model="sonnet",
        save_artifacts=True,
        monitor_enabled=True,
        monitor_max_iterations=1,  # Only 1 critique iteration
        max_turns=2,  # Only 2 conversation turns
        search_mode="websearch",
    )

    print()
    print("=" * 70)
    print("STARTING FORECAST")
    print("=" * 70)
    print()

    # Run forecast (dry run - no submission to Metaculus)
    result = await agent.run(
        question,
        use_date_cutoff=False,
        dry_run=True  # Don't actually submit
    )

    print()
    print("=" * 70)
    print("FORECAST COMPLETE")
    print("=" * 70)
    print(f"Probability: {result.probability:.1%}")
    print(f"Output: {result.metadata.get('output_dir')}")

    # Display time
    elapsed_seconds = result.metadata.get('elapsed_seconds', 0)
    if elapsed_seconds > 0:
        minutes = int(elapsed_seconds // 60)
        seconds = int(elapsed_seconds % 60)
        print(f"Time: {minutes}m {seconds}s")

    print()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
