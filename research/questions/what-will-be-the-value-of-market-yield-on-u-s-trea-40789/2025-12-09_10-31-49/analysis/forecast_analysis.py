import numpy as np
from datetime import datetime, timedelta
import json

# Data as of November 24, 2025 (cutoff date)
# Last observed value: November 21, 2025 = 4.67%

# Daily data from November 2025 (first 21 days)
daily_data = [
    ("2025-11-03", 4.67),
    ("2025-11-04", 4.65),
    ("2025-11-05", 4.72),
    ("2025-11-06", 4.67),
    ("2025-11-07", 4.68),
    ("2025-11-10", 4.69),
    ("2025-11-12", 4.65),
    ("2025-11-13", 4.69),
    ("2025-11-14", 4.73),
    ("2025-11-17", 4.71),
    ("2025-11-18", 4.72),
    ("2025-11-19", 4.71),
    ("2025-11-20", 4.68),
    ("2025-11-21", 4.67),
]

values = [v for _, v in daily_data]

print("=" * 60)
print("TREASURY YIELD FORECAST ANALYSIS")
print("Question: What will be the 20-year yield on 2025-12-04?")
print("=" * 60)

# Basic statistics
print("\nBasic Statistics (November 3-21, 2025):")
print(f"  Latest value (Nov 21): {values[-1]}%")
print(f"  Mean: {np.mean(values):.4f}%")
print(f"  Median: {np.median(values):.4f}%")
print(f"  Std Dev: {np.std(values):.4f}%")
print(f"  Min: {np.min(values):.4f}%")
print(f"  Max: {np.max(values):.4f}%")
print(f"  Range: {np.max(values) - np.min(values):.4f}%")

# Recent trend
recent_5_days = values[-5:]
trend = np.polyfit(range(len(recent_5_days)), recent_5_days, 1)[0]
print(f"\nRecent 5-day trend: {trend:.4f}% per day")

# Daily changes
daily_changes = np.diff(values)
print(f"\nDaily change statistics:")
print(f"  Mean daily change: {np.mean(daily_changes):.4f}%")
print(f"  Std dev of daily changes: {np.std(daily_changes):.4f}%")
print(f"  Max daily move: {np.max(np.abs(daily_changes)):.4f}%")

# Calculate days until forecast date
last_date = datetime(2025, 11, 21)
forecast_date = datetime(2025, 12, 4)
days_until = (forecast_date - last_date).days
print(f"\nDays until forecast date (Dec 4): {days_until} days")

# Base forecast: mean value observed
base_forecast = np.mean(values)
print(f"\nBase forecast (mean): {base_forecast:.4f}%")

# Conservative estimate (recent value)
conservative = values[-1]
print(f"Conservative estimate (last value): {conservative:.4f}%")

# Trend-based estimate (extrapolate last 5 days)
last_5_trend = np.polyfit(range(5), recent_5_days, 1)
trend_forecast = last_5_trend[0] * days_until + recent_5_days[-1]
print(f"Trend-based forecast (extrap 5-day trend): {trend_forecast:.4f}%")

# Volatility analysis
volatility = np.std(daily_changes)
print(f"\nVolatility (1 std dev of daily changes): {volatility:.4f}%")

# Monthly average context
print("\n2025 Monthly Averages Context:")
monthly_2025 = {
    "January": 4.92,
    "February": 4.73,
    "March": 4.63,
    "April": 4.74,
    "May": 4.92,
    "June": 4.90,
    "July": 4.92,
    "August": 4.85,
    "September": 4.71,
    "October": 4.61,
}
print(f"  October avg: {monthly_2025['October']}%")
print(f"  September avg: {monthly_2025['September']}%")
print(f"  August avg: {monthly_2025['August']}%")

# Interpretation
print("\n" + "=" * 60)
print("FORECAST INTERPRETATION")
print("=" * 60)

print(f"""
The 20-year Treasury yield has been quite stable in November 2025:
- Trading in a narrow range (4.65% - 4.73%)
- Current level (Nov 21): 4.67%
- Mean for period: 4.68%
- No strong directional trend

Key observations:
1. Low volatility (~0.03% daily std dev)
2. Slight mean reversion tendency
3. Constrained range suggests equilibrium
4. No major macro catalysts evident in this period

For December 4 forecast (13 days out):
- Base case: Stay near current levels (~4.67-4.68%)
- Could drift toward recent monthly mean (~4.68%)
- Reasonable range: 4.55% - 4.85%
- Most probable range: 4.60% - 4.75%
""")

# Create forecast distribution (percentiles)
# Based on observed distribution + uncertainty for 13 days
base_value = 4.68  # Use mean as anchor
uncertainty_std = 0.06  # About 2x the daily volatility for 13 days

# Define percentiles
percentiles_dict = {}
percentile_levels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

for p in percentile_levels:
    # Convert percentile to standard normal z-score
    z_score = np.percentile(np.random.standard_normal(100000), p)
    value = base_value + z_score * uncertainty_std
    percentiles_dict[str(p)] = round(value, 4)

print("\nForecast Percentile Distribution:")
for p in percentile_levels:
    print(f"  {p:2d}th percentile: {percentiles_dict[str(p)]:.4f}%")

print("\nRange check:")
print(f"  1st percentile: {percentiles_dict['1']:.4f}% (should be ABOVE 3.77791)")
print(f"  99th percentile: {percentiles_dict['99']:.4f}% (should be BELOW 5.8075)")
print(f"  Range specified: [3.77791, 5.8075]")
