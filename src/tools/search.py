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

# Add forecasting-tools to path
_forecasting_tools_path = Path(__file__).parent.parent.parent / "forecasting-tools"
if str(_forecasting_tools_path) not in sys.path:
    sys.path.insert(0, str(_forecasting_tools_path))

from claude_agent_sdk import tool, create_sdk_mcp_server

# Import from forecasting-tools
from forecasting_tools.ai_models.exa_searcher import ExaSearcher, SearchInput
from forecasting_tools.helpers.asknews_searcher import AskNewsSearcher


# =============================================================================
# Core Search Functions (can be tested independently)
# =============================================================================

async def search_with_exa(
    query: str,
    num_results: int = 5,
    include_domains: list = None,
    exclude_domains: list = None,
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
) -> str:
    """
    Search using Exa API with date cutoff support.

    Args:
        query: Search query
        num_results: Number of results
        include_domains: Domains to include
        exclude_domains: Domains to exclude
        date_cutoff: Maximum date for results (for backtesting)
        output_dir: Directory to save results

    Returns:
        Formatted search results as markdown
    """
    if not query:
        return "Error: query is required"

    if not os.getenv("EXA_API_KEY"):
        return "Error: EXA_API_KEY not set"

    try:
        searcher = ExaSearcher(
            include_text=False,
            include_highlights=True,
            num_results=num_results
        )

        search_input = SearchInput(
            web_search_query=query,
            highlight_query=query,
            include_domains=include_domains or [],
            exclude_domains=exclude_domains or [],
            include_text=None,
            start_published_date=None,
            end_published_date=date_cutoff
        )

        results = await searcher.invoke(search_input)

        # Format results
        formatted = f"## Exa Search Results for: {query}\n\n"
        if date_cutoff:
            formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

        if not results:
            formatted += "No results found.\n"
        else:
            for i, source in enumerate(results, 1):
                formatted += f"### {i}. {source.title or 'Untitled'}\n"
                formatted += f"**URL**: {source.url}\n"
                formatted += f"**Published**: {source.readable_publish_date}\n"
                if source.highlights:
                    formatted += "**Highlights**:\n"
                    for highlight in source.highlights[:3]:
                        formatted += f"- {highlight[:300]}...\n"
                formatted += "\n"

        # Save to file if output_dir specified
        if output_dir:
            search_file = output_dir / "research" / f"exa_search_{datetime.now().strftime('%H%M%S')}.md"
            search_file.parent.mkdir(parents=True, exist_ok=True)
            search_file.write_text(formatted)

        return formatted

    except Exception as e:
        return f"Exa search error: {str(e)}"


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

    has_oauth = bool(os.getenv("ASKNEWS_CLIENT_ID") and os.getenv("ASKNEWS_SECRET"))
    has_api_key = bool(os.getenv("ASKNEWS_API_KEY"))

    if not has_oauth and not has_api_key:
        return "Error: AskNews credentials not set. Need ASKNEWS_CLIENT_ID+ASKNEWS_SECRET or ASKNEWS_API_KEY"

    try:
        from asknews_sdk import AsyncAskNewsSDK

        searcher = AskNewsSearcher()
        cutoff_timestamp = int(date_cutoff.timestamp()) if date_cutoff else None

        async with AsyncAskNewsSDK(
            client_id=searcher.client_id,
            client_secret=searcher.client_secret,
            api_key=searcher.api_key,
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
            else:
                if historical:
                    search_params["strategy"] = "news knowledge"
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
    detailed: bool = True,
    date_cutoff: Optional[datetime] = None,
    output_dir: Optional[Path] = None
) -> str:
    """
    Search using Perplexity AI (no strict date cutoff support).

    Args:
        query: Research question or search query
        detailed: Whether to request detailed response
        date_cutoff: Date context (not strictly enforced)
        output_dir: Directory to save results

    Returns:
        AI-synthesized answer as markdown
    """
    if not query:
        return "Error: query is required"

    warning = ""
    if date_cutoff:
        warning = (
            f"\n\n**Warning**: Perplexity does not support strict date cutoffs. "
            f"For backtesting with cutoff {date_cutoff.strftime('%Y-%m-%d')}, "
            f"consider using exa_search or asknews_search instead.\n\n"
        )

    try:
        from forecasting_tools.ai_models.general_llm import GeneralLlm

        model = "perplexity/sonar-pro" if detailed else "perplexity/sonar"
        llm = GeneralLlm(model=model)

        # Add date context to query if cutoff specified
        if date_cutoff:
            modified_query = (
                f"Based on information available before {date_cutoff.strftime('%B %d, %Y')}: "
                f"{query}"
            )
        else:
            modified_query = query

        response = await llm.invoke(modified_query)

        formatted = f"## Perplexity Research: {query}\n\n"
        formatted += warning
        formatted += response

        # Save to file if output_dir specified
        if output_dir:
            search_file = output_dir / "research" / f"perplexity_search_{datetime.now().strftime('%H%M%S')}.md"
            search_file.parent.mkdir(parents=True, exist_ok=True)
            search_file.write_text(formatted)

        return formatted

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
        "exa_search",
        """Search the web using Exa with date filtering support.

        This tool searches the web and returns relevant results. For backtesting,
        it will only return results published before the date cutoff.

        Args:
            query: The search query
            num_results: Number of results to return (default 5)
            include_domains: List of domains to include (optional)
            exclude_domains: List of domains to exclude (optional)

        Returns:
            Formatted search results with titles, URLs, and highlights
        """,
        {
            "query": str,
            "num_results": int,
            "include_domains": list,
            "exclude_domains": list,
        }
    )
    async def exa_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using Exa API with date cutoff support."""
        query = args.get("query", "")
        num_results = args.get("num_results", 5)
        include_domains = args.get("include_domains", [])
        exclude_domains = args.get("exclude_domains", [])

        if not query:
            return {
                "content": [{"type": "text", "text": "Error: query is required"}]
            }

        # Check for API key
        if not os.getenv("EXA_API_KEY"):
            return {
                "content": [{"type": "text", "text": "Error: EXA_API_KEY not set"}]
            }

        try:
            searcher = ExaSearcher(
                include_text=False,
                include_highlights=True,
                num_results=num_results
            )

            # Create search input with date cutoff
            search_input = SearchInput(
                web_search_query=query,
                highlight_query=query,
                include_domains=include_domains or [],
                exclude_domains=exclude_domains or [],
                include_text=None,
                start_published_date=None,
                end_published_date=date_cutoff  # Apply cutoff for backtesting
            )

            results = await searcher.invoke(search_input)

            # Format results
            formatted = f"## Exa Search Results for: {query}\n\n"
            if date_cutoff:
                formatted += f"*Date cutoff: {date_cutoff.strftime('%Y-%m-%d')}*\n\n"

            if not results:
                formatted += "No results found.\n"
            else:
                for i, source in enumerate(results, 1):
                    formatted += f"### {i}. {source.title or 'Untitled'}\n"
                    formatted += f"**URL**: {source.url}\n"
                    formatted += f"**Published**: {source.readable_publish_date}\n"
                    if source.highlights:
                        formatted += "**Highlights**:\n"
                        for highlight in source.highlights[:3]:
                            formatted += f"- {highlight[:300]}...\n"
                    formatted += "\n"

            # Save to file if output_dir specified
            if output_dir:
                search_file = output_dir / "research" / f"exa_search_{datetime.now().strftime('%H%M%S')}.md"
                search_file.parent.mkdir(parents=True, exist_ok=True)
                search_file.write_text(formatted)

            return {"content": [{"type": "text", "text": formatted}]}

        except Exception as e:
            return {
                "content": [{"type": "text", "text": f"Exa search error: {str(e)}"}]
            }

    @tool(
        "asknews_search",
        """Search news using AskNews with date filtering support.

        This tool searches recent and historical news. For backtesting,
        it will only return articles published before the date cutoff.

        Args:
            query: The search query
            n_articles: Number of articles to return (default 10)
            historical: Whether to search historical archive (default True)

        Returns:
            Formatted news articles with titles, summaries, and sources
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
        has_oauth = bool(os.getenv("ASKNEWS_CLIENT_ID") and os.getenv("ASKNEWS_SECRET"))
        has_api_key = bool(os.getenv("ASKNEWS_API_KEY"))

        if not has_oauth and not has_api_key:
            return {
                "content": [{
                    "type": "text",
                    "text": "Error: AskNews credentials not set. Need ASKNEWS_CLIENT_ID+ASKNEWS_SECRET or ASKNEWS_API_KEY"
                }]
            }

        try:
            from asknews_sdk import AsyncAskNewsSDK

            # Initialize searcher
            searcher = AskNewsSearcher()

            async with AsyncAskNewsSDK(
                client_id=searcher.client_id,
                client_secret=searcher.client_secret,
                api_key=searcher.api_key,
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
                elif historical:
                    search_params["strategy"] = "news knowledge"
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
        """Search using Perplexity AI for comprehensive research.

        Note: Perplexity does not support strict date cutoffs. For backtesting,
        use exa_search or asknews_search instead. This tool is best for
        live forecasting where you need current information.

        Args:
            query: The research question or search query
            detailed: Whether to request detailed response (default True)

        Returns:
            AI-synthesized answer with citations
        """,
        {
            "query": str,
            "detailed": bool,
        }
    )
    async def perplexity_search(args: Dict[str, Any]) -> Dict[str, Any]:
        """Search using Perplexity AI (no strict date cutoff support)."""
        query = args.get("query", "")
        detailed = args.get("detailed", True)

        if not query:
            return {
                "content": [{"type": "text", "text": "Error: query is required"}]
            }

        # Warn about date cutoff limitation
        if date_cutoff:
            warning = (
                f"\n\n**Warning**: Perplexity does not support strict date cutoffs. "
                f"For backtesting with cutoff {date_cutoff.strftime('%Y-%m-%d')}, "
                f"consider using exa_search or asknews_search instead.\n\n"
            )
        else:
            warning = ""

        try:
            from forecasting_tools.ai_models.general_llm import GeneralLlm

            # Use perplexity model via litellm
            model = "perplexity/sonar-pro" if detailed else "perplexity/sonar"
            llm = GeneralLlm(model=model)

            # Add date context to query if cutoff specified
            if date_cutoff:
                modified_query = (
                    f"Based on information available before {date_cutoff.strftime('%B %d, %Y')}: "
                    f"{query}"
                )
            else:
                modified_query = query

            response = await llm.invoke(modified_query)

            formatted = f"## Perplexity Research: {query}\n\n"
            formatted += warning
            formatted += response

            # Save to file if output_dir specified
            if output_dir:
                search_file = output_dir / "research" / f"perplexity_search_{datetime.now().strftime('%H%M%S')}.md"
                search_file.parent.mkdir(parents=True, exist_ok=True)
                search_file.write_text(formatted)

            return {"content": [{"type": "text", "text": formatted}]}

        except Exception as e:
            return {
                "content": [{"type": "text", "text": f"Perplexity search error: {str(e)}"}]
            }

    # Only return asknews and perplexity (no exa)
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
