---
name: asknews
description: AskNews API for retrieving news articles with date filtering. Use when searching news, especially for backtesting with historical date cutoffs.
---

# AskNews API

## Setup

```python
from asknews_sdk import AskNewsSDK

ask = AskNewsSDK(
    client_id="your_client_id",
    client_secret="your_client_secret",
)
```

## Date Filtering for Backtesting

**Critical**: Default search window is only 48 hours. For backtesting, you must configure dates explicitly.

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `start_timestamp` | int | Unix timestamp - results after this time |
| `end_timestamp` | int | Unix timestamp - results before this time |
| `historical` | bool | **Required for data > 48 hours old** (archives to 2023) |
| `hours_back` | int | Relative time filter (alternative to timestamps) |

### Backtesting Example

```python
from datetime import datetime

# Set cutoff date for backtesting (no data after this point)
cutoff_date = datetime(2024, 6, 15, 23, 59, 59)

response = ask.news.search_news(
    query="Federal Reserve interest rates",
    n_articles=20,
    method="kw",
    historical=True,  # REQUIRED for dates > 48 hours ago
    end_timestamp=int(cutoff_date.timestamp()),
    # Optional: also set start_timestamp for a specific window
    # start_timestamp=int(start_date.timestamp()),
)
```

## Search Methods

| Method | Description |
|--------|-------------|
| `kw` | Keyword matching with term expansion (most common) |
| `nl` | Natural language / semantic search |
| `both` | Hybrid re-ranked retrieval |

## Core Parameters

```python
response = ask.news.search_news(
    query="your search query",           # Natural language text
    n_articles=10,                        # Number of results
    return_type="string",                 # "string", "dicts", or "both"
    method="kw",                          # Search method
    categories=["Business", "Politics"],  # Filter by category
    historical=True,                      # For older data
    end_timestamp=1718496000,             # Unix timestamp cutoff
)
```

## Categories

- Business
- Crime
- Politics
- Science
- Sports
- Technology
- Military
- Health
- Entertainment

## Additional Filters

| Parameter | Description |
|-----------|-------------|
| `string_guarantee` | Documents must contain these keywords |
| `reverse_string_guarantee` | Exclude articles with these keywords |
| `countries` | Filter by country |
| `languages` | Filter by language |
| `diversify_sources` | Ensure varied source representation |
| `similarity_score_threshold` | 0-1 range (default: 0.5) |

## Response Formats

### String Format (`return_type="string"`)
Prompt-optimized text ready for LLM injection:
```python
news_context = response.as_string
# Returns formatted articles with citation keys
```

### Dictionary Format (`return_type="dicts"`)
Structured data:
```python
for article in response.as_dicts:
    print(article["title"])
    print(article["url"])
    print(article["summary"])
    print(article["pub_date"])
```

## Date Conversion Helper

```python
from datetime import datetime

def to_asknews_timestamp(dt: datetime) -> int:
    """Convert datetime to AskNews Unix timestamp format."""
    return int(dt.timestamp())

# Usage
cutoff = datetime(2024, 6, 15)
end_ts = to_asknews_timestamp(cutoff)
```
