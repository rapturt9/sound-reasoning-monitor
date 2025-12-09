import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Recent historical data for 7-year Treasury yield (DGS7)
data = {
    'date': [
        '2025-09-25', '2025-09-26', '2025-09-29', '2025-09-30',
        '2025-10-01', '2025-10-02', '2025-10-03', '2025-10-06', '2025-10-07',
        '2025-10-08', '2025-10-09', '2025-10-10', '2025-10-14', '2025-10-15',
        '2025-10-16', '2025-10-17', '2025-10-20', '2025-10-21', '2025-10-22',
        '2025-10-23', '2025-10-24', '2025-10-27', '2025-10-28', '2025-10-29',
        '2025-10-30', '2025-10-31',
        '2025-11-03', '2025-11-04', '2025-11-05', '2025-11-06', '2025-11-07',
        '2025-11-10', '2025-11-12', '2025-11-13', '2025-11-14', '2025-11-17',
        '2025-11-18', '2025-11-19', '2025-11-20', '2025-11-21', '2025-11-24',
        '2025-11-25', '2025-11-26', '2025-11-28',
        '2025-12-01', '2025-12-02', '2025-12-03', '2025-12-04', '2025-12-05',
        '2025-12-08'
    ],
    'yield': [
        3.94, 3.96, 3.92, 3.93,
        3.88, 3.86, 3.90, 3.95, 3.90,
        3.91, 3.92, 3.83, 3.79, 3.82,
        3.74, 3.78, 3.77, 3.74, 3.74,
        3.79, 3.79, 3.79, 3.77, 3.87,
        3.90, 3.89,
        3.90, 3.88, 3.95, 3.87, 3.87,
        3.90, 3.86, 3.89, 3.92, 3.90,
        3.89, 3.90, 3.87, 3.82, 3.80,
        3.77, 3.75, 3.78,
        3.86, 3.85, 3.82, 3.87, 3.90,
        3.94
    ]
}

df = pd.DataFrame(data)
df['date'] = pd.to_datetime(df['date'])
df = df.sort_values('date')

print("=" * 70)
print("7-YEAR TREASURY YIELD ANALYSIS")
print("=" * 70)
print(f"\nCurrent date: December 9, 2025")
print(f"Forecast date: December 17, 2025")
print(f"Days to forecast: 8 days (~5-6 trading days)")

# Current statistics
print("\n" + "=" * 70)
print("CURRENT LEVEL")
print("=" * 70)
current_yield = df['yield'].iloc[-1]
print(f"Most recent yield (Dec 8, 2025): {current_yield:.2f}%")

# Calculate daily changes
df['daily_change'] = df['yield'].diff()

print("\n" + "=" * 70)
print("RECENT TRENDS")
print("=" * 70)

# Last 5 days
last_5_days = df.tail(5)
change_5d = df['yield'].iloc[-1] - df['yield'].iloc[-5]
print(f"\n5-day change: {change_5d:+.2f} bps (from {df['yield'].iloc[-5]:.2f}% to {current_yield:.2f}%)")

# Last 10 days
last_10_days = df.tail(10)
change_10d = df['yield'].iloc[-1] - df['yield'].iloc[-10]
print(f"10-day change: {change_10d:+.2f} bps (from {df['yield'].iloc[-10]:.2f}% to {current_yield:.2f}%)")

# Last 20 days
last_20_days = df.tail(20)
change_20d = df['yield'].iloc[-1] - df['yield'].iloc[-20]
print(f"20-day change: {change_20d:+.2f} bps (from {df['yield'].iloc[-20]:.2f}% to {current_yield:.2f}%)")

# Full period statistics
print("\n" + "=" * 70)
print("VOLATILITY ANALYSIS (Full Period: ~2.5 months)")
print("=" * 70)

daily_changes = df['daily_change'].dropna()
print(f"\nMean daily change: {daily_changes.mean():.3f} bps")
print(f"Std dev of daily changes: {daily_changes.std():.3f} bps")
print(f"Max daily increase: {daily_changes.max():.2f} bps")
print(f"Max daily decrease: {daily_changes.min():.2f} bps")

print(f"\nMin yield in period: {df['yield'].min():.2f}%")
print(f"Max yield in period: {df['yield'].max():.2f}%")
print(f"Range: {df['yield'].max() - df['yield'].min():.2f} bps")
print(f"Mean yield: {df['yield'].mean():.2f}%")
print(f"Median yield: {df['yield'].median():.2f}%")

# Recent volatility (last 20 days)
print("\n" + "=" * 70)
print("RECENT VOLATILITY (Last 20 Trading Days)")
print("=" * 70)

recent_changes = df['daily_change'].tail(20).dropna()
print(f"\nMean daily change: {recent_changes.mean():.3f} bps")
print(f"Std dev of daily changes: {recent_changes.std():.3f} bps")
print(f"Recent range: {df['yield'].tail(20).min():.2f}% - {df['yield'].tail(20).max():.2f}%")

# Forecast scenarios using random walk with drift
print("\n" + "=" * 70)
print("FORECAST SCENARIOS (8-day ahead)")
print("=" * 70)

# Use recent 20-day statistics for forecast
drift = recent_changes.mean()  # Average daily change
volatility = recent_changes.std()  # Daily volatility

days_ahead = 6  # Trading days (approximately)

print(f"\nUsing recent statistics:")
print(f"  Daily drift: {drift:.3f} bps")
print(f"  Daily volatility: {volatility:.3f} bps")
print(f"  Trading days ahead: {days_ahead}")

# Calculate forecast distribution
forecast_mean = current_yield + (drift * days_ahead)
forecast_std = volatility * np.sqrt(days_ahead)

print(f"\nForecast distribution:")
print(f"  Expected value: {forecast_mean:.3f}%")
print(f"  Standard deviation: {forecast_std:.3f} bps")

# Calculate percentiles
from scipy import stats

percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
forecast_percentiles = {}

for p in percentiles:
    value = stats.norm.ppf(p/100, loc=forecast_mean, scale=forecast_std)
    forecast_percentiles[p] = value
    print(f"  {p:2d}th percentile: {value:.3f}%")

# Alternative: Use recent range as guide
print("\n" + "=" * 70)
print("ALTERNATIVE SCENARIOS")
print("=" * 70)

recent_min = df['yield'].tail(20).min()
recent_max = df['yield'].tail(20).max()
recent_mean = df['yield'].tail(20).mean()

print(f"\nRecent 20-day range-based estimate:")
print(f"  Recent low: {recent_min:.2f}%")
print(f"  Recent mean: {recent_mean:.2f}%")
print(f"  Recent high: {recent_max:.2f}%")

# Scenario analysis
print("\n" + "=" * 70)
print("KEY SCENARIOS FOR DECEMBER 17, 2025")
print("=" * 70)

print("\n1. BEARISH (Yields Rise):")
print("   - Fed guidance suggests fewer cuts in 2026")
print("   - Bond auctions show weak demand")
print("   - Inflation concerns persist")
print(f"   Estimate: {current_yield + 0.10:.2f}% - {current_yield + 0.20:.2f}%")

print("\n2. BASE CASE (Modest Rise):")
print("   - Recent upward momentum continues")
print("   - Fed cuts but signals caution")
print("   - Market consolidates recent gains")
print(f"   Estimate: {current_yield:.2f}% - {current_yield + 0.08:.2f}%")

print("\n3. NEUTRAL (Little Change):")
print("   - Fed cut offsets other pressures")
print("   - Market awaits more data")
print(f"   Estimate: {current_yield - 0.05:.2f}% - {current_yield + 0.05:.2f}%")

print("\n4. BULLISH (Yields Fall):")
print("   - Fed signals more aggressive easing")
print("   - Risk-off sentiment drives demand")
print("   - Economic data weakens")
print(f"   Estimate: {current_yield - 0.15:.2f}% - {current_yield - 0.05:.2f}%")

# Proposed distribution
print("\n" + "=" * 70)
print("PROPOSED FORECAST DISTRIBUTION")
print("=" * 70)

# Given the strong recent upward momentum and short timeframe,
# I'll center the distribution slightly above current levels
# with appropriate uncertainty

proposed_median = 3.95  # Slight rise from current 3.94%
proposed_std = 0.08  # ~8 bps standard deviation

print(f"\nProposed parameters:")
print(f"  Median (50th percentile): {proposed_median:.2f}%")
print(f"  Standard deviation: {proposed_std:.2f}%")
print(f"  10th-90th percentile range: ~{2 * 1.28 * proposed_std:.2f} bps")

print("\nProposed percentile values:")
final_forecast = {}
for p in percentiles:
    value = stats.norm.ppf(p/100, loc=proposed_median, scale=proposed_std)
    final_forecast[p] = value
    print(f"  {p:2d}th percentile: {value:.3f}%")

# Check bounds
lower_bound = 3.18291
upper_bound = 5.33623

print(f"\n" + "=" * 70)
print("BOUNDS CHECK")
print("=" * 70)
print(f"Question lower bound: {lower_bound:.2f}%")
print(f"Question upper bound: {upper_bound:.2f}%")
print(f"Forecast 1st percentile: {final_forecast[1]:.3f}%")
print(f"Forecast 99th percentile: {final_forecast[99]:.3f}%")

within_bounds = (final_forecast[1] > lower_bound and final_forecast[99] < upper_bound)
print(f"\nForecast within bounds: {within_bounds}")

print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"""
The 7-year Treasury yield has shown strong upward momentum recently,
rising from 3.82% on Dec 3 to 3.94% on Dec 8 (12 bps in 5 days).

Key factors for the 8-day forecast period:
- Fed meeting this week (likely rate cut but cautious guidance)
- Multiple Treasury auctions (potential supply pressure)
- Strong recent upward trend
- Short forecast horizon limits extreme moves

The forecast centers around 3.95% with moderate uncertainty,
reflecting continuation of recent trends with some mean reversion.
The 10th-90th percentile range of ~20 bps captures realistic
uncertainty over a 6-trading-day period.
""")
