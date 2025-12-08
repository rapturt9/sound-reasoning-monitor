#!/usr/bin/env python3
"""
Test script for the Metaculus Forecaster.

Loads environment variables from .env and runs a forecast on a test question.
Date cutoffs are automatically derived from question.published_time.

Usage:
    python test_forecast.py              # Run first question
    python test_forecast.py -n 5         # Run first 5 questions
    python test_forecast.py -n 10        # Run all 10 questions
    python test_forecast.py --url "..."  # Run specific URL
"""

import argparse
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.metaculus import MetaculusClient, BinaryQuestion
from src.agents.forecaster import ForecasterAgent


# 10 random resolved questions from minibench-2025-11-24 tournament
MINIBENCH_QUESTIONS = [
    "https://www.metaculus.com/questions/40819/will-community-prediction-rise-for-white-house-revoke-media-credentials-for-2-outlets-in-2025/",
    "https://www.metaculus.com/questions/40844/will-community-prediction-rise-for-us-bailout-argentina-2025/",
    "https://www.metaculus.com/questions/40824/higs-close-price-rises/",
    "https://www.metaculus.com/questions/40812/rjfs-close-price-rises/",
    "https://www.metaculus.com/questions/40825/ds-close-price-rises/",
    "https://www.metaculus.com/questions/40803/will-community-prediction-rise-for-openai-tops-chatbot-arena-at-end-2025/",
    "https://www.metaculus.com/questions/40841/will-community-prediction-rise-for-argentinas-yoy-inflation-below-30-for-december-2025/",
    "https://www.metaculus.com/questions/40826/dovs-close-price-rises/",
    "https://www.metaculus.com/questions/40839/will-community-prediction-rise-for-will-elon-musk-be-worlds-richest-person-on-dec-31-2025/",
    "https://www.metaculus.com/questions/40807/will-community-prediction-rise-for-french-protest-with-600k-participants-before-2026/",
]


async def run_forecast(url: str, model: str, client: MetaculusClient, question_num: int = None, total: int = None):
    """Run a single forecast and return the result."""
    prefix = f"[{question_num}/{total}] " if question_num else ""

    print("=" * 60)
    print(f"{prefix}FETCHING QUESTION")
    print("=" * 60)
    print(f"URL: {url}")

    try:
        question = client.get_question_by_url(url)
    except Exception as e:
        print(f"Error fetching question: {e}")
        return None

    print(f"Question: {question.question_text}")
    print(f"Type: {type(question).__name__}")
    if isinstance(question, BinaryQuestion) and question.community_prediction_at_access_time:
        print(f"Community Prediction: {question.community_prediction_at_access_time:.1%}")
    if question.published_time:
        print(f"Published: {question.published_time.strftime('%Y-%m-%d')}")
    print()

    print("=" * 60)
    print(f"{prefix}STARTING FORECASTER AGENT")
    print("=" * 60)
    print()

    agent = ForecasterAgent(model=model)
    result = await agent.forecast(question)

    print()
    print("=" * 60)
    print(f"{prefix}FORECAST RESULT")
    print("=" * 60)
    print(f"Probability: {result.probability:.1%}")
    print(f"Reasoning: {result.reasoning}")
    print(f"Output Dir: {result.metadata.get('output_dir')}")
    if result.metadata.get('date_cutoff'):
        print(f"Date Cutoff: {result.metadata.get('date_cutoff')}")
    print()

    return result


async def main():
    parser = argparse.ArgumentParser(description="Test the Metaculus Forecaster")
    parser.add_argument(
        "--url",
        help="Specific Metaculus question URL to test (overrides -n)"
    )
    parser.add_argument(
        "-n", "--num-questions",
        type=int,
        default=1,
        help="Number of questions to run from MINIBENCH_QUESTIONS (default: 1)"
    )
    parser.add_argument(
        "--model",
        default="sonnet",
        choices=["sonnet", "opus", "haiku"],
        help="Model to use (default: sonnet)"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("METACULUS FORECASTER TEST")
    print("=" * 60)
    print()

    client = MetaculusClient()
    results = []

    if args.url:
        # Run single specific URL
        result = await run_forecast(args.url, args.model, client)
        if result:
            results.append(result)
    else:
        # Run N questions from the list
        n = min(args.num_questions, len(MINIBENCH_QUESTIONS))
        print(f"Running {n} question(s) from minibench-2025-11-24 tournament\n")

        for i, url in enumerate(MINIBENCH_QUESTIONS[:n], 1):
            result = await run_forecast(url, args.model, client, i, n)
            if result:
                results.append(result)

            if i < n:
                print("\n" + "=" * 60 + "\n")

    # Summary if multiple questions
    if len(results) > 1:
        print("\n" + "=" * 60)
        print("SUMMARY")
        print("=" * 60)
        for i, r in enumerate(results, 1):
            print(f"{i}. {r.probability:.1%} - {r.reasoning[:60]}...")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
