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

    @tool(
        "asknews_search",
        """Search news articles using AskNews API.

REQUIRED PARAMETERS:
- query (string): The search query text. THIS PARAMETER IS REQUIRED - you must provide a search query.

OPTIONAL PARAMETERS:
- n_articles (int): Number of articles to return. Default: 10. MAXIMUM: 10 (do not exceed this limit)
- historical (bool): Search historical archives. Default: true

EXAMPLE USAGE:
  {"query": "Federal Reserve interest rates", "n_articles": 10}
  {"query": "stock market earnings report", "historical": true}

IMPORTANT:
- DO NOT call this tool with an empty input like {}
- DO NOT call without the required 'query' parameter
- DO NOT request more than 10 articles

This tool searches recent and historical news with date filtering for backtesting.
        """,
        {
            "query": str,
            "n_articles": int,
            "historical": bool,
        }
    )
    async def asknews_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using AskNews API with date cutoff support."""
        query = args.get("query", "")
        n_articles = args.get("n_articles", 10)
        historical = args.get("historical", True)

        if not query:
            return {
                "content": [{"type": "text", "text": "Error: query is required"}]
            }

        # Check for API credentials
        client_id = os.getenv("ASKNEWS_CLIENT_ID")
        client_secret = os.getenv("ASKNEWS_SECRET")

        if not client_id or not client_secret:
            return {
                "content": [{
                    "type": "text",
                    "text": "Error: AskNews credentials not set. Need ASKNEWS_CLIENT_ID and ASKNEWS_SECRET environment variables"
                }]
            }

        try:
            from asknews_sdk import AsyncAskNewsSDK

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

            return {"content": [{"type": "text", "text": formatted}]}

        except Exception as e:
            return {
                "content": [{"type": "text", "text": f"AskNews search error: {str(e)}"}]
            }

    @tool(
        "perplexity_search",
        """Search the web using Perplexity Search API.

REQUIRED PARAMETERS:
- query (string): The search query text. THIS PARAMETER IS REQUIRED - you must provide a search query.

OPTIONAL PARAMETERS:
- max_results (int): Number of results to return. Default: 10

EXAMPLE USAGE:
  {"query": "Federal Reserve monetary policy 2025", "max_results": 10}
  {"query": "stock market analysis tech sector"}

DO NOT call this tool with an empty query or without the query parameter.
This tool searches the web with date filtering for backtesting when enabled.
        """,
        {
            "query": str,
            "max_results": int,
        }
    )
    async def perplexity_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using Perplexity Search API with date filtering."""
        import httpx

        query = args.get("query", "")
        max_results = args.get("max_results", 10)

        if not query:
            return {
                "content": [{"type": "text", "text": "Error: query is required"}]
            }

        api_key = os.getenv("PERPLEXITY_API_KEY")
        if not api_key:
            return {
                "content": [{"type": "text", "text": "Error: PERPLEXITY_API_KEY not set"}]
            }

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

            return {"content": [{"type": "text", "text": formatted}]}

        except httpx.HTTPStatusError as e:
            return {
                "content": [{"type": "text", "text": f"Perplexity API error: {e.response.status_code} - {e.response.text}"}]
            }
        except Exception as e:
            return {
                "content": [{"type": "text", "text": f"Perplexity search error: {str(e)}"}]
            }

    # Both asknews and perplexity now support date filtering for backtesting
    # - AskNews: uses end_timestamp parameter
    # - Perplexity: uses last_updated_before_filter parameter
    return [asknews_search, perplexity_search]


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
