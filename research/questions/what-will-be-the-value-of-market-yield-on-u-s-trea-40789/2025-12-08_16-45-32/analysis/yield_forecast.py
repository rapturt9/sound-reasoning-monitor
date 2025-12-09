#!/usr/bin/env python3
"""
Analysis of 20-Year Treasury Yield Forecast
Target: Value on December 4, 2025
Cutoff Date: November 24, 2025
"""

import numpy as np
from datetime import datetime, timedelta

# Historical data for 20-year Treasury Yield (DGS20)
# From Treasury.gov and FRED (as of Nov 24, 2025)

# Daily data from November 2025
november_data = {
    "2025-11-21": 4.67,
    "2025-11-20": 4.68,
    "2025-11-19": 4.71,
    "2025-11-18": 4.72,
    "2025-11-17": 4.71,
    "2025-11-14": 4.73,
    "2025-11-13": 4.69,
    "2025-11-12": 4.65,
    "2025-11-10": 4.69,
    "2025-11-07": 4.68,
    "2025-11-06": 4.67,
    "2025-11-05": 4.72,
    "2025-11-04": 4.65,
    "2025-11-03": 4.67,
}

november_values = list(november_data.values())

# Monthly averages and year-over-year comparison
october_2025 = 4.61
september_2025 = 4.71
august_2025 = 4.85
july_2025 = 4.92

october_2024 = 4.44
september_2024 = 4.10

# Calculate statistics
current_mean = np.mean(november_values)
current_std = np.std(november_values)
current_min = np.min(november_values)
current_max = np.max(november_values)
recent_close = 4.67  # Nov 21, 2025

print("=" * 70)
print("20-YEAR TREASURY YIELD FORECAST ANALYSIS")
print("Target Date: December 4, 2025")
print("Analysis Date: November 24, 2025")
print("=" * 70)

print("\n1. RECENT STATISTICS (November 2025)")
print("-" * 70)
print(f"  Mean:                {current_mean:.2f}%")
print(f"  Std Dev:             {current_std:.4f}%")
print(f"  Min (support):       {current_min:.2f}%")
print(f"  Max (resistance):    {current_max:.2f}%")
print(f"  Range:               {current_max - current_min:.2f}% ({current_max - current_min:.0f} bps)")
print(f"  Most Recent (11/21): {recent_close:.2f}%")

print("\n2. TREND ANALYSIS")
print("-" * 70)
print(f"  October 2025:        {october_2025:.2f}%")
print(f"  September 2025:      {september_2025:.2f}%")
print(f"  August 2025:         {august_2025:.2f}%")
print(f"  July 2025:           {july_2025:.2f}%")
print(f"  Recent Trend:        Relatively flat, modest volatility")

print("\n3. YEAR-OVER-YEAR COMPARISON")
print("-" * 70)
yoy_change = (current_mean - october_2024) * 100  # in bps
print(f"  Oct 2024:            {october_2024:.2f}%")
print(f"  Oct 2025 avg:        {october_2025:.2f}%")
print(f"  Change:              {yoy_change:.0f} bps (~{(yoy_change/100):.2f}%)")
print(f"  YoY volatility:       Yields elevated vs. year ago")

print("\n4. FORECAST CONSIDERATIONS")
print("-" * 70)
print("  Bullish Factors (pressuring yields DOWN):")
print("    - 79% market probability of Fed rate cut on Dec 9-10")
print("    - Softening labor market supports easing")
print("    - Fed pausing QT starting Dec 1 (supportive for long bonds)")
print("    - NY Fed President Williams signaled openness to cuts")
print("    - Inflation moderating (3.0% in Sep, target is 2%)")
print("    - 2-year yield at ~3.65% suggests room for flattening")

print("\n  Bearish Factors (pressuring yields UP):")
print("    - Inflation still above 2% target")
print("    - Hawkish FOMC members (Schmid, Logan, Mester)")
print("    - Strong recent jobs data (119k in Sep > expectations)")
print("    - Robust equity markets, strong credit conditions")
print("    - Government shutdown delayed inflation data releases")
print("    - Tariff uncertainty could re-ignite inflation fears")

print("\n5. SCENARIO ANALYSIS")
print("-" * 70)

# Scenario 1: Fed cuts 25 bps in December (79% probability)
scenario1_yield = 4.64
scenario1_prob = 0.79
print(f"  Scenario A (79% prob): Fed cuts Dec 9-10")
print(f"    - Rationale: Market reprices lower long-term rates")
print(f"    - Expected yield:   ~{scenario1_yield:.2f}%")
print(f"    - Change from Nov21: {scenario1_yield - recent_close:.2f}% ({(scenario1_yield - recent_close)*100:.0f} bps)")

# Scenario 2: Fed holds (21% probability)
scenario2_yield = 4.68
scenario2_prob = 0.21
print(f"\n  Scenario B (21% prob): Fed holds rates steady")
print(f"    - Rationale: Inflation concerns prevent cut")
print(f"    - Expected yield:   ~{scenario2_yield:.2f}%")
print(f"    - Change from Nov21: {scenario2_yield - recent_close:.2f}% (unchanged)")

# Scenario 3: Hawkish surprise (10% tail risk)
scenario3_yield = 4.80
scenario3_prob = 0.10
print(f"\n  Scenario C (10% tail risk): Inflation resurges, yields spike")
print(f"    - Rationale: Inflation data surprises to upside")
print(f"    - Expected yield:   ~{scenario3_yield:.2f}%")
print(f"    - Change from Nov21: {scenario3_yield - recent_close:.2f}% ({(scenario3_yield - recent_close)*100:.0f} bps)")

# Calculate probability-weighted forecast
weighted_forecast = (scenario1_yield * scenario1_prob +
                     scenario2_yield * scenario2_prob +
                     scenario3_yield * scenario3_prob)

print("\n" + "=" * 70)
print("6. BASE CASE FORECAST")
print("=" * 70)
print(f"  Most likely outcome (Dec 4, 2025): {weighted_forecast:.3f}%")
print(f"  Confidence interval (68%):         {weighted_forecast - 0.10:.2f}% to {weighted_forecast + 0.10:.2f}%")
print(f"  Reasonable range (95%):            {weighted_forecast - 0.25:.2f}% to {weighted_forecast + 0.25:.2f}%")

print("\n7. DISTRIBUTION PARAMETERS")
print("-" * 70)

# Create distribution for submission
center = 4.66
lower_bound = 3.77791
upper_bound = 5.8075
range_size = upper_bound - lower_bound

print(f"  Central estimate:    {center:.2f}%")
print(f"  Allowed range:       [{lower_bound:.5f}, {upper_bound:.4f}]")
print(f"  Range size:          {range_size:.4f}%")
print(f"  Current level:       {recent_close:.2f}% (Nov 21)")
print(f"  Distance from center: {abs(center - recent_close):.2f}%")

# For distribution: normal-ish centered around weighted forecast
# with uncertainty reflecting Fed decision risk
percentiles = {
    "1": 4.30,      # 99% confident yield above this
    "5": 4.38,      # 95% confident yield above this
    "10": 4.45,     # 90% confident yield above this
    "20": 4.52,     # 80% confident yield above this
    "25": 4.55,     # 75% confident yield above this
    "30": 4.58,     # 70% confident yield above this
    "40": 4.62,     # 60% confident yield above this
    "50": 4.66,     # Median estimate
    "60": 4.70,     # 40% confident yield above this
    "70": 4.74,     # 30% confident yield above this
    "75": 4.77,     # 25% confident yield above this
    "80": 4.80,     # 20% confident yield above this
    "90": 4.88,     # 10% confident yield above this
    "95": 4.96,     # 5% confident yield above this
    "99": 5.10,     # 1% confident yield above this
}

print("\n8. PROBABILITY DISTRIBUTION")
print("-" * 70)
for p, val in sorted(percentiles.items(), key=lambda x: int(x[0])):
    print(f"  {p:>2}th percentile: {val:.2f}%")

print("\n" + "=" * 70)
print("KEY INSIGHTS")
print("=" * 70)
print("""
1. Base case expects modest decline (5-10 bps) if Fed cuts in December
2. Most likely range: 4.55% - 4.77% (central 68% of distribution)
3. Recent trading range (4.65-4.73%) captured well by forecast
4. December 4 is 13 days after cutoff date (Nov 24)
5. Fed decision (Dec 9-10) won't be priced until after our forecast date
6. Market will price in ANTICIPATION of Fed cut in days leading to Dec 4
7. Inflation data (if released) could be major mover
8. Baseline: rates drift slightly lower on Fed cut expectations
""")
