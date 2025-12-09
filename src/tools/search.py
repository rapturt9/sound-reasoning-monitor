"""
Search tools with date cutoff support for backtesting.

These MCP tools wrap Exa and AskNews to support date-filtered searches
for fair backtesting of forecasts.
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from claude_agent_sdk import tool, create_sdk_mcp_server


# =============================================================================
# SerpAPI Configuration - Enable/disable specific engines
# =============================================================================
SERPAPI_ENGINES = {
    "google_trends": True,      # Google Trends (interest over time, related queries)
}


# =============================================================================
# Core Search Functions (can be tested independently)
# =============================================================================

async def search_with_asknews(
    query: str,
    n_articles: int = 10,
    historical: bool = True,
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
) -> str:
    """
    Search using AskNews API with date cutoff support.

    Args:
        query: Search query
        n_articles: Number of articles
        historical: Whether to search historical archive
        date_cutoff: Maximum date for results (for backtesting)
        output_dir: Directory to save results

    Returns:
        Formatted news articles as markdown
    """
    if not query:
        return "Error: query is required"

    client_id = os.getenv("ASKNEWS_CLIENT_ID")
    client_secret = os.getenv("ASKNEWS_SECRET")

    if not client_id or not client_secret:
        return "Error: AskNews credentials not set. Need ASKNEWS_CLIENT_ID and ASKNEWS_SECRET environment variables"

    try:
        from asknews_sdk import AsyncAskNewsSDK

        cutoff_timestamp = int(date_cutoff.timestamp()) if date_cutoff else None

        async with AsyncAskNewsSDK(
            client_id=client_id,
            client_secret=client_secret,
            scopes=set(["news"]),
        ) as ask:
            search_params = {
                "query": query,
                "n_articles": n_articles,
                "return_type": "both",
            }

            if cutoff_timestamp:
                # For backtesting: set end_timestamp to cutoff and start to 160 days before
                # (AskNews limits time range to 160 days max)
                search_params["end_timestamp"] = cutoff_timestamp
                start_timestamp = cutoff_timestamp - (160 * 24 * 60 * 60)
                search_params["start_timestamp"] = start_timestamp
                # Use 'nl' method for historical searching
                search_params["method"] = "nl"
                # IMPORTANT: historical=True is required to search the archive database
                # Without it, AskNews only searches the hot 48-hour database
                search_params["historical"] = True
            else:
                if historical:
                    search_params["strategy"] = "news knowledge"
                    search_params["historical"] = True
                else:
                    search_params["strategy"] = "latest news"

            response = await ask.news.search_news(**search_params)
            articles = response.as_dicts

        # Format results
        formatted = f"## AskNews Search Results for: {query}\n\n"
        if date_cutoff:
            formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

        if not articles:
            formatted += "No articles found.\n"
        else:
            sorted_articles = sorted(articles, key=lambda x: x.pub_date, reverse=True)
            for i, article in enumerate(sorted_articles[:n_articles], 1):
                pub_date = article.pub_date.strftime("%B %d, %Y")
                formatted += f"### {i}. {article.eng_title}\n"
                formatted += f"**Published**: {pub_date}\n"
                formatted += f"**Source**: [{article.source_id}]({article.article_url})\n"
                formatted += f"**Summary**: {article.summary}\n\n"

        # Save to file if output_dir specified
        if output_dir:
            search_file = output_dir / "research" / f"asknews_search_{datetime.now().strftime('%H%M%S')}.md"
            search_file.parent.mkdir(parents=True, exist_ok=True)
            search_file.write_text(formatted)

        return formatted

    except Exception as e:
        return f"AskNews search error: {str(e)}"


async def search_with_perplexity(
    query: str,
    max_results: int = 10,
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
) -> str:
    """
    Search using Perplexity Search API with date filtering support.

    Uses the Perplexity Search API endpoint which supports strict date filtering
    via last_updated_before_filter parameter.

    Args:
        query: Search query
        max_results: Number of results to return (default 10)
        date_cutoff: Maximum last-updated date for results (for backtesting)
        output_dir: Directory to save results

    Returns:
        Formatted search results as markdown
    """
    import httpx

    if not query:
        return "Error: query is required"

    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        return "Error: PERPLEXITY_API_KEY not set"

    try:
        # Build request payload
        payload = {
            "query": query,
            "max_results": max_results,
        }

        # Add date filter for backtesting (uses last_updated_before_filter)
        # Format: %m/%d/%Y (e.g., "3/15/2024")
        if date_cutoff:
            payload["last_updated_before_filter"] = date_cutoff.strftime("%m/%d/%Y")

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.perplexity.ai/search",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        # Format results
        formatted = f"## Perplexity Search Results for: {query}\n\n"
        if date_cutoff:
            formatted += f"*Date cutoff (last_updated_before): {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

        results = data.get("results", [])
        if not results:
            formatted += "No results found.\n"
        else:
            for i, result in enumerate(results[:max_results], 1):
                title = result.get("title", "Untitled")
                url = result.get("url", "")
                snippet = result.get("snippet", "")
                pub_date = result.get("date", "Unknown")
                last_updated = result.get("last_updated", "Unknown")

                formatted += f"### {i}. {title}\n"
                formatted += f"**URL**: {url}\n"
                formatted += f"**Published**: {pub_date}\n"
                formatted += f"**Last Updated**: {last_updated}\n"
                if snippet:
                    formatted += f"**Snippet**: {snippet}\n"
                formatted += "\n"

        # Save to file if output_dir specified
        if output_dir:
            search_file = output_dir / "research" / f"perplexity_search_{datetime.now().strftime('%H%M%S')}.md"
            search_file.parent.mkdir(parents=True, exist_ok=True)
            search_file.write_text(formatted)

        return formatted

    except httpx.HTTPStatusError as e:
        return f"Perplexity API error: {e.response.status_code} - {e.response.text}"
    except Exception as e:
        return f"Perplexity search error: {str(e)}"


# =============================================================================
# MCP Tools Factory (wraps core functions for Claude SDK)
# =============================================================================

def create_search_mcp_tools(
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
):
    """
    Create MCP search tools with optional date cutoff for backtesting.

    Args:
        date_cutoff: Maximum date for search results (for backtesting).
                    If None, uses current date.
        output_dir: Directory to save search results (optional)

    Returns:
        List of MCP tool functions
    """

    # Normalize cutoff date to UTC
    if date_cutoff:
        if date_cutoff.tzinfo is None:
            date_cutoff = date_cutoff.replace(tzinfo=timezone.utc)
        cutoff_timestamp = int(date_cutoff.timestamp())
    else:
        cutoff_timestamp = None

    # Store cutoff info for tool descriptions
    cutoff_info = date_cutoff.strftime('%Y-%m-%d') if date_cutoff else None

    @tool(
        "asknews_search",
        f"""Search news articles using AskNews API.

{"**BACKTESTING MODE**: Results filtered to before " + cutoff_info + " for fair evaluation." if cutoff_info else ""}

REQUIRED PARAMETERS:
- query (string): The search query text. THIS PARAMETER IS REQUIRED - you must provide a search query.

OPTIONAL PARAMETERS:
- n_articles (int): Number of articles to return. Default: 10. MAXIMUM: 10 (do not exceed this limit)
- historical (bool): Search historical archives. Default: true

EXAMPLE USAGE:
  {{"query": "Federal Reserve interest rates", "n_articles": 10}}
  {{"query": "stock market earnings report", "historical": true}}

IMPORTANT:
- DO NOT call this tool with an empty input like {{}}
- DO NOT call without the required 'query' parameter
- DO NOT request more than 10 articles

This tool searches recent and historical news with date filtering for backtesting.
        """,
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query text"},
                "n_articles": {"type": "integer", "description": "Number of articles to return (max 10)", "default": 10},
                "historical": {"type": "boolean", "description": "Search historical archives", "default": True}
            },
            "required": ["query"]
        }
    )
    async def asknews_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using AskNews API with date cutoff support."""
        import traceback

        print(f"[asknews_search] Called with args: {args}")

        query = args.get("query", "")
        n_articles = args.get("n_articles", 10)
        historical = args.get("historical", True)

        if not query:
            error_msg = "Error: query is required"
            print(f"[asknews_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        # Check for API credentials
        client_id = os.getenv("ASKNEWS_CLIENT_ID")
        client_secret = os.getenv("ASKNEWS_SECRET")

        if not client_id or not client_secret:
            error_msg = "Error: AskNews credentials not set. Need ASKNEWS_CLIENT_ID and ASKNEWS_SECRET environment variables"
            print(f"[asknews_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        try:
            from asknews_sdk import AsyncAskNewsSDK

            print(f"[asknews_search] Connecting to AskNews API...")
            async with AsyncAskNewsSDK(
                client_id=client_id,
                client_secret=client_secret,
                scopes=set(["news"]),
            ) as ask:
                # Build search parameters with date cutoff
                search_params = {
                    "query": query,
                    "n_articles": n_articles,
                    "return_type": "both",
                }

                # Add date cutoff for backtesting
                if cutoff_timestamp:
                    # Set end_timestamp to cutoff and start to 160 days before
                    # (AskNews limits time range to 160 days max)
                    search_params["end_timestamp"] = cutoff_timestamp
                    start_timestamp = cutoff_timestamp - (160 * 24 * 60 * 60)
                    search_params["start_timestamp"] = start_timestamp
                    # Use 'nl' method for historical searching
                    search_params["method"] = "nl"
                    # IMPORTANT: historical=True is required to search the archive database
                    # Without it, AskNews only searches the hot 48-hour database
                    search_params["historical"] = True
                elif historical:
                    search_params["strategy"] = "news knowledge"
                    search_params["historical"] = True
                else:
                    search_params["strategy"] = "latest news"

                print(f"[asknews_search] Searching with params: {search_params}")
                response = await ask.news.search_news(**search_params)
                articles = response.as_dicts
                print(f"[asknews_search] Got {len(articles) if articles else 0} articles")

            # Format results
            formatted = f"## AskNews Search Results for: {query}\n\n"
            if date_cutoff:
                formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

            if not articles:
                formatted += "No articles found.\n"
            else:
                sorted_articles = sorted(articles, key=lambda x: x.pub_date, reverse=True)
                for i, article in enumerate(sorted_articles[:n_articles], 1):
                    pub_date = article.pub_date.strftime("%B %d, %Y")
                    formatted += f"### {i}. {article.eng_title}\n"
                    formatted += f"**Published**: {pub_date}\n"
                    formatted += f"**Source**: [{article.source_id}]({article.article_url})\n"
                    formatted += f"**Summary**: {article.summary}\n\n"

            # Save to file if output_dir specified
            if output_dir:
                search_file = output_dir / "research" / f"asknews_search_{datetime.now().strftime('%H%M%S')}.md"
                search_file.parent.mkdir(parents=True, exist_ok=True)
                search_file.write_text(formatted)

            print(f"[asknews_search] Returning {len(formatted)} chars")
            return {"content": [{"type": "text", "text": formatted}]}

        except Exception as e:
            error_msg = f"AskNews search error: {type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
            print(f"[asknews_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

    @tool(
        "perplexity_search",
        f"""Search the web using Perplexity Search API.

{"**BACKTESTING MODE**: Results filtered to before " + cutoff_info + " for fair evaluation." if cutoff_info else ""}

REQUIRED PARAMETERS:
- query (string): The search query text. THIS PARAMETER IS REQUIRED - you must provide a search query.

OPTIONAL PARAMETERS:
- max_results (int): Number of results to return. Default: 10

EXAMPLE USAGE:
  {{"query": "Federal Reserve monetary policy 2025", "max_results": 10}}
  {{"query": "stock market analysis tech sector"}}

DO NOT call this tool with an empty query or without the query parameter.
This tool searches the web with date filtering for backtesting when enabled.
        """,
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query text"},
                "max_results": {"type": "integer", "description": "Number of results to return", "default": 10}
            },
            "required": ["query"]
        }
    )
    async def perplexity_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using Perplexity Search API with date filtering."""
        import httpx
        import traceback

        print(f"[perplexity_search] Called with args: {args}")

        query = args.get("query", "")
        max_results = args.get("max_results", 10)

        if not query:
            error_msg = "Error: query is required"
            print(f"[perplexity_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        api_key = os.getenv("PERPLEXITY_API_KEY")
        if not api_key:
            error_msg = "Error: PERPLEXITY_API_KEY not set in environment"
            print(f"[perplexity_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        try:
            # Build request payload
            payload = {
                "query": query,
                "max_results": max_results,
            }

            # Add date filter for backtesting (uses last_updated_before_filter)
            # Format: %m/%d/%Y (e.g., "3/15/2024")
            if date_cutoff:
                payload["last_updated_before_filter"] = date_cutoff.strftime("%m/%d/%Y")

            print(f"[perplexity_search] Sending request to Perplexity API...")
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    "https://api.perplexity.ai/search",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                print(f"[perplexity_search] Response status: {response.status_code}")

                if response.status_code != 200:
                    error_msg = f"Perplexity API error (HTTP {response.status_code}): {response.text}"
                    print(f"[perplexity_search] {error_msg}")
                    return {"content": [{"type": "text", "text": error_msg}]}

                data = response.json()
                print(f"[perplexity_search] Got response with keys: {list(data.keys())}")

            # Format results
            formatted = f"## Perplexity Search Results for: {query}\n\n"
            if date_cutoff:
                formatted += f"*Date cutoff (last_updated_before): {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

            results = data.get("results", [])
            if not results:
                formatted += "No results found.\n"
            else:
                for i, result in enumerate(results[:max_results], 1):
                    title = result.get("title", "Untitled")
                    url = result.get("url", "")
                    snippet = result.get("snippet", "")
                    pub_date = result.get("date", "Unknown")
                    last_updated = result.get("last_updated", "Unknown")

                    formatted += f"### {i}. {title}\n"
                    formatted += f"**URL**: {url}\n"
                    formatted += f"**Published**: {pub_date}\n"
                    formatted += f"**Last Updated**: {last_updated}\n"
                    if snippet:
                        formatted += f"**Snippet**: {snippet}\n"
                    formatted += "\n"

            # Save to file if output_dir specified
            if output_dir:
                search_file = output_dir / "research" / f"perplexity_search_{datetime.now().strftime('%H%M%S')}.md"
                search_file.parent.mkdir(parents=True, exist_ok=True)
                search_file.write_text(formatted)

            print(f"[perplexity_search] Returning {len(formatted)} chars")
            return {"content": [{"type": "text", "text": formatted}]}

        except httpx.HTTPStatusError as e:
            error_msg = f"Perplexity API HTTP error: status={e.response.status_code}, response={e.response.text}"
            print(f"[perplexity_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}
        except httpx.TimeoutException as e:
            error_msg = f"Perplexity API timeout after 60s: {str(e)}"
            print(f"[perplexity_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}
        except Exception as e:
            error_msg = f"Perplexity search error: {type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
            print(f"[perplexity_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

    # Both asknews and perplexity now support date filtering for backtesting
    # - AskNews: uses end_timestamp parameter
    # - Perplexity: uses last_updated_before_filter parameter

    # Start with base tools
    tools = [asknews_search, perplexity_search]

    # =============================================================================
    # SerpAPI Tools (conditionally added based on SERPAPI_ENGINES config)
    # =============================================================================

    if SERPAPI_ENGINES.get("google_trends"):
        @tool(
            "serpapi_trends",
            f"""Search Google Trends for interest data and related queries.

USE THIS FOR: Understanding search interest over time, comparing topics, finding related searches, gauging public interest in topics.

{"**BACKTESTING MODE ACTIVE**: Date cutoff is " + cutoff_info + ". You CANNOT request data after this date. Any date ranges must end on or before " + cutoff_info + "." if cutoff_info else ""}

REQUIRED PARAMETERS:
- query (string): Search term(s). Use comma-separated for comparison (max 5): "bitcoin,ethereum,dogecoin"

OPTIONAL PARAMETERS:
- data_type (string): What data to retrieve:
  - "TIMESERIES" (default): Interest over time graph data with timestamps and values 0-100
  - "RELATED_QUERIES": What people also search for (rising trends & top queries)
  - "RELATED_TOPICS": Related topics with growth percentages (rising & top)
  - "GEO_MAP": Regional interest comparison (requires multiple queries)
  - "GEO_MAP_0": Interest by region for single query (shows which regions search most)
- geo (string): Location code (e.g., "US", "GB", "DE", "JP"). Default: worldwide
- date (string): Time range options:
  - "now 1-H": Past hour
  - "now 4-H": Past 4 hours
  - "now 1-d": Past day
  - "now 7-d": Past 7 days
  - "today 1-m": Past 30 days
  - "today 3-m": Past 90 days
  - "today 12-m": Past 12 months (default)
  - "today 5-y": Past 5 years
  - "all": 2004 to present
  - Custom: "2023-01-01 2023-12-31" {"(end date must be <= " + cutoff_info + ")" if cutoff_info else ""}
- category (int): Category ID to filter results (0=all categories, default)

EXAMPLES:
  {{"query": "artificial intelligence", "data_type": "TIMESERIES", "date": "today 12-m"}}
  {{"query": "bitcoin,ethereum,solana", "data_type": "TIMESERIES"}}
  {{"query": "climate change", "data_type": "RELATED_QUERIES"}}
  {{"query": "election 2024", "geo": "US", "data_type": "GEO_MAP_0"}}
  {{"query": "world cup", "data_type": "RELATED_TOPICS", "date": "today 3-m"}}
            """,
            {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search term(s). Use comma-separated for comparison (max 5)"},
                    "data_type": {"type": "string", "description": "Data type: TIMESERIES, RELATED_QUERIES, RELATED_TOPICS, GEO_MAP, GEO_MAP_0", "default": "TIMESERIES"},
                    "geo": {"type": "string", "description": "Location code (e.g., US, GB, DE, JP). Default: worldwide"},
                    "date": {"type": "string", "description": "Time range (e.g., today 12-m, today 5-y, all)"},
                    "category": {"type": "integer", "description": "Category ID to filter results (0=all categories)", "default": 0}
                },
                "required": ["query"]
            }
        )
        async def serpapi_trends(args: Dict[str, Any]) -> Dict[str, Any]:
            """Search Google Trends using SerpAPI."""
            import traceback
            from serpapi import GoogleSearch
            from dateutil import parser as date_parser

            print(f"[serpapi_trends] Called with args: {args}")

            query = args.get("query", "")
            if not query:
                error_msg = "Error: query is required"
                print(f"[serpapi_trends] {error_msg}")
                return {"content": [{"type": "text", "text": error_msg}]}

            api_key = os.getenv("SERP_API_KEY")
            if not api_key:
                error_msg = "Error: SERP_API_KEY not set in environment"
                print(f"[serpapi_trends] {error_msg}")
                return {"content": [{"type": "text", "text": error_msg}]}

            try:
                params = {
                    "engine": "google_trends",
                    "q": query,
                    "api_key": api_key,
                }

                # Add optional parameters
                if args.get("data_type"):
                    params["data_type"] = args["data_type"]
                if args.get("geo"):
                    params["geo"] = args["geo"]
                if args.get("category"):
                    params["cat"] = args["category"]

                # Handle date parameter with cutoff validation for backtesting
                user_date = args.get("date")
                cutoff_str = date_cutoff.strftime("%Y-%m-%d") if date_cutoff else None

                if date_cutoff:
                    # For backtesting: STRICTLY enforce date range ends before cutoff
                    cutoff_date_only = date_cutoff.date() if hasattr(date_cutoff, 'date') else date_cutoff

                    if user_date:
                        # Check if user specified a custom date range (e.g., "2023-01-01 2023-12-31")
                        if " " in user_date and not user_date.startswith("now") and not user_date.startswith("today"):
                            # Custom range format: validate end date STRICTLY
                            parts = user_date.split()
                            if len(parts) == 2:
                                try:
                                    end_date = date_parser.parse(parts[1]).date()
                                    if end_date > cutoff_date_only:
                                        error_msg = (
                                            f"🚫 BACKTESTING DATE VIOLATION 🚫\n\n"
                                            f"You requested data through {parts[1]}, but the cutoff date is {cutoff_str}.\n\n"
                                            f"To avoid data leakage in backtesting:\n"
                                            f"- Change your date range to end on or before {cutoff_str}\n"
                                            f"- Example: Use '{parts[0]} {cutoff_str}' instead\n\n"
                                            f"This is critical for fair forecast evaluation."
                                        )
                                        print(f"[serpapi_trends] REJECTED: {error_msg}")
                                        return {"content": [{"type": "text", "text": error_msg}]}
                                except Exception as parse_err:
                                    print(f"[serpapi_trends] Date parse warning: {parse_err}")
                                    # If we can't parse, reject to be safe
                                    error_msg = (
                                        f"🚫 BACKTESTING DATE VALIDATION ERROR 🚫\n\n"
                                        f"Could not parse date range '{user_date}'. For backtesting safety:\n"
                                        f"- Use explicit date format: 'YYYY-MM-DD YYYY-MM-DD'\n"
                                        f"- End date must be <= {cutoff_str}\n"
                                        f"- Or omit the date parameter to use the safe default range."
                                    )
                                    return {"content": [{"type": "text", "text": error_msg}]}
                            params["date"] = user_date
                        else:
                            # For relative dates like "today 12-m", we'll filter results after fetching
                            # BUT warn the user this may include future data that will be filtered
                            print(f"[serpapi_trends] WARNING: Relative date '{user_date}' used with cutoff {cutoff_str}. Will filter results.")
                            params["date"] = user_date
                    else:
                        # Default: use range ending at cutoff (1 year before cutoff to cutoff)
                        one_year_before = (date_cutoff.replace(year=date_cutoff.year - 1)).strftime("%Y-%m-%d")
                        params["date"] = f"{one_year_before} {cutoff_str}"
                        print(f"[serpapi_trends] Using safe date range: {params['date']}")
                elif user_date:
                    params["date"] = user_date

                search = GoogleSearch(params)
                results = search.get_dict()

                # Format results based on data_type
                data_type = args.get("data_type", "TIMESERIES")
                formatted = f"## Google Trends Results for: {query}\n\n"
                if date_cutoff:
                    formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

                if "error" in results:
                    return {"content": [{"type": "text", "text": f"SerpAPI error: {results['error']}"}]}

                if data_type == "TIMESERIES" and "interest_over_time" in results:
                    formatted += "### Interest Over Time\n\n"
                    timeline = results["interest_over_time"].get("timeline_data", [])

                    # Filter out data points after cutoff for backtesting - STRICT mode
                    if date_cutoff:
                        filtered_timeline = []
                        cutoff_date_only = date_cutoff.date() if hasattr(date_cutoff, 'date') else date_cutoff
                        excluded_count = 0

                        for point in timeline:
                            # Parse the date from the point (format varies: "Nov 26, 2025", "Nov 1 – 7, 2025", etc.)
                            date_str = point.get("date", "")
                            try:
                                # Try to parse the date - handle both single dates and ranges
                                # For ranges like "Nov 1 – 7, 2025", use the END of the range to be safe
                                if "–" in date_str or "-" in date_str:
                                    # Range format - extract the end date part
                                    # "Nov 1 – 7, 2025" -> we need to check if day 7 is after cutoff
                                    parts = date_str.replace("–", "-").split("-")
                                    if len(parts) >= 2:
                                        # Try to get the year from the last part
                                        last_part = parts[-1].strip()
                                        point_date = date_parser.parse(last_part, fuzzy=True).date()
                                    else:
                                        point_date = date_parser.parse(date_str, fuzzy=True).date()
                                else:
                                    point_date = date_parser.parse(date_str, fuzzy=True).date()

                                if point_date <= cutoff_date_only:
                                    filtered_timeline.append(point)
                                else:
                                    excluded_count += 1
                                    print(f"[serpapi_trends] FILTERED OUT: {date_str} (after cutoff {cutoff_str})")
                            except Exception as e:
                                # If parsing fails, EXCLUDE the point to be safe (strict mode)
                                excluded_count += 1
                                print(f"[serpapi_trends] FILTERED OUT (parse failed): {date_str} - {e}")

                        if excluded_count > 0:
                            print(f"[serpapi_trends] Filtered out {excluded_count} data points after cutoff {cutoff_str}")
                            formatted += f"*Note: {excluded_count} data point(s) after {cutoff_str} were excluded for backtesting integrity.*\n\n"

                        timeline = filtered_timeline

                    for point in timeline[-20:]:  # Last 20 data points
                        date_str = point.get("date", "")
                        values = point.get("values", [])
                        if values:
                            val_strs = [f"{v.get('query', 'N/A')}: {v.get('value', 'N/A')}" for v in values]
                            formatted += f"- {date_str}: {', '.join(val_strs)}\n"

                    # Add averages if present
                    averages = results["interest_over_time"].get("averages", [])
                    if averages:
                        formatted += "\n**Averages:**\n"
                        for avg in averages:
                            formatted += f"- {avg.get('query', 'N/A')}: {avg.get('value', 'N/A')}\n"

                elif data_type == "RELATED_QUERIES" and "related_queries" in results:
                    formatted += "### Related Queries\n\n"
                    related = results["related_queries"]

                    if "rising" in related:
                        formatted += "**Rising (trending up):**\n"
                        for item in related["rising"][:10]:
                            formatted += f"- {item.get('query', 'N/A')}: {item.get('value', 'N/A')}\n"

                    if "top" in related:
                        formatted += "\n**Top (most searched):**\n"
                        for item in related["top"][:10]:
                            formatted += f"- {item.get('query', 'N/A')}: {item.get('value', 'N/A')}\n"

                elif data_type == "RELATED_TOPICS" and "related_topics" in results:
                    formatted += "### Related Topics\n\n"
                    topics = results["related_topics"]

                    if "rising" in topics:
                        formatted += "**Rising:**\n"
                        for item in topics["rising"][:10]:
                            topic = item.get("topic", {})
                            formatted += f"- {topic.get('title', 'N/A')} ({topic.get('type', '')}): {item.get('value', 'N/A')}\n"

                    if "top" in topics:
                        formatted += "\n**Top:**\n"
                        for item in topics["top"][:10]:
                            topic = item.get("topic", {})
                            formatted += f"- {topic.get('title', 'N/A')} ({topic.get('type', '')}): {item.get('value', 'N/A')}\n"

                elif data_type == "GEO_MAP" and "compared_breakdown_by_region" in results:
                    formatted += "### Compared Breakdown by Region\n\n"
                    for region in results["compared_breakdown_by_region"][:15]:
                        formatted += f"**{region.get('location', 'N/A')}:**\n"
                        for val in region.get("values", []):
                            formatted += f"  - {val.get('query', 'N/A')}: {val.get('value', 'N/A')}\n"

                elif data_type == "GEO_MAP_0" and "interest_by_region" in results:
                    formatted += "### Interest by Region\n\n"
                    for region in results["interest_by_region"][:15]:
                        formatted += f"- {region.get('location', 'N/A')}: {region.get('value', 'N/A')}\n"

                else:
                    # Fallback: return raw structure info
                    formatted += f"Data type: {data_type}\n"
                    formatted += f"Available keys: {list(results.keys())}\n"

                # Save to file if output_dir specified
                if output_dir:
                    search_file = output_dir / "research" / f"serpapi_trends_{datetime.now().strftime('%H%M%S')}.md"
                    search_file.parent.mkdir(parents=True, exist_ok=True)
                    search_file.write_text(formatted)

                print(f"[serpapi_trends] Returning {len(formatted)} chars")
                return {"content": [{"type": "text", "text": formatted}]}

            except Exception as e:
                error_msg = f"SerpAPI Trends error: {type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
                print(f"[serpapi_trends] {error_msg}")
                return {"content": [{"type": "text", "text": error_msg}]}

        tools.append(serpapi_trends)

    # =============================================================================
    # Exa Search Tool (semantic web search with date cutoff support)
    # =============================================================================

    @tool(
        "exa_search",
        f"""Semantic web search using Exa AI - finds relevant content using neural embeddings.

{"**BACKTESTING MODE**: Results filtered to before " + cutoff_info + " for fair evaluation." if cutoff_info else ""}

USE THIS FOR: Finding relevant articles, research papers, news, and web content with semantic understanding. Better than keyword search for nuanced queries.

REQUIRED PARAMETERS:
- query (string): Search query - can be natural language or keywords

OPTIONAL PARAMETERS:
- num_results (int): Number of results (default: 10, max: 100)
- type (string): Search type - "auto" (default), "neural", "fast", "deep"
- category (string): Filter by category - "news", "research paper", "company", "pdf", "github", etc.
- include_domains (array): Only search these domains (e.g., ["arxiv.org", "nature.com"])
- exclude_domains (array): Exclude these domains
- include_text (string): Results must contain this text
- use_date_cutoff (bool): If true, applies backtesting date cutoff. Default: true when cutoff is set.

DATE FILTERING (for backtesting):
- When a date cutoff is configured for backtesting, results will automatically be filtered to only include content published before that date.
- The tool uses end_published_date internally to prevent data leakage from future articles.

EXAMPLES:
  {{"query": "latest developments in quantum computing"}}
  {{"query": "climate change policy analysis", "category": "news", "num_results": 15}}
  {{"query": "transformer architecture deep learning", "category": "research paper", "include_domains": ["arxiv.org"]}}
  {{"query": "Federal Reserve monetary policy", "category": "news"}}
        """,
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query - can be natural language or keywords"},
                "num_results": {"type": "integer", "description": "Number of results (default: 10, max: 100)", "default": 10},
                "type": {"type": "string", "description": "Search type - auto, neural, fast, deep", "default": "auto"},
                "category": {"type": "string", "description": "Filter by category - news, research paper, company, pdf, github, etc."},
                "include_domains": {"type": "array", "items": {"type": "string"}, "description": "Only search these domains"},
                "exclude_domains": {"type": "array", "items": {"type": "string"}, "description": "Exclude these domains"},
                "include_text": {"type": "string", "description": "Results must contain this text"},
                "use_date_cutoff": {"type": "boolean", "description": "If true, applies backtesting date cutoff", "default": True}
            },
            "required": ["query"]
        }
    )
    async def exa_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using Exa AI with date cutoff support."""
        import traceback

        print(f"[exa_search] Called with args: {args}")

        query = args.get("query", "")
        if not query:
            error_msg = "Error: query is required"
            print(f"[exa_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        api_key = os.getenv("EXA_API_KEY")
        if not api_key:
            error_msg = "Error: EXA_API_KEY not set in environment"
            print(f"[exa_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

        try:
            from exa_py import Exa

            print(f"[exa_search] Initializing Exa client...")
            client = Exa(api_key=api_key)

            # Build search parameters
            search_params = {
                "query": query,
                "num_results": args.get("num_results", 10),
                "type": args.get("type", "auto"),
            }

            # Add optional parameters
            if args.get("category"):
                search_params["category"] = args["category"]
            if args.get("include_domains"):
                search_params["include_domains"] = args["include_domains"]
            if args.get("exclude_domains"):
                search_params["exclude_domains"] = args["exclude_domains"]
            if args.get("include_text"):
                search_params["include_text"] = [args["include_text"]]

            # Apply date cutoff for backtesting (like Perplexity)
            use_cutoff = args.get("use_date_cutoff", True)
            if date_cutoff and use_cutoff:
                # Format: ISO 8601 - YYYY-MM-DDTHH:MM:SS.sssZ
                search_params["end_published_date"] = date_cutoff.strftime("%Y-%m-%dT%H:%M:%S.000Z")

            # Request contents (text and highlights)
            search_params["contents"] = {
                "text": {"max_characters": 1500},
                "highlights": True,
            }

            # Execute search
            print(f"[exa_search] Searching with params: {search_params}")
            results = client.search(**search_params)
            print(f"[exa_search] Got {len(results.results) if results.results else 0} results")

            # Format results
            formatted = f"## Exa Search Results for: {query}\n\n"
            if date_cutoff and use_cutoff:
                formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

            if not results.results:
                formatted += "No results found.\n"
            else:
                for i, result in enumerate(results.results, 1):
                    formatted += f"### {i}. {result.title}\n"
                    formatted += f"**URL**: {result.url}\n"
                    if hasattr(result, 'published_date') and result.published_date:
                        formatted += f"**Published**: {result.published_date}\n"
                    if hasattr(result, 'author') and result.author:
                        formatted += f"**Author**: {result.author}\n"

                    # Add highlights if available
                    if hasattr(result, 'highlights') and result.highlights:
                        formatted += f"**Key Points**:\n"
                        for highlight in result.highlights[:3]:
                            formatted += f"  - {highlight}\n"

                    # Add text snippet
                    if hasattr(result, 'text') and result.text:
                        text_preview = result.text[:500] + "..." if len(result.text) > 500 else result.text
                        formatted += f"**Summary**: {text_preview}\n"

                    formatted += "\n"

            # Save to file if output_dir specified
            if output_dir:
                search_file = output_dir / "research" / f"exa_search_{datetime.now().strftime('%H%M%S')}.md"
                search_file.parent.mkdir(parents=True, exist_ok=True)
                search_file.write_text(formatted)

            print(f"[exa_search] Returning {len(formatted)} chars")
            return {"content": [{"type": "text", "text": formatted}]}

        except Exception as e:
            error_msg = f"Exa search error: {type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
            print(f"[exa_search] {error_msg}")
            return {"content": [{"type": "text", "text": error_msg}]}

    tools.append(exa_search)

    return tools


def create_search_server(
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
):
    """
    Create an MCP server with all search tools.

    Args:
        date_cutoff: Maximum date for search results (for backtesting)
        output_dir: Directory to save search results

    Returns:
        MCP server instance
    """
    tools = create_search_mcp_tools(date_cutoff, output_dir)
    return create_sdk_mcp_server(
        name="search",
        version="1.0.0",
        tools=tools
    )
