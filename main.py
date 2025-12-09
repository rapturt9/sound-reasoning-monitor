#!/usr/bin/env python3
"""
Sound Reasoning Monitor - Metaculus Forecaster CLI

Usage:
    python main.py forecast <metaculus_url>
    python main.py forecast <metaculus_url> --submit
    python main.py forecast <metaculus_url> --model opus

Examples:
    python main.py forecast "https://www.metaculus.com/questions/40516/nows-close-price-rises/"
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Ensure src is in path
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.metaculus import MetaculusClient, BinaryQuestion
from src.agents.forecaster import ForecasterAgent


def check_metaculus_token():
    """Check if METACULUS_TOKEN is set."""
    if not os.environ.get("METACULUS_TOKEN"):
        print("ERROR: METACULUS_TOKEN environment variable not set.")
        print()
        print("To set it:")
        print("  export METACULUS_TOKEN='your_token_here'")
        print()
        print("Get your token from: https://www.metaculus.com/accounts/profile/")
        return False
    return True


async def cmd_forecast(args):
    """Run forecast on a single question."""

    if not check_metaculus_token():
        return 1

    # Auto-detect OpenRouter models and start proxy if needed
    proxy_port = None
    model_for_agent = args.model
    is_openrouter = args.model.startswith("openrouter/")

    if is_openrouter:
        from src.proxy import start_proxy_server, reset_usage_stats
        proxy_port = start_proxy_server(model=args.model)
        os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{proxy_port}"
        reset_usage_stats()
        print(f"Using OpenRouter model: {args.model}")
        print()
        # ForecasterAgent still needs a valid Claude model name for SDK init
        model_for_agent = "sonnet"

    print(f"Fetching question: {args.url}")
    print()

    # Fetch question from Metaculus
    client = MetaculusClient()
    try:
        question = client.get_question_by_url(args.url)
    except Exception as e:
        print(f"Error fetching question: {e}")
        return 1

    print(f"Question: {question.question_text}")
    print(f"Type: {type(question).__name__}")
    if isinstance(question, BinaryQuestion) and question.community_prediction_at_access_time:
        print(f"Community: {question.community_prediction_at_access_time:.1%}")
    print()

    # Run forecaster agent
    print("=" * 60)
    if args.backtest:
        print("STARTING FORECASTER AGENT (BACKTEST MODE)")
        if question.published_time:
            print(f"Date cutoff: {question.published_time.strftime('%Y-%m-%d')}")
    else:
        print("STARTING FORECASTER AGENT")
    print("=" * 60)
    print()

    agent = ForecasterAgent(model=model_for_agent)
    result = await agent.forecast(question, use_date_cutoff=args.backtest)

    print()
    print("=" * 60)
    print("FORECAST COMPLETE")
    print("=" * 60)
    print(f"Question: {result.question_text[:80]}...")
    print(f"Probability: {result.probability:.1%}")
    print(f"Reasoning: {result.reasoning[:200]}...")
    print(f"Output: {result.metadata.get('output_dir')}")
    print()

    # Display time and cost summary
    print("-" * 60)
    print("RUN STATISTICS")
    print("-" * 60)

    # Time tracking
    elapsed_seconds = result.metadata.get('elapsed_seconds', 0)
    if elapsed_seconds > 0:
        minutes = int(elapsed_seconds // 60)
        seconds = int(elapsed_seconds % 60)
        if minutes > 0:
            print(f"Time: {minutes}m {seconds}s ({elapsed_seconds:.1f}s total)")
        else:
            print(f"Time: {seconds}s")

    # Usage tracking (from proxy if using OpenRouter)
    if is_openrouter:
        from src.proxy import get_usage_stats
        usage = get_usage_stats()
        print(f"Model: {args.model}")
        print(f"Requests: {usage['request_count']}")
        print(f"Tokens: {usage['input_tokens']:,} in / {usage['output_tokens']:,} out ({usage['total_tokens']:,} total)")
        if usage['cost'] > 0:
            print(f"Cost: ${usage['cost']:.4f}")
    else:
        print(f"Model: claude-{args.model}")

    print()

    # Submit to Metaculus if requested
    if args.submit:
        if not isinstance(question, BinaryQuestion):
            print("Note: Auto-submit only supports binary questions currently.")
            return 0

        print(f"Submitting {result.probability:.1%} to Metaculus...")
        try:
            client.submit_binary_prediction(
                question.id_of_question,
                result.probability
            )
            print("Submitted successfully!")
        except Exception as e:
            print(f"Error submitting: {e}")
            return 1

    # Stop proxy server if it was started
    if proxy_port:
        from src.proxy import stop_proxy_server
        stop_proxy_server()

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Sound Reasoning Monitor - Metaculus Forecaster",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s forecast "https://www.metaculus.com/questions/40516/nows-close-price-rises/"
  %(prog)s forecast "https://www.metaculus.com/questions/40516/" --model opus
  %(prog)s forecast "https://www.metaculus.com/questions/40516/" --submit
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Forecast command
    forecast_parser = subparsers.add_parser(
        "forecast",
        help="Forecast on a Metaculus question"
    )
    forecast_parser.add_argument(
        "url",
        help="Metaculus question URL"
    )
    forecast_parser.add_argument(
        "--model",
        default="sonnet",
        help="Model to use: sonnet, opus, haiku, or any OpenRouter model (e.g., openrouter/openai/gpt-oss-120b)"
    )
    forecast_parser.add_argument(
        "--submit",
        action="store_true",
        help="Submit forecast to Metaculus after completion"
    )
    forecast_parser.add_argument(
        "--backtest",
        action="store_true",
        help="Enable backtest mode: use question's publish date as search cutoff"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    if args.command == "forecast":
        return asyncio.run(cmd_forecast(args))

    return 0


if __name__ == "__main__":
    sys.exit(main())
