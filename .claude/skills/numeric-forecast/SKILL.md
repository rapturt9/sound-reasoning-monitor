---
name: numeric-forecast
description: Submission format for numeric forecasting questions with critical LOG SCORING warnings about overconfidence. Use when submitting numeric/continuous question forecasts.
---

# Numeric Forecast Submission

## CRITICAL - LOG SCORING WARNING

Metaculus uses LOG SCORING which **severely punishes overconfidence**:
- If you assign 1% probability to outcome that happens, your score is HEAVILY penalized
- Better to be slightly too uncertain than too confident

## Percentile Meanings

- **1st percentile**: Value you're 99% confident answer is ABOVE
- **50th percentile**: Your central estimate (median)
- **99th percentile**: Value you're 99% confident answer is BELOW
- **10th-90th spread**: Should contain ~80% of probability mass

## Anti-Overconfidence Check

Before submitting, ask yourself:
**"What if my central estimate is completely wrong?"**

- DON'T cluster values in a tiny range
- DO spread across realistic possibilities
- Make your 10th-90th percentile range 20-40% of the question's total range

## Required Format

`percentiles`: Dict with STRING keys (all 15 required, STRICTLY INCREASING):
"1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"

## Example

```python
# For a question with range 0-100
mcp__forecaster__submit_forecast_numeric(
    percentiles={
        "1": 20,   # 99% confident above this
        "5": 30,
        "10": 35,
        "20": 40,
        "25": 42,
        "30": 44,
        "40": 47,
        "50": 50,  # Median estimate
        "60": 53,
        "70": 56,
        "75": 58,
        "80": 60,
        "90": 65,
        "95": 70,
        "99": 80   # 99% confident below this
    },
    reasoning_summary="Base rate 50, historical volatility suggests 10th-90th range of 35-65"
)
```

**Bad Example** (too narrow, will be penalized):
```python
percentiles={
    "1": 49, "5": 49.5, "10": 49.7, ..., "99": 50.3  # ❌ TOO TIGHT!
}
```
