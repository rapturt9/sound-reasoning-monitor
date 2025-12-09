"""
Analysis of 20-Year Treasury Yield for December 4, 2025

This script analyzes historical patterns and creates a forecast distribution
for the DGS20 (20-year constant maturity Treasury yield) on December 4, 2025.
"""

import numpy as np
from datetime import datetime, timedelta

# Key data points
baseline_nov20 = 4.68  # Nov 20 value (reference point)
days_to_resolution = 10  # Nov 24 to Dec 4 (trading days)

# Historical context from research
ten_year_late_nov = 4.08  # Late November 10-year yield
yield_spread_10_20 = 0.60  # Typical 10-year to 20-year spread

# Estimated 20-year on Nov 24
estimated_nov24 = ten_year_late_nov + yield_spread_10_20  # ~4.68

print("=" * 60)
print("20-Year Treasury Yield Analysis for December 4, 2025")
print("=" * 60)
print(f"\nBaseline (Nov 20, 2025): {baseline_nov20:.2f}%")
print(f"Estimated (Nov 24, 2025): {estimated_nov24:.2f}%")
print(f"Days to Resolution: {days_to_resolution}")
print(f"10-Year Rate (Late Nov): {ten_year_late_nov:.2f}%")
print(f"Typical 10-20 Spread: {yield_spread_10_20:.2f}%")

# Analysis of volatility
# Based on research: 10-year yields ranged from ~4.0% to 4.15% in Nov
recent_volatility = 0.15  # ~15 bps volatility observed
daily_volatility = recent_volatility / np.sqrt(5)  # ~7 bps daily

print(f"\nRecent Volatility (10-year, Nov): ~{recent_volatility:.2f}%")
print(f"Estimated Daily Volatility: ~{daily_volatility*100:.1f} bps")

# Forecast scenarios
print("\n" + "=" * 60)
print("Forecast Scenarios")
print("=" * 60)

# Scenario probabilities
scenarios = {
    "Bear (Inflation/Fiscal Concerns)": {
        "prob": 0.20,
        "value": 4.90,
        "rationale": "Inflation concerns resurface, fiscal premium widens"
    },
    "Stable-to-Slight Rise (Base Case)": {
        "prob": 0.50,
        "value": 4.70,
        "rationale": "Range-bound, minimal change from Nov 24 levels"
    },
    "Bull (Labor Weakness/Rate Cuts)": {
        "prob": 0.25,
        "value": 4.45,
        "rationale": "Weak jobs data triggers rate cut expectations"
    },
    "Significant Bull (Recession Fears)": {
        "prob": 0.05,
        "value": 4.15,
        "rationale": "Major economic shock, flight to quality"
    }
}

for scenario, details in scenarios.items():
    print(f"\n{scenario}")
    print(f"  Probability: {details['prob']:.0%}")
    print(f"  Expected Value: {details['value']:.2f}%")
    print(f"  Rationale: {details['rationale']}")

# Calculate expected value
expected_value = sum(s["value"] * s["prob"] for s in scenarios.values())
print(f"\nExpected Value (Probability-Weighted): {expected_value:.3f}%")

# Distribution percentiles
# Create smooth distribution centered around expected value
central_value = expected_value
std_dev = 0.20  # Standard deviation in percentage points

percentiles = {
    1: central_value - 2.33 * std_dev,    # 1st percentile
    5: central_value - 1.645 * std_dev,   # 5th percentile
    10: central_value - 1.282 * std_dev,  # 10th percentile
    20: central_value - 0.842 * std_dev,  # 20th percentile
    25: central_value - 0.674 * std_dev,  # 25th percentile
    30: central_value - 0.524 * std_dev,  # 30th percentile
    40: central_value - 0.253 * std_dev,  # 40th percentile
    50: central_value,                     # 50th percentile (median)
    60: central_value + 0.253 * std_dev,  # 60th percentile
    70: central_value + 0.524 * std_dev,  # 70th percentile
    75: central_value + 0.674 * std_dev,  # 75th percentile
    80: central_value + 0.842 * std_dev,  # 80th percentile
    90: central_value + 1.282 * std_dev,  # 90th percentile
    95: central_value + 1.645 * std_dev,  # 95th percentile
    99: central_value + 2.33 * std_dev,   # 99th percentile
}

print("\n" + "=" * 60)
print("Forecast Distribution Percentiles")
print("=" * 60)
print(f"\nCentral Estimate: {central_value:.3f}%")
print(f"Standard Deviation: {std_dev:.3f}%")
print(f"10th-90th Range: {percentiles[10]:.3f}% to {percentiles[90]:.3f}%")
print(f"10th-90th Spread: {percentiles[90] - percentiles[10]:.3f}% ({(percentiles[90] - percentiles[10])*100:.0f} bps)")

print("\nPercentile Distribution:")
for p in sorted(percentiles.keys()):
    value = percentiles[p]
    print(f"  {p:2d}th percentile: {value:.4f}%")

# Bounds check
lower_bound = 3.77791
upper_bound = 5.8075
print(f"\nQuestion Bounds: [{lower_bound:.5f}, {upper_bound:.4f}]")
print(f"All percentiles within bounds: {all(lower_bound <= v <= upper_bound for v in percentiles.values())}")

# Output percentiles for submission
print("\n" + "=" * 60)
print("Submission Format")
print("=" * 60)
percentiles_str = {str(k): round(v, 5) for k, v in percentiles.items()}
print(f"\nPercentiles dictionary:")
import json
print(json.dumps(percentiles_str, indent=2))
