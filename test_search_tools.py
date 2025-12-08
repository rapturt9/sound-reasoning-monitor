#!/usr/bin/env python3
"""
Test script for the date-filtered search tools.

Tests the search functions independently with date cutoffs for backtesting.
"""

import asyncio
import os
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from src.tools.search import search_with_exa, search_with_asknews, search_with_perplexity


async def test_exa_search(date_cutoff: datetime = None):
    """Test Exa search with date cutoff."""
    print("=" * 60)
    print("Testing Exa Search")
    print("=" * 60)

    if not os.getenv("EXA_API_KEY"):
        print("SKIP: EXA_API_KEY not set")
        return

    query = "ServiceNow NOW stock price earnings Q3 2025"
    print(f"Query: {query}")
    if date_cutoff:
        print(f"Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}")

    result = await search_with_exa(
        query=query,
        num_results=3,
        date_cutoff=date_cutoff
    )
    print("\nResult:")
    print(result[:1000])
    if len(result) > 1000:
        print("...")


async def test_asknews_search(date_cutoff: datetime = None):
    """Test AskNews search with date cutoff."""
    print("\n" + "=" * 60)
    print("Testing AskNews Search")
    print("=" * 60)

    has_creds = bool(os.getenv("ASKNEWS_CLIENT_ID") and os.getenv("ASKNEWS_SECRET"))
    has_api_key = bool(os.getenv("ASKNEWS_API_KEY"))

    if not has_creds and not has_api_key:
        print("SKIP: AskNews credentials not set")
        return

    query = "ServiceNow earnings report"
    print(f"Query: {query}")
    if date_cutoff:
        print(f"Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}")

    result = await search_with_asknews(
        query=query,
        n_articles=3,
        date_cutoff=date_cutoff
    )
    print("\nResult:")
    print(result[:1000])
    if len(result) > 1000:
        print("...")


async def test_perplexity_search(date_cutoff: datetime = None):
    """Test Perplexity search (no strict date cutoff)."""
    print("\n" + "=" * 60)
    print("Testing Perplexity Search")
    print("=" * 60)

    # Perplexity uses OpenRouter or direct API
    has_key = bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("PERPLEXITY_API_KEY"))

    if not has_key:
        print("SKIP: Perplexity/OpenRouter API key not set")
        return

    query = "What was ServiceNow stock price on October 30, 2025?"
    print(f"Query: {query}")
    if date_cutoff:
        print(f"Date context: {date_cutoff.strftime('%Y-%m-%d')}")

    result = await search_with_perplexity(
        query=query,
        date_cutoff=date_cutoff
    )
    print("\nResult:")
    print(result[:1000])
    if len(result) > 1000:
        print("...")


async def main():
    print("=" * 60)
    print("SEARCH TOOLS TEST - DATE CUTOFF SUPPORT")
    print("=" * 60)
    print()

    # Define backtest cutoff
    cutoff = datetime(2025, 10, 30, tzinfo=timezone.utc)

    # Test 1: Exa with no date cutoff (live mode)
    print("\n### TEST 1: Exa Search - Live Mode (No Date Cutoff) ###")
    await test_exa_search()

    # Test 2: Exa with date cutoff (backtest mode)
    print("\n\n### TEST 2: Exa Search - Backtest Mode (October 30, 2025 Cutoff) ###")
    await test_exa_search(date_cutoff=cutoff)

    # Test 3: AskNews with date cutoff
    print("\n\n### TEST 3: AskNews - Backtest Mode (October 30, 2025 Cutoff) ###")
    await test_asknews_search(date_cutoff=cutoff)

    # Test 4: Perplexity with date context
    print("\n\n### TEST 4: Perplexity - With Date Context (October 30, 2025) ###")
    await test_perplexity_search(date_cutoff=cutoff)

    print("\n" + "=" * 60)
    print("TESTS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
