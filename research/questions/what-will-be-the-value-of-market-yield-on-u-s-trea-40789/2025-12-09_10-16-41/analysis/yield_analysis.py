#!/usr/bin/env python3
"""
Analysis of US Treasury 20-Year Yield
Forecast for December 4, 2025 based on data as of November 24, 2025
"""

import numpy as np
from datetime import datetime, timedelta
import json

# Historical data from November 2025 (daily)
november_data = {
    '11/21/2025': 4.67,
    '11/20/2025': 4.68,
    '11/19/2025': 4.71,
    '11/18/2025': 4.72,
    '11/17/2025': 4.71,
    '11/14/2025': 4.73,
    '11/13/2025': 4.69,
    '11/12/2025': 4.65,
    '11/10/2025': 4.69,
    '11/07/2025': 4.68,
    '11/06/2025': 4.67,
    '11/05/2025': 4.72,
    '11/04/2025': 4.65,
    '11/03/2025': 4.67,
}

# Additional monthly data for trend analysis
october_data = [4.61]  # Oct 31, 2025
september_data = [4.71]  # Sept 30, 2025

# Extract values
nov_values = list(november_data.values())
all_recent = nov_values + october_data + september_data

print("=" * 60)
print("TREASURY 20-YEAR YIELD ANALYSIS (DGS20)")
print("Forecast Date: December 4, 2025")
print("Analysis Date (Cutoff): November 24, 2025")
print("=" * 60)

print("\n1. STATISTICAL SUMMARY")
print(f"  November values: {sorted(nov_values)}")
print(f"  Min: {min(nov_values):.2f}%")
print(f"  Max: {max(nov_values):.2f}%")
print(f"  Mean: {np.mean(nov_values):.2f}%")
print(f"  Median: {np.median(nov_values):.2f}%")
print(f"  Std Dev: {np.std(nov_values):.4f}%")
print(f"  Range: {max(nov_values) - min(nov_values):.2f}%")

print("\n2. RECENT TREND ANALYSIS")
# Get the most recent week
recent_week = nov_values[-3:]
print(f"  Last 3 trading days: {recent_week}")
print(f"  Mean (last 3 days): {np.mean(recent_week):.2f}%")
print(f"  Trend: ", end="")
if recent_week[-1] < recent_week[0]:
    print(f"Declining (from {recent_week[0]} to {recent_week[-1]})")
else:
    print(f"Rising (from {recent_week[0]} to {recent_week[-1]})")

print("\n3. DAILY VOLATILITY ANALYSIS")
daily_changes = []
for i in range(len(nov_values) - 1):
    change = nov_values[i+1] - nov_values[i]
    daily_changes.append(change)

daily_changes_abs = [abs(c) for c in daily_changes]
print(f"  Average daily change (absolute): {np.mean(daily_changes_abs):.4f}%")
print(f"  Max daily move: {max(daily_changes_abs):.4f}%")
print(f"  Median daily move: {np.median(daily_changes_abs):.4f}%")

print("\n4. FORECAST CONSIDERATIONS")
days_to_forecast = 10  # Nov 24 to Dec 4
print(f"  Days from cutoff to forecast date: {days_to_forecast}")
print(f"  Trading days (approximate): ~{int(days_to_forecast * 0.7)}")

print("\n5. PROBABILITY DISTRIBUTION FRAMEWORK")
last_value = 4.68  # Nov 20 official value mentioned in question
mean_recent = np.mean(nov_values)
std_recent = np.std(nov_values)
print(f"  Last official value (Nov 20): {last_value}%")
print(f"  Mean of November data: {mean_recent:.2f}%")
print(f"  Standard deviation: {std_recent:.4f}%")

# Create percentile forecasts
# Base case: Random walk with slight mean reversion
# Given short time horizon (10 days), major moves are unlikely

print("\n6. SCENARIO ANALYSIS")
print(f"  Central estimate (mean reversion): {mean_recent:.2f}%")
print(f"  Bull case (lower yields): {mean_recent - 0.30:.2f}%")
print(f"  Bear case (higher yields): {mean_recent + 0.30:.2f}%")

# Calculate percentiles for forecast
# Using Normal distribution with observed statistics
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

# Distribution parameters: centered around recent mean with limited volatility
center = 4.68  # Last known value
# For 10-day forecast, expect std dev of ~0.15% (about 15 basis points)
forecast_std = 0.15

forecast_percentiles = {}
for p in percentiles:
    # Use normal distribution
    z_score = np.percentile(np.random.standard_normal(10000), p)
    value = center + z_score * forecast_std
    forecast_percentiles[str(p)] = round(value, 4)

print("\n7. PROBABILITY DISTRIBUTION (PERCENTILES)")
print("  Percentile | Yield Value (%)")
print("  " + "-" * 28)
for p in percentiles:
    print(f"  {p:>3}        | {forecast_percentiles[str(p)]:.4f}")

# Verify it's strictly increasing
print("\n8. VALIDATION")
percentile_values = [forecast_percentiles[str(p)] for p in percentiles]
is_increasing = all(percentile_values[i] <= percentile_values[i+1] for i in range(len(percentile_values)-1))
print(f"  Values strictly increasing: {is_increasing}")
print(f"  Min forecast: {min(percentile_values):.4f}%")
print(f"  Max forecast: {max(percentile_values):.4f}%")
print(f"  Range: {max(percentile_values) - min(percentile_values):.4f}%")

print("\n9. REASONING FOR FORECAST")
print(f"""
  - Current level (Nov 20-21): 4.67-4.68%
  - Recent range: 4.61% to 4.73%
  - Fed policy: Cautious on rate cuts in December
  - Inflation: Sticky at 3.0% (above 2% target)
  - Time horizon: Only 10 calendar days (~7 trading days)

  SHORT-TERM FORECAST (10-day horizon):
  - Limited time for major economic data releases
  - Most likely outcome: Stay near current levels
  - Normal daily volatility: ~0.03-0.05%
  - 10-day volatility estimate: ~0.10-0.20%

  DISTRIBUTION SHAPE:
  - Roughly normal around current ~4.68%
  - 10th-90th spread: ~0.30% (30 basis points)
  - Tail risk: Fed comments or inflation data could move market
""")

# Export for submission
submission_data = {
    "forecast_date": "2025-12-04",
    "cutoff_date": "2025-11-24",
    "last_known_value": 4.68,
    "forecast_mean": round(center, 4),
    "forecast_std": forecast_std,
    "percentiles": forecast_percentiles,
    "reasoning": "10-day forecast based on mean reversion with limited volatility. Fed caution and sticky inflation support range-bound trading."
}

with open('submission_forecast.json', 'w') as f:
    json.dump(submission_data, f, indent=2)

print("\n10. FORECAST EXPORTED")
print("  File: submission_forecast.json")
