"""
Analysis of 20-Year Treasury Yield (DGS20) for December 4, 2025 forecast
Forecast made as of November 24, 2025
"""

import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# Historical data points for 20-year and 30-year Treasury yields
# Since DGS20 data is sparse in articles, we use 30-year as proxy (typically 10-20 bps higher)

data_30yr = {
    'July 3': 4.86,
    'July 11': 4.96,
    'August 1': 4.23,  # Lowest in 3 months
    'September (end)': 4.15,  # Inferred from context
    'October 6': 4.762,
    'October 17': 4.02,  # 10-year low
    'October 22 (auction)': 4.506,
    'November 7': 4.70,
    'November 13': 4.68,  # DGS20 mentioned as ~4.68
}

# 20-year yields specifically mentioned
data_20yr = {
    'October 22 (auction)': 4.506,
    'November 20': 4.68,  # Question baseline
}

# 10-year yields for correlation analysis
data_10yr = {
    'June 30': 4.30,
    'July 3': 4.35,
    'July 11': 4.43,
    'August 1': 4.23,
    'October 16': 3.99,
    'October 17': 4.02,
    'November 5': 4.15,
    'November 7': 4.09,
    'November 12': 4.064,
    'November 14': 4.10,
    'November (mid)': 4.09,
}

print("=" * 70)
print("20-YEAR TREASURY YIELD (DGS20) FORECAST ANALYSIS")
print("Forecast Date: December 4, 2025")
print("Analysis Date: November 24, 2025")
print("=" * 70)

print("\n--- Historical 20-Year Data ---")
for date, yield_val in data_20yr.items():
    print(f"{date:20s}: {yield_val:.3f}%")

print("\n--- 30-Year Yield Pattern (proxy) ---")
for date, yield_val in data_30yr.items():
    print(f"{date:20s}: {yield_val:.3f}%")

print("\n--- 10-Year Yield Pattern ---")
for date, yield_val in data_10yr.items():
    print(f"{date:20s}: {yield_val:.3f}%")

# Estimate 20-year yield from 10-year using typical spread
print("\n--- Spread Analysis ---")
# Typical 20-30 spread: 10-20 bps
# Typical 10-20 spread: 20-40 bps

spreads_10_30 = []
for date in data_30yr.keys():
    if date in ['August 1', 'October 17', 'November 7', 'November 13']:
        # Match with 10-year data approximately
        if date == 'August 1':
            spread_10_30 = data_30yr[date] - data_10yr['August 1']
        elif date == 'October 17':
            spread_10_30 = data_30yr[date] - data_10yr['October 17']
        elif date in ['November 7', 'November 13']:
            spread_10_30 = data_30yr[date] - data_10yr['November 7']
        spreads_10_30.append(spread_10_30)
        print(f"{date}: 10-30 spread = {spread_10_30:.2f} bps")

avg_10_30_spread = np.mean(spreads_10_30)
print(f"\nAverage 10-30 spread: {avg_10_30_spread:.2f} bps")

# Based on typical curve positioning:
# 10-year at ~4.09-4.10%, estimate 20-year at 4.30-4.50% range

# Latest 10-year: ~4.09%
# Estimated 20-year: 10-year + (35-40 bps)
estimated_20yr_from_10yr = 4.09 + 0.40
print(f"\nEstimated 20-year from 10-year (4.09% + 40bps): {estimated_20yr_from_10yr:.3f}%")

# Using 30-year latest as proxy
# 30-year at ~4.70%, estimate 20-year at 4.60-4.68% (10-20 bps lower)
estimated_20yr_from_30yr = 4.70 - 0.08
print(f"Estimated 20-year from 30-year (4.70% - 8bps): {estimated_20yr_from_30yr:.3f}%")

print("\n" + "=" * 70)
print("SCENARIO ANALYSIS FOR DECEMBER 4")
print("=" * 70)

# Scenario 1: No change (status quo from Nov 20)
print("\nScenario 1: No Change (Most Likely)")
print(f"  Baseline: 4.68% (Nov 20 value)")
print(f"  Probability: 35-40%")
print(f"  Rationale: Yields remain stable in range-bound market")

# Scenario 2: Modest decline (10-15 bps) - weak jobs, economic concerns
print("\nScenario 2: Modest Decline (10-15 bps)")
print(f"  Target: 4.53-4.58%")
print(f"  Probability: 30-35%")
print(f"  Rationale: Negative economic data, safe-haven demand")
print(f"  Drivers: Job weakness, consumer confidence collapse")

# Scenario 3: Further decline (20-30 bps) - recession fears
print("\nScenario 3: Significant Decline (20-30 bps)")
print(f"  Target: 4.38-4.48%")
print(f"  Probability: 15-20%")
print(f"  Rationale: Flight to safety if economy weakens further")
print(f"  Drivers: Worse-than-expected data before Dec 4")

# Scenario 4: Modest rise (5-10 bps) - inflation re-emerges
print("\nScenario 4: Modest Rise (5-10 bps)")
print(f"  Target: 4.73-4.78%")
print(f"  Probability: 10-15%")
print(f"  Rationale: Inflation concerns resurface")
print(f"  Drivers: Tariff effects, wage pressures")

# Scenario 5: Larger rise (15+ bps) - growth surprise
print("\nScenario 5: Significant Rise (15+ bps)")
print(f"  Target: 4.83%+")
print(f"  Probability: <5%")
print(f"  Rationale: Strong economic data, lower rate cut expectations")
print(f"  Drivers: Better-than-expected employment or inflation data")

print("\n" + "=" * 70)
print("CENTRAL ESTIMATE")
print("=" * 70)

# Weighted probability distribution
scenarios = {
    'decline_20_30': {'value': 4.43, 'prob': 0.18},
    'decline_10_15': {'value': 4.57, 'prob': 0.32},
    'no_change': {'value': 4.68, 'prob': 0.38},
    'rise_5_10': {'value': 4.73, 'prob': 0.10},
    'rise_15_plus': {'value': 4.85, 'prob': 0.02},
}

weighted_mean = sum(s['value'] * s['prob'] for s in scenarios.values())
print(f"\nWeighted Mean: {weighted_mean:.3f}%")

# Compute percentiles
percentile_values = {
    4.20: 0.02,   # 1st percentile - major decline
    4.35: 0.05,   # 5th percentile
    4.45: 0.10,   # 10th percentile
    4.55: 0.20,   # 20th percentile
    4.58: 0.25,   # 25th percentile
    4.62: 0.30,   # 30th percentile
    4.65: 0.40,   # 40th percentile
    4.68: 0.50,   # 50th percentile (median) - baseline
    4.71: 0.60,   # 60th percentile
    4.74: 0.70,   # 70th percentile
    4.77: 0.75,   # 75th percentile
    4.80: 0.80,   # 80th percentile
    4.90: 0.90,   # 90th percentile
    5.05: 0.95,   # 95th percentile
    5.20: 0.99,   # 99th percentile - major rise
}

print("\nPercentile Distribution:")
for value in sorted(percentile_values.keys()):
    percentile = percentile_values[value] * 100
    print(f"  {percentile:5.1f}th percentile: {value:.3f}%")

print("\n" + "=" * 70)
print("KEY DRIVERS FOR DECEMBER 4")
print("=" * 70)
print("""
DOWNSIDE DRIVERS (likely decline):
  1. Weak labor market (ADP negative on Nov 12)
  2. Collapsing consumer confidence (50.3 on Nov 7)
  3. Safe-haven demand for long Treasuries
  4. Probability of December rate cut (~67%)
  5. Recession fears elevated
  6. Short-term yields may decline more than long yields

UPSIDE DRIVERS (likely rise):
  1. Sticky inflation at 3.0% (above Fed target)
  2. Energy prices still elevated
  3. Term premium remains elevated
  4. Economic resilience in some data
  5. Tariff effects starting to show up

TIME FACTOR:
  - Dec 4 is 10 days after Nov 24
  - Before Dec 10 FOMC meeting (no CPI data available to Fed)
  - Thanksgiving week (reduced trading volume Nov 26-28)
  - Volatility likely elevated
  - Short-term economic data releases could move markets
""")

print("\n" + "=" * 70)
print("FORECAST CONFIDENCE")
print("=" * 70)
print("""
Confidence: MEDIUM

Reasons for medium confidence:
  1. Limited visibility (10-day window, no major data releases guaranteed)
  2. Market highly sensitive to labor data and rate expectations
  3. Government shutdown delayed data releases create uncertainty
  4. Thanksgiving week liquidity considerations
  5. Fed decision uncertainty (67% vs 33% for no cut)

The 50th percentile (median) of 4.68% suggests yields likely remain
near current levels with higher downside risk than upside.
""")

# Save percentile data
print("\n" + "=" * 70)
print("PERCENTILE DATA FOR SUBMISSION")
print("=" * 70)

percentiles_submission = {
    "1": 4.20,
    "5": 4.35,
    "10": 4.45,
    "20": 4.55,
    "25": 4.58,
    "30": 4.62,
    "40": 4.65,
    "50": 4.68,
    "60": 4.71,
    "70": 4.74,
    "75": 4.77,
    "80": 4.80,
    "90": 4.90,
    "95": 5.05,
    "99": 5.20,
}

for p, val in sorted(percentiles_submission.items(), key=lambda x: int(x[0])):
    print(f"Percentile {p:2s}: {val:.2f}%")
