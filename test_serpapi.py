"""
Test script for search APIs.
Tests SerpAPI (Google Trends, Light Search) and Exa functionality.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def test_serpapi_trends():
    """Test Google Trends via SerpAPI."""
    from serpapi import GoogleSearch

    print("=" * 60)
    print("Testing SerpAPI Trends")
    print("=" * 60)

    api_key = os.getenv("SERP_API_KEY")
    if not api_key:
        print("ERROR: SERP_API_KEY not set")
        return False

    # Test 1: TIMESERIES (Interest over time)
    print("\n--- Test 1: TIMESERIES ---")
    try:
        params = {
            "engine": "google_trends",
            "q": "artificial intelligence",
            "date": "today 3-m",
            "api_key": api_key,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"FAILED: {results['error']}")
            return False

        if "interest_over_time" in results:
            timeline = results["interest_over_time"].get("timeline_data", [])
            print(f"Got {len(timeline)} data points")
            if timeline:
                print(f"First: {timeline[0].get('date')}")
                print(f"Last: {timeline[-1].get('date')}")
            print("PASSED")
        else:
            print(f"WARNING: No interest_over_time data. Keys: {list(results.keys())}")
    except Exception as e:
        print(f"FAILED: {e}")
        return False

    # Test 2: RELATED_QUERIES
    print("\n--- Test 2: RELATED_QUERIES ---")
    try:
        params = {
            "engine": "google_trends",
            "q": "bitcoin",
            "data_type": "RELATED_QUERIES",
            "api_key": api_key,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"FAILED: {results['error']}")
            return False

        if "related_queries" in results:
            related = results["related_queries"]
            rising = related.get("rising", [])
            top = related.get("top", [])
            print(f"Rising queries: {len(rising)}")
            print(f"Top queries: {len(top)}")
            if rising:
                print(f"Sample rising: {rising[0].get('query')}")
            if top:
                print(f"Sample top: {top[0].get('query')}")
            print("PASSED")
        else:
            print(f"WARNING: No related_queries data. Keys: {list(results.keys())}")
    except Exception as e:
        print(f"FAILED: {e}")
        return False

    # Test 3: Compare multiple terms
    print("\n--- Test 3: Compare Multiple Terms ---")
    try:
        params = {
            "engine": "google_trends",
            "q": "bitcoin,ethereum,solana",
            "date": "today 12-m",
            "api_key": api_key,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"FAILED: {results['error']}")
            return False

        if "interest_over_time" in results:
            timeline = results["interest_over_time"].get("timeline_data", [])
            if timeline:
                sample = timeline[-1]
                values = sample.get("values", [])
                print(f"Comparing {len(values)} terms")
                for v in values:
                    print(f"  - {v.get('query')}: {v.get('value')}")
            print("PASSED")
        else:
            print(f"WARNING: No interest_over_time data. Keys: {list(results.keys())}")
    except Exception as e:
        print(f"FAILED: {e}")
        return False

    return True


def test_serpapi_search():
    """Test Google Light Search via SerpAPI."""
    from serpapi import GoogleSearch

    print("\n" + "=" * 60)
    print("Testing SerpAPI Light Search")
    print("=" * 60)

    api_key = os.getenv("SERP_API_KEY")
    if not api_key:
        print("ERROR: SERP_API_KEY not set")
        return False

    # Test 1: Basic search
    print("\n--- Test 1: Basic Search ---")
    try:
        params = {
            "engine": "google_light",
            "q": "Federal Reserve interest rates 2024",
            "api_key": api_key,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"FAILED: {results['error']}")
            return False

        organic = results.get("organic_results", [])
        print(f"Got {len(organic)} organic results")
        if organic:
            print(f"First result: {organic[0].get('title')}")

        related_q = results.get("related_questions", [])
        print(f"Related questions: {len(related_q)}")

        related_s = results.get("related_searches", [])
        print(f"Related searches: {len(related_s)}")

        print("PASSED")
    except Exception as e:
        print(f"FAILED: {e}")
        return False

    # Test 2: Search with location
    print("\n--- Test 2: Search with Location ---")
    try:
        params = {
            "engine": "google_light",
            "q": "coffee shops",
            "location": "Austin, Texas, United States",
            "num": 5,
            "api_key": api_key,
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"FAILED: {results['error']}")
            return False

        organic = results.get("organic_results", [])
        print(f"Got {len(organic)} organic results")
        if organic:
            for i, r in enumerate(organic[:3], 1):
                print(f"  {i}. {r.get('title')}")
        print("PASSED")
    except Exception as e:
        print(f"FAILED: {e}")
        return False

    return True


def test_exa_search():
    """Test Exa semantic search."""
    print("\n" + "=" * 60)
    print("Testing Exa Search")
    print("=" * 60)

    api_key = os.getenv("EXA_API_KEY")
    if not api_key:
        print("SKIPPED: EXA_API_KEY not set")
        return None

    try:
        from exa_py import Exa

        client = Exa(api_key=api_key)

        # Test 1: Basic search
        print("\n--- Test 1: Basic Semantic Search ---")
        results = client.search(
            query="latest developments in artificial intelligence",
            num_results=5,
            type="auto",
        )

        print(f"Got {len(results.results)} results")
        if results.results:
            for i, r in enumerate(results.results[:3], 1):
                print(f"  {i}. {r.title}")
        print("PASSED")

        # Test 2: News category search
        print("\n--- Test 2: News Category Search ---")
        results = client.search(
            query="Federal Reserve interest rates",
            num_results=5,
            type="auto",
            category="news",
        )

        print(f"Got {len(results.results)} news results")
        if results.results:
            for i, r in enumerate(results.results[:3], 1):
                pub_date = getattr(r, 'published_date', 'N/A')
                print(f"  {i}. {r.title} ({pub_date})")
        print("PASSED")

        # Test 3: Search with date filter (for backtesting)
        print("\n--- Test 3: Search with Date Filter ---")
        results = client.search(
            query="climate change policy",
            num_results=5,
            type="auto",
            end_published_date="2024-06-01T00:00:00.000Z",  # Only results before June 2024
        )

        print(f"Got {len(results.results)} results (filtered to before 2024-06-01)")
        if results.results:
            for i, r in enumerate(results.results[:3], 1):
                pub_date = getattr(r, 'published_date', 'N/A')
                print(f"  {i}. {r.title} ({pub_date})")
        print("PASSED")

        return True

    except Exception as e:
        print(f"FAILED: {e}")
        return False


def main():
    """Run all tests."""
    print("\nSearch APIs Test Suite")
    print("=" * 60)

    results = {}

    # SerpAPI Tests
    serp_key = os.getenv("SERP_API_KEY")
    if serp_key:
        print(f"SERP_API_KEY found: {serp_key[:10]}...")
        results["Trends API"] = test_serpapi_trends()
        results["Light Search API"] = test_serpapi_search()
    else:
        print("SERP_API_KEY not found - skipping SerpAPI tests")
        results["Trends API"] = None
        results["Light Search API"] = None

    # Exa Tests
    exa_key = os.getenv("EXA_API_KEY")
    if exa_key:
        print(f"\nEXA_API_KEY found: {exa_key[:10]}...")
    results["Exa Search"] = test_exa_search()

    # Print results
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    for name, result in results.items():
        if result is None:
            status = "SKIPPED"
        elif result:
            status = "PASSED"
        else:
            status = "FAILED"
        print(f"{name}: {status}")

    passed = sum(1 for r in results.values() if r is True)
    skipped = sum(1 for r in results.values() if r is None)
    failed = sum(1 for r in results.values() if r is False)

    print(f"\nTotal: {passed} passed, {failed} failed, {skipped} skipped")


if __name__ == "__main__":
    main()
