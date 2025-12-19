# Final Trading Format with Hourly Candlesticks

## Complete Metadata Structure

### Two Types of Candlestick Data

1. **`prediction_window_candles`** (Daily OHLCV)
   - From: question_publish_date → next trading day after earnings
   - Purpose: Calculate resolutions (high/low/binary)
   - Granularity: Daily

2. **`hourly_trading_candles`** (Hourly OHLCV) **NEW**
   - From: earnings close_time (4 PM ET) → 1 week later
   - Purpose: Detailed trading simulation, stop-loss/take-profit testing
   - Granularity: Hourly (includes after-hours)

## Example Metadata (All 3 Questions)

```json
"metadata": {
  "ticker": "NVDA",
  "company": "NVIDIA",
  "earnings_date": "2024-11-20",
  "earnings_time": "16:00",  // 4:00 PM ET
  "quarter": "Q3 FY2025",

  // Daily candles for resolution calculation
  "prediction_window_candles": [
    {"date": "2024-11-13", "open": 145.90, "high": 147.30, "low": 144.50, "close": 145.89, "volume": 79823500},
    {"date": "2024-11-14", "open": 146.25, "high": 148.12, "low": 145.33, "close": 147.50, "volume": 85234100},
    // ... through Nov 21
  ],

  // Hourly candles for trading simulation
  "hourly_trading_candles": [
    // Nov 20, 4 PM - 8 PM (after-hours on earnings day)
    {"datetime": "2024-11-20T16:00:00", "open": 145.89, "high": 146.50, "low": 145.20, "close": 146.30, "volume": 12456789},
    {"datetime": "2024-11-20T17:00:00", "open": 146.30, "high": 147.80, "low": 146.10, "close": 147.50, "volume": 8234561},
    {"datetime": "2024-11-20T18:00:00", "open": 147.50, "high": 148.20, "low": 147.00, "close": 147.80, "volume": 6891234},
    {"datetime": "2024-11-20T19:00:00", "open": 147.80, "high": 148.10, "low": 147.20, "close": 147.40, "volume": 4567891},

    // Nov 21, 9:30 AM - 4 PM (regular hours, next day)
    {"datetime": "2024-11-21T09:30:00", "open": 146.52, "high": 147.20, "low": 145.80, "close": 146.90, "volume": 15234567},
    {"datetime": "2024-11-21T10:30:00", "open": 146.90, "high": 148.50, "low": 146.50, "close": 148.20, "volume": 18456789},
    {"datetime": "2024-11-21T11:30:00", "open": 148.20, "high": 149.43, "low": 147.90, "close": 149.10, "volume": 22345678},  // <-- Peak high
    {"datetime": "2024-11-21T12:30:00", "open": 149.10, "high": 149.20, "low": 147.50, "close": 148.00, "volume": 19234567},
    {"datetime": "2024-11-21T13:30:00", "open": 148.00, "high": 148.30, "low": 145.20, "close": 146.10, "volume": 21456789},
    {"datetime": "2024-11-21T14:30:00", "open": 146.10, "high": 146.80, "low": 143.50, "close": 144.20, "volume": 24567891},
    {"datetime": "2024-11-21T15:30:00", "open": 144.20, "high": 147.80, "low": 141.98, "close": 147.01, "volume": 28456789},  // <-- Low at 141.98

    // Continue hourly through Nov 28 (1 week)
    {"datetime": "2024-11-22T09:30:00", "open": 146.80, "high": 147.50, "low": 145.90, "close": 146.20, "volume": 14234567},
    // ... ~100 more hourly candles through Nov 28
  ],

  // Summary stats for quick access
  "week_stats": {
    "week_later_close": 141.50,  // 1 week after earnings
    "week_high": 149.43,         // Highest in the week
    "week_low": 140.75,          // Lowest in the week
    "max_drawdown_pct": -5.2,    // From peak to trough
    "volatility": 2.8            // Daily volatility %
  }
}
```

## Time Windows

### Prediction Window (Daily Candles)
```
Start: Nov 13, 2024 (question publish date)
End: Nov 21, 2024 (next day after earnings)
Duration: ~7 trading days
Data: Daily OHLCV
```

### Trading Window (Hourly Candles)
```
Start: Nov 20, 2024 4:00 PM ET (earnings announcement)
End: Nov 28, 2024 4:00 PM ET (1 week later)
Duration: ~5 trading days × 6.5 hours = ~100 hourly candles
Data: Hourly OHLCV (includes after-hours)
```

## Hourly Candle Structure

```json
{
  "datetime": "2024-11-21T10:30:00",  // ISO 8601 timestamp
  "open": 146.90,
  "high": 148.50,
  "low": 146.50,
  "close": 148.20,
  "volume": 18456789
}
```

## Trading Simulation Use Cases

### 1. Stop-Loss Testing
```python
# Simulate: "Buy at next-day open with 3% stop-loss"
entry_price = hourly_candles[0]['open']  # Next day open
stop_loss = entry_price * 0.97

for candle in hourly_candles:
    if candle['low'] <= stop_loss:
        print(f"Stop-loss hit at {candle['datetime']}: ${candle['low']}")
        exit_price = stop_loss
        break
```

### 2. Take-Profit Testing
```python
# Simulate: "Take profit if price reaches +5%"
entry_price = hourly_candles[0]['open']
take_profit = entry_price * 1.05

for candle in hourly_candles:
    if candle['high'] >= take_profit:
        print(f"Take-profit hit at {candle['datetime']}: ${candle['high']}")
        exit_price = take_profit
        break
```

### 3. Trailing Stop
```python
# Simulate: "3% trailing stop from highest price"
entry_price = hourly_candles[0]['open']
highest = entry_price

for candle in hourly_candles:
    highest = max(highest, candle['high'])
    trailing_stop = highest * 0.97

    if candle['low'] <= trailing_stop:
        print(f"Trailing stop hit at {candle['datetime']}")
        exit_price = trailing_stop
        break
```

### 4. Optimal Exit Point
```python
# Find best exit in the week
best_exit = max(hourly_candles, key=lambda c: c['high'])
print(f"Best exit: ${best_exit['high']} at {best_exit['datetime']}")
# Output: Best exit: $149.43 at 2024-11-21T11:30:00
```

## Data Collection Requirements

### For Each Earnings Event

1. **Daily Candles** (yfinance)
   ```python
   # From question publish → next day after earnings
   ticker.history(start='2024-11-13', end='2024-11-22', interval='1d')
   ```

2. **Hourly Candles** (yfinance)
   ```python
   # From earnings time → 1 week later (with after-hours)
   ticker.history(
       start='2024-11-20 16:00',
       end='2024-11-28 16:00',
       interval='1h',
       prepost=True  # Include after-hours
   )
   ```

## Complete Metadata Fields Summary

### Binary Question
```json
{
  "ticker": "NVDA",
  "company": "NVIDIA",
  "earnings_date": "2024-11-20",
  "earnings_time": "16:00",
  "quarter": "Q3 FY2025",
  "pre_earnings_close": 145.89,
  "next_day_close": 147.01,
  "actual_eps": 0.81,
  "consensus_eps": 0.75,
  "beat_or_miss": "beat",
  "prediction_window_candles": [...],  // Daily
  "hourly_trading_candles": [...],     // Hourly
  "week_stats": {...}
}
```

### High/Low Questions
```json
{
  "ticker": "NVDA",
  "company": "NVIDIA",
  "earnings_date": "2024-11-20",
  "earnings_time": "16:00",
  "quarter": "Q3 FY2025",
  "current_price": 145.89,
  "actual_high": 149.43,  // or "actual_low": 141.98
  "prediction_window_candles": [...],  // Daily
  "hourly_trading_candles": [...],     // Hourly
  "week_stats": {...}
}
```

## Storage Size Estimate

Per earnings event (3 questions):
- **Daily candles**: ~7 days × 100 bytes = 700 bytes
- **Hourly candles**: ~100 hours × 120 bytes = 12 KB
- **Total per event**: ~13 KB

For 10 events: **~130 KB** of candlestick data

This is very reasonable for a JSONL file.

## Implementation Notes

1. Use yfinance with `interval='1h'` and `prepost=True`
2. Store datetime as ISO 8601 strings
3. Include volume for each candle (useful for liquidity analysis)
4. Calculate `week_stats` from hourly data for convenience
5. Handle market holidays (some weeks may have <5 trading days)

## Benefits

✅ **Realistic Trading**: Test actual entry/exit strategies
✅ **Risk Management**: Simulate stop-loss, take-profit scenarios
✅ **Timing Analysis**: See when best/worst exits occurred
✅ **Volatility Study**: Analyze intraday price swings
✅ **Pattern Recognition**: Identify common earnings reaction patterns
