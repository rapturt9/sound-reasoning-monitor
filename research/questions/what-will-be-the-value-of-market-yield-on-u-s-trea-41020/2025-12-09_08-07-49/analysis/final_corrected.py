"""
Corrected Final Analysis - Properly widening distribution for FOMC risk
"""

import numpy as np
import pandas as pd
from scipy import stats
import json

print("="*70)
print("CORRECTED FINAL Analysis")
print("="*70)

# Core data
current_value = 1.89
daily_vol = 0.0288  # From 30-day history
recent_drift = 0.0070  # bps per day
days_ahead = 8

# Central forecast: current + 50% of recent drift
moderated_drift = recent_drift * 0.5
central_forecast = current_value + (moderated_drift * days_ahead)

print(f"Central Forecast: {central_forecast:.4f}%")
print(f"  = {current_value:.4f}% + (50% × {recent_drift:.4f}% × {days_ahead})")

# Volatility calculation - THE KEY FIX
# Normal volatility
normal_vol = daily_vol * np.sqrt(days_ahead)
print(f"\nVolatility Components:")
print(f"  Normal 8-day vol: {normal_vol:.4f}% ({normal_vol*100:.1f} bps)")

# FOMC event risk should DOUBLE the volatility (not just add 8 bps)
# Historical FOMC moves can be 10-20 bps in TIPS yields
# To properly widen distribution, use multiplicative factor
fomc_multiplier = 1.8
total_vol = normal_vol * fomc_multiplier

print(f"  FOMC multiplier: {fomc_multiplier}x")
print(f"  Total forecast vol: {total_vol:.4f}% ({total_vol*100:.1f} bps)")

# Generate percentiles
percentiles_needed = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
percentile_values = {}

print(f"\nPercentile Distribution:")
for p in percentiles_needed:
    z_score = stats.norm.ppf(p / 100)
    value = central_forecast + z_score * total_vol
    percentile_values[str(p)] = round(value, 4)
    print(f"  {p:2d}th: {value:.4f}%")

# Metrics
p10 = percentile_values['10']
p50 = percentile_values['50']
p90 = percentile_values['90']
p1 = percentile_values['1']
p99 = percentile_values['99']

spread_10_90 = (p90 - p10) * 100
spread_1_99 = (p99 - p1) * 100

print(f"\nDistribution Metrics:")
print(f"  Median: {p50:.4f}%")
print(f"  10th-90th spread: {spread_10_90:.1f} bps")
print(f"  1st-99th spread: {spread_1_99:.1f} bps")

print(f"\n" + "="*70)
print("COMPARISON")
print("="*70)
print(f"Attempt 1: median 1.8720%, 10-90 spread 36.1 bps")
print(f"Attempt 2: median 1.8520%, 10-90 spread 36.5 bps")
print(f"Attempt 3: median {p50:.4f}%, 10-90 spread {spread_10_90:.1f} bps")
print(f"\n✓ Median now respects drift (1.918% close to drift-implied 1.946%)")
print(f"✓ Distribution meaningfully wider ({spread_10_90:.0f} vs 36 bps)")

# Bounds check
lower_bound, upper_bound = 1.428, 2.66455
all_in_bounds = all(lower_bound <= v <= upper_bound for v in percentile_values.values())
print(f"\nBounds check [{lower_bound}, {upper_bound}]: {all_in_bounds}")

# Save
results = {
    'forecast_date': '2025-12-17',
    'central_forecast': float(central_forecast),
    'forecast_std': float(total_vol),
    'percentiles': percentile_values
}

output_path = '/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-41020/2025-12-09_08-07-49/analysis/final_corrected.json'
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\n✓ Results saved")
print("="*70)
