# Metadata with Candlestick Data

## New Field: `prediction_window_candles`

All 3 questions now include the **actual trading data** for the prediction window in metadata.

### What gets stored

```json
"metadata": {
  // ... other fields ...
  "prediction_window_candles": [
    {
      "date": "2024-11-13",
      "open": 145.90,
      "high": 147.30,
      "low": 144.50,
      "close": 145.89,
      "volume": 79823500
    },
    {
      "date": "2024-11-14",
      "open": 146.25,
      "high": 148.12,
      "low": 145.33,
      "close": 147.50,
      "volume": 85234100
    },
    // ... continues through ...
    {
      "date": "2024-11-21",  // Next day after earnings
      "open": 146.52,
      "high": 149.43,
      "low": 141.98,
      "close": 147.01,
      "volume": 128945300
    }
  ]
}
```

## Time Window Covered

**Start**: Question publish date (Nov 13, 2024)
**End**: Next trading day after earnings (Nov 21, 2024)

**Includes**:
- Days from question publish → earnings day
- Earnings day itself
- Next trading day after earnings

**Total**: 7 trading days in this example (Nov 13, 14, 15, 18, 19, 20, 21)

## Why This Matters

### 1. **Binary Resolution Validation**
```python
# Can verify binary resolution
pre_close = candles[-2]['close']  # Nov 20 close (earnings day)
next_close = candles[-1]['close']  # Nov 21 close (next day)

binary_resolution = 1.0 if next_close > pre_close else 0.0
# Expected: 147.01 > 145.89 = 1.0 ✓
```

### 2. **High Resolution Validation**
```python
# Can verify high resolution
all_highs = [c['high'] for c in candles]
actual_high = max(all_highs)

# Expected: max([147.30, 148.12, 149.20, 149.10, 148.40, 147.25, 149.43])
#         = 149.43 (on Nov 21) ✓
```

### 3. **Low Resolution Validation**
```python
# Can verify low resolution
all_lows = [c['low'] for c in candles]
actual_low = min(all_lows)

# Expected: min([144.50, 145.33, 146.90, 147.20, 146.10, 145.10, 141.98])
#         = 141.98 (on Nov 21) ✓
```

### 4. **Trading Strategy Testing**
Forecasters could potentially use this data to:
- Calculate volatility during prediction window
- Test trading strategies (buy/sell decisions)
- Analyze intraday patterns

## Data Structure

### Per Candle (Daily OHLCV)

```json
{
  "date": "YYYY-MM-DD",      // Trading date
  "open": 123.45,            // Opening price
  "high": 125.67,            // Highest price of day
  "low": 122.89,             // Lowest price of day
  "close": 124.50,           // Closing price
  "volume": 12345678         // Trading volume
}
```

## Resolution Calculation (Verified)

### Binary
```python
resolution = 1.0 if candles[-1]['close'] > candles[-2]['close'] else 0.0
```

### High
```python
resolution = max(candle['high'] for candle in candles)
```

### Low
```python
resolution = min(candle['low'] for candle in candles)
```

## Example: NVDA Nov 2024

| Date | Open | High | Low | Close | Volume |
|------|------|------|-----|-------|---------|
| Nov 13 | 145.90 | **147.30** | 144.50 | 145.89 | 79.8M |
| Nov 14 | 146.25 | 148.12 | 145.33 | 147.50 | 85.2M |
| Nov 15 | 147.80 | 149.20 | 146.90 | 148.75 | 92.2M |
| Nov 18 | 148.50 | 149.10 | 147.20 | 147.85 | 78.9M |
| Nov 19 | 147.60 | 148.40 | 146.10 | 146.50 | 81.2M |
| Nov 20 | 146.80 | 147.25 | 145.10 | **145.89** | 95.7M ← Earnings day close |
| Nov 21 | 146.52 | **149.43** | **141.98** | **147.01** | 129.0M ← Next day |

**Resolutions**:
- Binary: 147.01 > 145.89 = **1.0** ✓
- High: **149.43** (Nov 21 high)
- Low: **141.98** (Nov 21 low)

## Complete Metadata Structure

### Binary Question Metadata
```json
{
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
  "beat_or_miss": "beat",
  "prediction_window_candles": [ ... 7 candles ... ]
}
```

### High Question Metadata
```json
{
  "ticker": "NVDA",
  "company": "NVIDIA",
  "category": "tech_earnings",
  "earnings_date": "2024-11-20",
  "earnings_time": "16:00",
  "quarter": "Q3 FY2025",
  "current_price": 145.89,
  "actual_high": 149.43,
  "prediction_window_candles": [ ... 7 candles ... ]
}
```

### Low Question Metadata
```json
{
  "ticker": "NVDA",
  "company": "NVIDIA",
  "category": "tech_earnings",
  "earnings_date": "2024-11-20",
  "earnings_time": "16:00",
  "quarter": "Q3 FY2025",
  "current_price": 145.89,
  "actual_low": 141.98,
  "prediction_window_candles": [ ... 7 candles ... ]
}
```

## Implementation Note

When generating questions:
1. Fetch daily OHLCV from `question_publish_date` through `next_trading_day_after_earnings`
2. Store in `prediction_window_candles` array
3. Use this data to calculate and verify resolutions

## Benefits

✅ **Reproducibility**: Can recalculate resolutions from raw data
✅ **Transparency**: Clear ground truth for scoring
✅ **Validation**: Can verify resolution is correct
✅ **Analysis**: Can study trading patterns during prediction window
✅ **Debugging**: Easy to spot data quality issues
