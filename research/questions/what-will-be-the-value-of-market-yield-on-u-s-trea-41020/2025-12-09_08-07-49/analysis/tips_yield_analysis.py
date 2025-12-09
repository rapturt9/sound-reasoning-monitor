"""
Analysis of 10-Year TIPS Yield (DFII10) for December 17, 2025 forecast
"""

import numpy as np
import pandas as pd
from scipy import stats
import json

# Recent data points from FRED (December 2025)
recent_data = {
    '2025-12-01': 1.85,
    '2025-12-02': 1.85,
    '2025-12-03': 1.82,
    '2025-12-04': 1.85,
    '2025-12-05': 1.88,
    '2025-12-08': 1.89  # From Trading Economics
}

# Convert to pandas series
dates = pd.to_datetime(list(recent_data.keys()))
values = np.array(list(recent_data.values()))

print("="*60)
print("10-Year TIPS Yield (DFII10) Analysis")
print("="*60)
print("\nRecent Data Points:")
for date, value in recent_data.items():
    print(f"  {date}: {value}%")

# Calculate statistics
current_value = values[-1]
mean_value = np.mean(values)
std_dev = np.std(values, ddof=1)
min_value = np.min(values)
max_value = np.max(values)

print(f"\nCurrent Value (Dec 8): {current_value}%")
print(f"Mean (Last 6 days): {mean_value:.4f}%")
print(f"Std Dev: {std_dev:.4f}%")
print(f"Range: {min_value}% - {max_value}%")

# Calculate daily changes
daily_changes = np.diff(values)
print(f"\nDaily Changes:")
for i, change in enumerate(daily_changes):
    print(f"  Day {i+1}: {change:+.2f} bps")

avg_abs_change = np.mean(np.abs(daily_changes))
print(f"\nAverage Absolute Daily Change: {avg_abs_change:.3f}% ({avg_abs_change*100:.1f} bps)")

# Forecast for 8 days out (Dec 17)
days_ahead = 8  # From Dec 9 to Dec 17

# Method 1: Random Walk with Drift
# Estimate drift from recent trend
drift_per_day = np.mean(daily_changes)
print(f"\nEstimated Drift per Day: {drift_per_day:.4f}% ({drift_per_day*100:.2f} bps)")

# Project forward
base_forecast = current_value + (drift_per_day * days_ahead)
print(f"Random Walk Forecast (with drift): {base_forecast:.4f}%")

# Method 2: Consider volatility scaling
# Daily volatility
daily_vol = np.std(daily_changes, ddof=1)
print(f"Daily Volatility: {daily_vol:.4f}% ({daily_vol*100:.2f} bps)")

# 8-day volatility (assuming independence)
period_vol = daily_vol * np.sqrt(days_ahead)
print(f"8-Day Volatility: {period_vol:.4f}% ({period_vol*100:.2f} bps)")

# Method 3: Central Estimate
# Given recent stability and upcoming Fed meeting, use current value with small adjustment
central_estimate = current_value
print(f"\nCentral Estimate: {central_estimate:.4f}%")

# Build percentile distribution
# Given bounds: [1.428, 2.66455]
lower_bound = 1.428
upper_bound = 2.66455

print(f"\nQuestion Bounds:")
print(f"  Lower: {lower_bound}%")
print(f"  Upper: {upper_bound}%")
print(f"  Range: {upper_bound - lower_bound:.4f}%")

# Create distribution centered on central estimate with reasonable uncertainty
# Use a normal distribution as base, then adjust

# Consider multiple scenarios:
# 1. Fed cut leads to slight decrease (weight: 40%)
# 2. Status quo / mild increase (weight: 40%)
# 3. Surprise increase due to inflation concerns (weight: 20%)

scenario_1_mean = 1.80  # Slight decrease after Fed cut
scenario_2_mean = 1.89  # Stay near current
scenario_3_mean = 1.98  # Increase

# Overall mean as weighted average
overall_mean = 0.40 * scenario_1_mean + 0.40 * scenario_2_mean + 0.20 * scenario_3_mean
print(f"\nWeighted Mean Forecast: {overall_mean:.4f}%")

# Use moderate uncertainty - about 2x the 8-day volatility to avoid overconfidence
# This accounts for event risk (FOMC meeting) and model uncertainty
forecast_std = period_vol * 2.0
print(f"Forecast Std Dev: {forecast_std:.4f}%")

# Generate percentiles using normal distribution
percentiles_needed = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
percentile_values = {}

for p in percentiles_needed:
    # Use inverse CDF (percent point function)
    z_score = stats.norm.ppf(p / 100)
    value = overall_mean + z_score * forecast_std

    # Apply bounds softly - allow going beyond but penalize
    # For now, don't hard clip to show full distribution
    percentile_values[str(p)] = round(value, 4)

print("\n" + "="*60)
print("Percentile Distribution:")
print("="*60)
for p in percentiles_needed:
    value = percentile_values[str(p)]
    print(f"  {p:2d}th percentile: {value:.4f}%")

# Calculate spread metrics
p10 = percentile_values['10']
p50 = percentile_values['50']
p90 = percentile_values['90']
iqr = percentile_values['75'] - percentile_values['25']

print(f"\nDistribution Metrics:")
print(f"  10th-90th percentile spread: {p90 - p10:.4f}% ({(p90-p10)*100:.1f} bps)")
print(f"  Interquartile range (IQR): {iqr:.4f}% ({iqr*100:.1f} bps)")
print(f"  Median: {p50:.4f}%")

# Check if values are within bounds
in_bounds = all(lower_bound <= v <= upper_bound for v in percentile_values.values())
below_lower = sum(1 for v in percentile_values.values() if v < lower_bound)
above_upper = sum(1 for v in percentile_values.values() if v > upper_bound)

print(f"\nBounds Check:")
print(f"  All within bounds: {in_bounds}")
print(f"  Below lower bound: {below_lower}/15")
print(f"  Above upper bound: {above_upper}/15")

# If we have values outside bounds, note that bounds are OPEN
if not in_bounds:
    print("\nNote: Bounds are OPEN, so values can go below/above the stated range.")

# Save results
results = {
    'forecast_date': '2025-12-17',
    'analysis_date': '2025-12-09',
    'current_value': float(current_value),
    'central_estimate': float(overall_mean),
    'forecast_std': float(forecast_std),
    'percentiles': percentile_values,
    'recent_stats': {
        'mean': float(mean_value),
        'std': float(std_dev),
        'min': float(min_value),
        'max': float(max_value),
        'daily_vol': float(daily_vol),
        'period_vol': float(period_vol)
    }
}

with open('/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-41020/2025-12-09_08-07-49/analysis/forecast_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n" + "="*60)
print("Results saved to forecast_results.json")
print("="*60)

# Recommendation
print("\n" + "="*60)
print("FORECAST SUMMARY")
print("="*60)
print(f"Target Date: December 17, 2025")
print(f"Current Value: {current_value}%")
print(f"Expected Value: {overall_mean:.2f}%")
print(f"Expected Range (10th-90th): {p10:.2f}% - {p90:.2f}%")
print(f"Confidence: Medium")
print("\nKey Factors:")
print("  • Fed rate cut likely priced in")
print("  • Short time horizon limits volatility")
print("  • Recent trend shows stability with mild upward bias")
print("  • FOMC meeting (Dec 9-10) is key near-term event")
print("="*60)
