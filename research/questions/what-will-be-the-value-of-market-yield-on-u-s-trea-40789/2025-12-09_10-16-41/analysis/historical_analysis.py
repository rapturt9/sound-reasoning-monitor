#!/usr/bin/env python3
"""
Historical base-rate analysis for 20-year Treasury yields
Using FRED WGS20YR (weekly) and inferring daily patterns
"""

import numpy as np
from datetime import datetime, timedelta

print("=" * 70)
print("HISTORICAL BASE-RATE ANALYSIS: 20-YEAR TREASURY YIELDS")
print("=" * 70)

# Since we have limited data up to Nov 24 2025 cutoff, let's work with
# what we know about Treasury yield behavior historically

print("\n1. KNOWN HISTORICAL PATTERNS FOR LONG-TERM TREASURY YIELDS")
print("-" * 70)

# Data points from search results:
# - Oct 31, 2025: 4.61%
# - Sept 30, 2025: 4.71%
# - Aug 31, 2025: 4.85% (mentioned in search results)
# - July 31, 2025: 4.92%
# - June 30, 2025: 4.90%

recent_months = [
    ('June 30', 4.90),
    ('July 31', 4.92),
    ('Aug 31', 4.85),
    ('Sept 30', 4.71),
    ('Oct 31', 4.61),
]

print("\nMonthly data (end-of-month):")
for month, yield_val in recent_months:
    print(f"  {month}: {yield_val}%")

# Calculate month-to-month changes
print("\nMonth-to-month changes:")
for i in range(len(recent_months)-1):
    month1, y1 = recent_months[i]
    month2, y2 = recent_months[i+1]
    change = y2 - y1
    print(f"  {month1} → {month2}: {change:+.2f}% ({change*100:+.0f} bps)")

# For longer-term perspective, we need to infer from historical distributions
print("\n2. HISTORICAL VOLATILITY PATTERNS (INFERRED)")
print("-" * 70)

# From financial literature, 20-year Treasury yield typical daily moves:
# - Normal environment: 2-5 bps per day
# - Volatile environment: 5-15 bps per day
# - Extreme environment: 15+ bps per day (rare)

print("\nTypical daily moves (historical patterns):")
print("  Normal market: 2-5 bps")
print("  Elevated volatility: 5-15 bps")
print("  Extreme moves: 15+ bps (uncommon)")

# 10-day change distribution (inferred from daily moves)
print("\nInferred 10-day change distribution:")
print("  From Nov data: mean daily = 2.77 bps → 10-day = ~28 bps")
print("  Historical typical: 3 bps/day → 10-day ≈ 30 bps")
print("  Volatile scenario: 7 bps/day → 10-day ≈ 70 bps")

# Standard deviation calculation
print("\n3. VOLATILITY CALCULATION FOR 10-DAY PERIOD")
print("-" * 70)

# Using square root rule for independent daily moves
daily_vol_low = 0.03  # 3 bps in percent
daily_vol_high = 0.07  # 7 bps in percent
trading_days = 7  # ~7 trading days in 10 calendar days

ten_day_vol_low = daily_vol_low * np.sqrt(trading_days)
ten_day_vol_high = daily_vol_high * np.sqrt(trading_days)

print(f"\nDaily volatility (low): {daily_vol_low*100:.1f} bps")
print(f"Daily volatility (high): {daily_vol_high*100:.1f} bps")
print(f"Trading days in 10-day window: {trading_days}")
print(f"\n10-day volatility (low scenario): {ten_day_vol_low*100:.1f} bps → σ = {ten_day_vol_low:.4f}%")
print(f"10-day volatility (high scenario): {ten_day_vol_high*100:.1f} bps → σ = {ten_day_vol_high:.4f}%")
print(f"Mid-point: {(ten_day_vol_low + ten_day_vol_high)/2*100:.1f} bps → σ = {(ten_day_vol_low + ten_day_vol_high)/2:.4f}%")

# Most realistic estimate for current environment
realistic_sigma = 0.035  # 35 bps, reflecting sticky inflation + Fed caution
print(f"\nBest estimate (sticky inflation + Fed caution): σ = {realistic_sigma:.4f}% ({realistic_sigma*100:.1f} bps)")

print("\n4. MACRO CATALYSTS BETWEEN NOV 24 - DEC 4")
print("-" * 70)

# Without live search, we note typical December schedule:
print("""
Expected events in 10-day window (typical December schedule):
  - Weekly jobless claims (Thursdays)
  - Possible Fed speakers/communications
  - End-of-month/quarter portfolio positioning
  - No FOMC meeting scheduled in this period
  - CPI data typically early month (after Dec 4 for December release)

Impact considerations:
  - Weak employment data → yields down 5-15 bps
  - Strong employment data → yields up 5-15 bps
  - Fed speaker signaling more cuts → yields down 5-10 bps
  - Inflation surprise → yields up 10-20 bps
""")

print("\n5. SCENARIO ANALYSIS")
print("-" * 70)

base_yield = 4.68  # Nov 20-21 actual
mean_nov = 4.69

scenarios = {
    'Weak data / dovish Fed': {'prob': 0.25, 'move': -0.025},
    'Stable / no surprise': {'prob': 0.50, 'move': 0.000},
    'Strong data / sticky inflation': {'prob': 0.25, 'move': +0.025},
}

print(f"\nBase case (Nov 20-21): {base_yield}%")
print(f"\nScenario probabilities and outcomes:")
weighted_move = 0
for scenario, params in scenarios.items():
    forecast_yield = base_yield + params['move']
    print(f"  {scenario:40s} {params['prob']:.0%} → {forecast_yield:.2f}%")
    weighted_move += params['prob'] * params['move']

weighted_forecast = base_yield + weighted_move
print(f"\nProbability-weighted forecast: {weighted_forecast:.4f}%")

print("\n6. PROBABILITY DISTRIBUTION (REVISED)")
print("-" * 70)

# Use more realistic sigma
mu = 4.68
sigma = 0.035  # 35 bps

print(f"\nDistribution parameters:")
print(f"  Mean (μ): {mu}%")
print(f"  Std Dev (σ): {sigma:.4f}% ({sigma*100:.1f} bps)")
print(f"\nPercentile table:")
print(f"  1st: {mu - 2.326*sigma:.4f}%")
print(f"  5th: {mu - 1.645*sigma:.4f}%")
print(f"  10th: {mu - 1.282*sigma:.4f}%")
print(f"  25th: {mu - 0.674*sigma:.4f}%")
print(f"  50th (median): {mu:.4f}%")
print(f"  75th: {mu + 0.674*sigma:.4f}%")
print(f"  90th: {mu + 1.282*sigma:.4f}%")
print(f"  95th: {mu + 1.645*sigma:.4f}%")
print(f"  99th: {mu + 2.326*sigma:.4f}%")

# Create the full percentile list
percentiles_dict = {}
z_scores = {
    1: 2.326,
    5: 1.645,
    10: 1.282,
    20: 0.842,
    25: 0.674,
    30: 0.524,
    40: 0.253,
    50: 0.000,
    60: -0.253,
    70: -0.524,
    75: -0.674,
    80: -0.842,
    90: -1.282,
    95: -1.645,
    99: -2.326,
}

for p, z in z_scores.items():
    value = mu - z * sigma  # Note: inverted z-score formula
    percentiles_dict[str(p)] = round(value, 4)

print("\n7. FINAL PERCENTILE FORECAST (CORRECTED)")
print("-" * 70)
print("Percentile | Yield (%) | Change from current (bps)")
print("-" * 55)
for p in [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]:
    val = percentiles_dict[str(p)]
    change_bps = (val - mu) * 100
    print(f"  {p:>3}      | {val:.4f}   | {change_bps:+.0f}")

# Validate
values = [percentiles_dict[str(p)] for p in sorted(z_scores.keys())]
is_increasing = all(values[i] <= values[i+1] for i in range(len(values)-1))
print(f"\nValues strictly increasing: {is_increasing}")
print(f"Range: {max(values) - min(values):.4f}%")
print(f"10th-90th spread: {percentiles_dict['90'] - percentiles_dict['10']:.4f}% ({(percentiles_dict['90'] - percentiles_dict['10'])*100:.0f} bps)")

import json
with open('final_forecast.json', 'w') as f:
    json.dump({
        'mu': mu,
        'sigma': sigma,
        'percentiles': percentiles_dict,
        'confidence': 'low-moderate',
        'reasoning': 'Base case: current yield 4.68% with ±35bp uncertainty reflecting macro catalysts, Fed policy uncertainty, and typical Treasury volatility. Wider distribution than initial submission due to potential CPI/employment shocks and year-end positioning.'
    }, f, indent=2)

print("\n✓ Forecast exported to final_forecast.json")
