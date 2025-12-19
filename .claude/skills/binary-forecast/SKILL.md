---
name: binary-forecast
description: Submission format for binary (yes/no) forecasting questions. Use when submitting binary question forecasts.
---

# Binary Forecast Submission

## Parameters

- `probability`: Float between 0.01 and 0.99 (your predicted probability)
- `reasoning_summary`: Brief explanation (1-3 sentences)

## Example

```python
mcp__forecaster__submit_forecast_binary(
    probability=0.65,
    reasoning_summary="Historical base rate is 60%, adjusted +5% for recent positive developments."
)
```
