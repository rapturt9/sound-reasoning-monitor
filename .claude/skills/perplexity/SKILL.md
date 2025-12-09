---
name: perplexity
description: Perplexity API for web search with date filtering. Use when searching the web, especially for backtesting with specific date cutoffs.
---

# Perplexity API

## Setup

```python
from perplexity import Perplexity

client = Perplexity(api_key="your_api_key")
# Or set PERPLEXITY_API_KEY environment variable
```

## Date Filtering for Backtesting

### Date Range Parameters

| Parameter | Format | Description |
|-----------|--------|-------------|
| `search_after_date` | `"%m/%d/%Y"` | Results published after this date |
| `search_before_date` | `"%m/%d/%Y"` | Results published before this date |
| `last_updated_after_filter` | `"%m/%d/%Y"` | Results last modified after this date |
| `last_updated_before_filter` | `"%m/%d/%Y"` | Results last modified before this date (RECOMMENDED for backtesting) |

**Important**: Date format must be `m/d/Y` (e.g., "3/15/2024" or "03/15/2024")

### Publication vs Last Updated Filters

- **Publication date filters** (`search_before_date`): Filter by when content was originally published
- **Last updated filters** (`last_updated_before_filter`): Filter by when content was last modified

**For backtesting, use `last_updated_before_filter`** - this catches pages that were updated after your cutoff date, preventing data leaks from articles that contain future information added in updates.

### Recency Filter (Alternative)

| Value | Description |
|-------|-------------|
| `"day"` | Past 24 hours |
| `"week"` | Past 7 days |
| `"month"` | Past 30 days |
| `"year"` | Past 365 days |

**Warning**: Cannot combine `search_recency_filter` with specific date parameters.

### Backtesting Example (Recommended)

```python
from datetime import datetime

# Set cutoff date for backtesting
cutoff_date = datetime(2024, 6, 15)

# Use last_updated_before_filter to prevent data leaks
response = client.search(
    query="Federal Reserve interest rate decision",
    max_results=10,
    last_updated_before_filter=cutoff_date.strftime("%m/%d/%Y"),  # "6/15/2024"
)
```

### Direct API Call (No SDK)

```python
import httpx

async with httpx.AsyncClient() as client:
    response = await client.post(
        "https://api.perplexity.ai/search",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "query": "Federal Reserve interest rate decision",
            "max_results": 10,
            "last_updated_before_filter": "6/15/2024",
        },
    )
    data = response.json()
    for result in data["results"]:
        print(result["title"], result["last_updated"])
```

## Core Parameters

```python
response = client.search(
    query="your search query",
    max_results=10,                    # 1-20 results (default: 10)
    max_tokens_per_page=1024,          # Content extraction limit
    search_before_date="6/15/2024",    # For backtesting
)
```

## Filtering Options

| Parameter | Description |
|-----------|-------------|
| `country` | ISO country code for regional targeting |
| `search_domain_filter` | Domain allowlist/denylist (max 20 domains) |
| `search_language_filter` | ISO 639-1 language codes (max 10) |

### Domain Filtering Example

```python
response = client.search(
    query="AI news",
    search_domain_filter=["reuters.com", "bloomberg.com"],  # Only these domains
)
```

## Response Fields

```python
for result in response.results:
    print(result.title)        # Article headline
    print(result.url)          # Source URL
    print(result.snippet)      # Content excerpt
    print(result.date)         # Publication date
    print(result.last_updated) # Last modification date
```

## Date Conversion Helper

```python
from datetime import datetime

def to_perplexity_date(dt: datetime) -> str:
    """Convert datetime to Perplexity date format (m/d/Y)."""
    return dt.strftime("%m/%d/%Y")

# Usage
cutoff = datetime(2024, 6, 15)
date_str = to_perplexity_date(cutoff)  # "06/15/2024"
```

## Chat Completions (Alternative Endpoint)

For grounded LLM responses with real-time search:

```python
response = client.chat.completions.create(
    model="sonar",
    messages=[{"role": "user", "content": "What happened with..."}],
)
# Returns AI response with citations
```
