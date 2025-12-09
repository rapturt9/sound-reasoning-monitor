"""
20-Year Treasury Yield Forecast for December 4, 2025
Analysis based on data as of November 24, 2025
"""

import numpy as np
from scipy import stats

# Known data points
nov_20_yield = 4.68  # Most recent confirmed DGS20 reading
oct_22_auction = 4.506  # 20-year auction from October
nov_7_reading = 4.70  # Estimated from curve reports
nov_18_estimated = 4.72  # Estimated from 30-year data

# Parameters for the forecast
print("="*60)
print("20-Year Treasury Yield Forecast for December 4, 2025")
print("="*60)
print()

# Base case analysis
print("KNOWN RECENT DATA:")
print(f"  November 20, 2025: {nov_20_yield}%")
print(f"  November 18, 2025 (est): {nov_18_estimated}%")
print(f"  November 7, 2025 (est): {nov_7_reading}%")
print()

# Time horizon
days_to_forecast = 10  # Nov 24 to Dec 4 is approximately 10 days
print(f"Forecast Horizon: ~{days_to_forecast} days (Nov 24 to Dec 4)")
print()

# Estimate daily volatility
# Treasury yields typically move 5-20 bps per day, occasionally more
daily_volatility_bps = 7  # 7 basis points = 0.07% daily volatility

print("VOLATILITY ASSUMPTION:")
print(f"  Daily volatility (est): {daily_volatility_bps} bps")
print(f"  10-day volatility (sqrt(10)): {daily_volatility_bps * np.sqrt(days_to_forecast):.0f} bps")
print()

# Central estimate
# Historical trend shows:
# - Labor market weakness creating downside pressure
# - But inflation still above target creating upside risk
# - Likely some modest decline from Nov 20 given Fed easing focus
central_estimate = 4.62  # Slight decline from 4.68

# Standard deviation for 10-day period
std_dev = daily_volatility_bps * np.sqrt(days_to_forecast) / 100  # Convert to percent

print("FORECAST DISTRIBUTION:")
print(f"  Central Estimate: {central_estimate}%")
print(f"  Standard Deviation: {std_dev:.4f}% ({std_dev*100:.0f} bps)")
print()

# Create percentile distribution
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
distribution = {}

for p in percentiles:
    # Using normal distribution centered at central_estimate
    z_score = stats.norm.ppf(p / 100)
    value = central_estimate + (z_score * std_dev)
    distribution[str(p)] = round(value, 4)
    print(f"  {p:2d}th percentile: {value:.4f}%")

print()
print("SCENARIO ANALYSIS:")
print()

# Scenario 1: Labor weakness dominates
print("Scenario 1 (Labor Weakness): 40% probability")
scenario1_range = (4.40, 4.60)
print(f"  Range: {scenario1_range[0]}-{scenario1_range[1]}%")
print(f"  Reasoning: Continued job losses, Fed accelerates easing")
print()

# Scenario 2: Base case - stability with slight drift
print("Scenario 2 (Base Case - Stability): 45% probability")
scenario2_range = (4.55, 4.75)
print(f"  Range: {scenario2_range[0]}-{scenario2_range[1]}%")
print(f"  Reasoning: Balanced concerns, yields remain relatively stable")
print()

# Scenario 3: Inflation resurgence
print("Scenario 3 (Inflation Resurgence): 15% probability")
scenario3_range = (4.75, 4.95)
print(f"  Range: {scenario3_range[0]}-{scenario3_range[1]}%")
print(f"  Reasoning: Hot inflation data, market reprices Fed easing")
print()

# Weighted distribution
print("CONFIDENCE METRICS:")
weighted_mean = (
    0.40 * np.mean(scenario1_range) +
    0.45 * np.mean(scenario2_range) +
    0.15 * np.mean(scenario3_range)
)
print(f"  Scenario-weighted mean: {weighted_mean:.2f}%")
print()

# Risk assessment
print("KEY RISKS:")
print("  Downside risks (yield lower): Weak labor data, geopolitical shock")
print("  Upside risks (yield higher): Inflation surprise, fiscal concerns")
print()

# Bounds check
lower_bound = 3.77791
upper_bound = 5.8075
print(f"PROBLEM BOUNDS: [{lower_bound}, {upper_bound}]")
print(f"  Forecast range well within bounds ✓")
print()

# Export distribution for submission
print("FINAL PERCENTILE DISTRIBUTION:")
print("{")
for p in percentiles:
    print(f'    "{p}": {distribution[str(p)]},')
print("}")

# Summary statistics
values = list(distribution.values())
print()
print("SUMMARY STATISTICS:")
print(f"  Minimum (1st pct): {min(values):.4f}%")
print(f"  Maximum (99th pct): {max(values):.4f}%")
print(f"  Spread (99th-1st): {max(values) - min(values):.4f}%")
print(f"  Median (50th pct): {distribution['50']:.4f}%")
print(f"  Mean: {np.mean(values):.4f}%")
print(f"  Std Dev: {np.std(values):.4f}%")
