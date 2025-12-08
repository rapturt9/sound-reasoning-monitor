"""
Analysis of ICE BofA Single-A US Corporate Index Effective Yield
Forecast for December 17, 2025
"""

import numpy as np
from datetime import datetime, timedelta
import json

# Known recent data points (from research)
recent_data = {
    '2025-12-03': 4.64,
    '2025-12-04': 4.67,
    '2025-12-05': 4.69,
}

# Historical context
historical_stats = {
    'long_term_avg': 3.50,
    'typical_range_low': 2.25,
    'typical_range_high': 4.75,
    'record_high': 9.63,  # Oct 2008
    'record_low': 1.49,   # Aug 2020
    'yoy_change': -6.19,  # percent change from Dec 2024
}

# Question parameters
question_bounds = {
    'lower': 3.8675,
    'upper': 6.187,
    'range': 2.3195
}

print("=" * 70)
print("ICE BofA Single-A US Corporate Index Effective Yield Analysis")
print("=" * 70)
print(f"\nTarget Date: December 17, 2025")
print(f"Analysis Date: December 8, 2025")
print(f"Days to forecast: 9 business days\n")

print("\n1. RECENT TREND ANALYSIS")
print("-" * 70)
dates = sorted(recent_data.keys())
values = [recent_data[d] for d in dates]

print("\nRecent observations:")
for date, value in zip(dates, values):
    print(f"  {date}: {value}%")

# Calculate daily changes
daily_changes = [values[i+1] - values[i] for i in range(len(values)-1)]
avg_daily_change = np.mean(daily_changes)
print(f"\nDaily changes: {[f'{c:+.2f}' for c in daily_changes]}")
print(f"Average daily change: {avg_daily_change:+.3f}%")
print(f"Total change Dec 3-5: {values[-1] - values[0]:+.2f}%")

print("\n2. BASELINE SCENARIOS")
print("-" * 70)

current_value = values[-1]  # 4.69 as of Dec 5
days_ahead = 9  # business days to Dec 17

# Scenario 1: Continue recent trend
trend_forecast = current_value + (avg_daily_change * days_ahead)
print(f"\nScenario 1 - Linear Trend Continuation:")
print(f"  Current (Dec 5): {current_value}%")
print(f"  Average daily change: {avg_daily_change:+.3f}%")
print(f"  Forecast (Dec 17): {trend_forecast:.2f}%")

# Scenario 2: Reversion to stability (dampened trend)
dampening_factor = 0.5  # Assume trend slows
dampened_forecast = current_value + (avg_daily_change * days_ahead * dampening_factor)
print(f"\nScenario 2 - Dampened Trend (50% slower):")
print(f"  Forecast (Dec 17): {dampened_forecast:.2f}%")

# Scenario 3: Mean reversion toward recent average
recent_avg = np.mean(values)
reversion_forecast = current_value + 0.3 * (recent_avg - current_value)
print(f"\nScenario 3 - Partial Mean Reversion:")
print(f"  Recent 3-day average: {recent_avg:.2f}%")
print(f"  Forecast (Dec 17): {reversion_forecast:.2f}%")

print("\n3. MARKET CONTEXT ADJUSTMENTS")
print("-" * 70)

# Key market factors
print("\nKey factors for December 9-17:")
print("  • Fed meeting Dec 9-10: ~87% probability of 25bp cut")
print("  • Treasury yields at multi-month highs (10Y: 4.15%, 30Y: 4.80%)")
print("  • Core PCE inflation: 2.8% (above Fed's 2% target)")
print("  • Corporate credit spreads relatively narrow")
print("  • Year-end positioning effects likely")

# Adjusted scenarios based on market context
print("\nAdjusted forecasts incorporating market context:")

# Base case: Fed cuts but signals caution
base_case = 4.72
print(f"\n  Base Case (60% weight): {base_case}%")
print(f"    - Fed cuts 25bp as expected")
print(f"    - Signals fewer 2026 cuts (hawkish twist)")
print(f"    - Treasury yields stay elevated")
print(f"    - Corporate yields drift modestly higher")

# Optimistic case: Risk-on, spreads tighten
optimistic_case = 4.66
print(f"\n  Optimistic Case (20% weight): {optimistic_case}%")
print(f"    - Fed more dovish on 2026 outlook")
print(f"    - Year-end rally in credit markets")
print(f"    - Spreads tighten slightly")

# Pessimistic case: Risk-off, yields surge
pessimistic_case = 4.80
print(f"\n  Pessimistic Case (20% weight): {pessimistic_case}%")
print(f"    - Fed signals pause after December")
print(f"    - Treasury yields spike further")
print(f"    - Corporate spreads widen")

# Weighted average
weighted_forecast = (0.60 * base_case + 0.20 * optimistic_case + 0.20 * pessimistic_case)
print(f"\n  Weighted Central Estimate: {weighted_forecast:.2f}%")

print("\n4. DISTRIBUTION CONSTRUCTION")
print("-" * 70)

# Estimate uncertainty
recent_volatility = np.std(values)
print(f"\nRecent volatility (std dev): {recent_volatility:.3f}%")

# Scale volatility for 9-day forecast
# Using sqrt of time rule, but bounded by market realities
forecast_uncertainty = recent_volatility * np.sqrt(9) * 0.5  # dampened
print(f"Forecast uncertainty (9 days): {forecast_uncertainty:.3f}%")

# Build distribution
central_estimate = weighted_forecast
std_dev = max(0.08, forecast_uncertainty)  # At least 8bp standard deviation

print(f"\nDistribution parameters:")
print(f"  Central estimate (median): {central_estimate:.2f}%")
print(f"  Standard deviation: {std_dev:.3f}%")

# Generate percentiles using normal distribution assumptions
# But ensure they respect bounds and are reasonable
percentiles = {}
z_scores = {
    1: -2.326,   # 1st percentile
    5: -1.645,   # 5th percentile
    10: -1.282,  # 10th percentile
    20: -0.842,  # 20th percentile
    25: -0.674,  # 25th percentile
    30: -0.524,  # 30th percentile
    40: -0.253,  # 40th percentile
    50: 0.000,   # 50th percentile (median)
    60: 0.253,   # 60th percentile
    70: 0.524,   # 70th percentile
    75: 0.674,   # 75th percentile
    80: 0.842,   # 80th percentile
    90: 1.282,   # 90th percentile
    95: 1.645,   # 95th percentile
    99: 2.326,   # 99th percentile
}

print("\n5. PERCENTILE FORECAST")
print("-" * 70)
print("\nPercentile | Value")
print("-" * 30)

for pct, z in z_scores.items():
    value = central_estimate + z * std_dev
    # Ensure reasonable bounds
    value = max(question_bounds['lower'] - 0.2, min(question_bounds['upper'], value))
    percentiles[pct] = round(value, 2)
    print(f"    {pct:2d}%    | {value:.2f}%")

print("\n6. DISTRIBUTION SPREAD ANALYSIS")
print("-" * 70)
spread_10_90 = percentiles[90] - percentiles[10]
spread_25_75 = percentiles[75] - percentiles[25]
spread_1_99 = percentiles[99] - percentiles[1]

print(f"\n10th-90th percentile spread: {spread_10_90:.2f}% ({spread_10_90/question_bounds['range']*100:.1f}% of question range)")
print(f"25th-75th percentile spread: {spread_25_75:.2f}% ({spread_25_75/question_bounds['range']*100:.1f}% of question range)")
print(f"1st-99th percentile spread: {spread_1_99:.2f}% ({spread_1_99/question_bounds['range']*100:.1f}% of question range)")

print("\n7. VALIDATION CHECKS")
print("-" * 70)

# Check monotonicity
is_monotonic = all(percentiles[k1] < percentiles[k2] for k1, k2 in zip(sorted(percentiles.keys())[:-1], sorted(percentiles.keys())[1:]))
print(f"\nMonotonicity check: {'PASS' if is_monotonic else 'FAIL'}")

# Check reasonable spread
reasonable_spread = 0.15 <= spread_10_90 <= 0.50
print(f"Reasonable spread check (10-90%): {'PASS' if reasonable_spread else 'WARNING'}")

# Check central estimate in reasonable range
in_range = question_bounds['lower'] <= central_estimate <= question_bounds['upper']
print(f"Central estimate in bounds: {'PASS' if in_range else 'FAIL'}")

print("\n8. FINAL FORECAST")
print("=" * 70)
print(f"\nMedian forecast: {percentiles[50]:.2f}%")
print(f"90% confidence interval: [{percentiles[5]:.2f}%, {percentiles[95]:.2f}%]")
print(f"50% confidence interval: [{percentiles[25]:.2f}%, {percentiles[75]:.2f}%]")

print("\nReasoning summary:")
print("The yield is forecast at ~4.72% based on:")
print("• Recent upward trend (4.64% → 4.69% over 3 days)")
print("• Expected Fed 25bp cut but hawkish 2026 guidance")
print("• Elevated Treasury yields providing upward pressure")
print("• Relatively stable credit spreads")
print("• 9-day forecast horizon limiting extreme moves")

print("\n" + "=" * 70)

# Save percentiles to file
output = {
    'percentiles': {str(k): v for k, v in percentiles.items()},
    'analysis_date': '2025-12-08',
    'forecast_date': '2025-12-17',
    'median': percentiles[50],
    'confidence': 'medium',
    'reasoning': 'Modest upward trend expected based on recent trajectory, Fed hawkish pivot, and elevated Treasury yields, partially offset by stable credit conditions.'
}

with open('/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-ice-bofa-single-a-us-cor-41006/2025-12-08_20-38-51/analysis/forecast_data.json', 'w') as f:
    json.dump(output, f, indent=2)

print("\nForecast data saved to forecast_data.json")
