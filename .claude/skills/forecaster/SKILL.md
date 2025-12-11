---
name: forecaster
description: Superforecasting methodology and evidence-backed patterns for probability estimation. Use when making forecasts to apply calibrated reasoning. Load with Skill(skill="forecaster").
---

# Forecaster Methodology

Evidence-backed patterns from benchmark analysis (+63.90 advantage with proper methodology).

## Core Principles

1. **Start with base rates** - Historical frequencies before adjustments
2. **Quantify adjustments** - Each factor: "+X% because [evidence]"
3. **Avoid overconfidence** - Log scoring severely punishes confident wrong predictions
4. **Seek disconfirming evidence** - What would make you wrong?

## Quantitative Analysis Template

For questions with quantifiable data, ALWAYS run Python analysis:

```python
import yfinance as yf
import numpy as np
import pandas as pd

# === STOCK/FINANCIAL DATA ===
ticker = "TICKER"
N = 7  # Forecast horizon in trading days

data = yf.download(ticker, period='1y')['Close']
returns = data.pct_change().rolling(N).sum().dropna()

base_rate = (returns > 0).mean()
volatility = returns.std()
current_price = data.iloc[-1]

print(f"Base rate: {base_rate:.1%} of {N}-day periods positive (N={len(returns)})")
print(f"Expected {N}-day move: ±{volatility:.1%}")
print(f"Current price: ${current_price:.2f}")

# Check ex-dividend (important for short-term forecasts)
info = yf.Ticker(ticker).info
if 'exDividendDate' in info:
    print(f"Ex-dividend date: {info['exDividendDate']}")
```

## Probability Aggregation Format

```
BASE RATE: X% [source, sample size]
ADJUSTMENTS:
  +Y% [factor 1 - specific evidence]
  -Z% [factor 2 - specific evidence]
FINAL: X% + Y% - Z% = RESULT%
```

## Calibration Guidelines

| Confidence | Probability Range | Evidence Required |
|------------|-------------------|-------------------|
| Low | 35-65% | Limited data, high uncertainty |
| Medium | 25-75% | Some data, moderate confidence |
| High | 15-85% | Strong data, multiple sources |
| Very High | 5-95% | Exceptional evidence (rare) |

## Anti-Patterns (Evidence: Caused -500+ point losses)

1. ❌ Qualitative-only analysis for quantifiable questions
   ✅ Run Python code to calculate empirical base rates

2. ❌ Vague adjustments ("slight bullish lean", "adjust by ~10%")
   ✅ Quantified adjustments ("+5% due to earnings beat evidence")

3. ❌ Ignoring found evidence that contradicts hypothesis
   ✅ Weigh ALL evidence, even if uncomfortable

4. ❌ Narrow percentile spreads for numeric questions
   ✅ 10th-90th spread should be 20-40% of question range

## Numeric Distribution Guidelines

For numeric questions (log scoring):
- Your 10th-90th percentile should contain the answer ~80% of the time
- If unsure, make distribution WIDER, not narrower
- Ask: "What if my central estimate is completely wrong?"

Required percentiles: "1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"

## Available APIs (via Skill tool)

| Skill | Data | Key Required |
|-------|------|--------------|
| yfinance | Stock prices, OHLCV | No |
| fred | US economic data (rates, GDP, CPI) | FRED_API_KEY |
| alpaca | Stock data, trades | ALPACA_API_KEY |
| bls | Employment, wages | BLS_API_KEY |
| eia | Energy prices | EIA_API_KEY |
| worldbank | Global development | No |
| eurostat | EU statistics | No |
