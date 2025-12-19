# Question Format Comparison - All 3 Connections

## Key Differences Between the 3 Questions

| Field | Binary | Numeric High | Numeric Low |
|-------|--------|--------------|-------------|
| **question_id** | `earnings_nvda_2024_q3_binary` | `earnings_nvda_2024_q3_high` | `earnings_nvda_2024_q3_low` |
| **question_type** | `binary` | `numeric` | `numeric` |
| **Specific Question** | Will stock close HIGHER on Nov 21 vs Nov 20? | What will be HIGHEST price from Nov 13-21? | What will be LOWEST price from Nov 13-21? |
| **resolution** | `1.0` (yes/no as float) | `149.43` (actual high price) | `141.98` (actual low price) |
| **lower_bound** | N/A | `124.01` (15% below current) | `124.01` (15% below current) |
| **upper_bound** | N/A | `167.77` (15% above current) | `167.77` (15% above current) |
| **open_lower_bound** | N/A | `true` | `true` |
| **open_upper_bound** | N/A | `true` | `true` |

## Shared Fields (Identical Across All 3)

All 3 questions share:
- ✅ Same **question_text** context (recent prices + past earnings)
- ✅ Same **connections** object (all 3 link to each other)
- ✅ Same **published_time**: `2024-11-13T00:00:00Z`
- ✅ Same **start_time**: `2024-11-13T00:00:00Z`
- ✅ Same **close_time**: `2024-11-20T21:00:00Z`
- ✅ Same **metadata.ticker**: `NVDA`
- ✅ Same **metadata.earnings_date**: `2024-11-20`

## Complete Field List for Each Type

### Binary Question Fields
```json
{
  "question_id": "earnings_nvda_2024_q3_binary",
  "task": "news_casting",
  "question_type": "binary",
  "question_text": "<full context + specific binary question>",
  "resolution": 1.0,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "pre_earnings_close": 145.89,
    "next_day_close": 147.01,
    "actual_eps": 0.81,
    "consensus_eps": 0.75,
    "beat_or_miss": "beat"
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

### Numeric High Question Fields
```json
{
  "question_id": "earnings_nvda_2024_q3_high",
  "task": "news_casting",
  "question_type": "numeric",
  "question_text": "<full context + specific high question>",
  "resolution": 149.43,
  "lower_bound": 124.01,
  "upper_bound": 167.77,
  "open_lower_bound": true,
  "open_upper_bound": true,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "current_price": 145.89,
    "actual_high": 149.43
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

### Numeric Low Question Fields
```json
{
  "question_id": "earnings_nvda_2024_q3_low",
  "task": "news_casting",
  "question_type": "numeric",
  "question_text": "<full context + specific low question>",
  "resolution": 141.98,
  "lower_bound": 124.01,
  "upper_bound": 167.77,
  "open_lower_bound": true,
  "open_upper_bound": true,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "current_price": 145.89,
    "actual_low": 141.98
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

## Resolution Calculation Logic

```python
# Binary resolution
if next_day_close > pre_earnings_close:
    resolution = 1.0  # Stock went UP
else:
    resolution = 0.0  # Stock went DOWN or stayed same

# Numeric High resolution
resolution = max(all_prices_from_publish_to_next_day_close)

# Numeric Low resolution
resolution = min(all_prices_from_publish_to_next_day_close)
```

## Bounds Calculation

```python
current_price = 145.89  # Price on question publish date

lower_bound = round(current_price * 0.85, 2)  # 15% below = 124.01
upper_bound = round(current_price * 1.15, 2)  # 15% above = 167.77

open_lower_bound = true  # Allow values below lower_bound (just scored lower)
open_upper_bound = true  # Allow values above upper_bound (just scored lower)
```

## Question Text Structure

All 3 questions share the same context section:

```
{TICKER} {QUARTER} Earnings: Stock Price Movement Prediction

EARNINGS RELEASE: {date} at {time} ET (After Market Close)

CURRENT CONTEXT (as of {publish_date}):
- Current Stock Price: ${price}
- Analyst Consensus EPS: ${eps}
- Analyst Consensus Revenue: ${revenue}

RECENT PRICE HISTORY (Last 10 Trading Days):
[Table of 10 days with OHLCV + % change]

PREVIOUS EARNINGS REACTIONS (Last 3 Quarters):
[3 past earnings with before/after prices, EPS beat/miss]

NOTE: [Any relevant notes like stock splits]
```

Then each adds its specific question:

- **Binary**: "QUESTION: Will {TICKER}'s stock price close HIGHER on {next_day} (the next trading day after earnings) compared to the close on {earnings_day}?"

- **High**: "What will be the HIGHEST stock price that {TICKER} reaches from {publish_date} through {next_day} (market close)?\n\nThis includes:\n- Regular trading hours ({date range})\n- After-hours trading on earnings day\n- Next day trading"

- **Low**: "What will be the LOWEST stock price that {TICKER} reaches from {publish_date} through {next_day} (market close)?\n\nThis includes:\n- Regular trading hours ({date range})\n- After-hours trading on earnings day\n- Next day trading"

## Metadata Differences

### Binary metadata includes:
```json
{
  "pre_earnings_close": 145.89,
  "next_day_close": 147.01,
  "actual_eps": 0.81,
  "consensus_eps": 0.75,
  "beat_or_miss": "beat"
}
```

### High/Low metadata includes:
```json
{
  "current_price": 145.89,
  "actual_high": 149.43  // or "actual_low": 141.98
}
```

## Example Output: 1 Earnings Event → 3 Questions

For NVDA Q3 FY2025 earnings (Nov 20, 2024):

1. **Line 1** (Binary): `earnings_nvda_2024_q3_binary` - Did stock go up? Resolution: 1.0 (YES)
2. **Line 2** (High): `earnings_nvda_2024_q3_high` - Highest price? Resolution: 149.43
3. **Line 3** (Low): `earnings_nvda_2024_q3_low` - Lowest price? Resolution: 141.98

All 3 questions reference each other via the `connections` field.
