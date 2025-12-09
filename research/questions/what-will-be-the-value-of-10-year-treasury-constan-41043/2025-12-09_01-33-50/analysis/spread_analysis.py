#!/usr/bin/env python3
"""
Analysis of T10Y2Y spread for forecasting December 17, 2025 value
"""

import numpy as np
from datetime import datetime, timedelta

# Current known data points (from research)
recent_data = {
    '2025-12-02': 0.58,
    '2025-12-03': 0.57,
    '2025-12-04': 0.59,
    '2025-12-05': 0.58,
    '2025-12-08': 0.60,
}

# Calculate basic statistics
values = list(recent_data.values())
current_mean = np.mean(values)
current_std = np.std(values)
current_min = np.min(values)
current_max = np.max(values)

print("=" * 60)
print("T10Y2Y SPREAD ANALYSIS FOR DECEMBER 17, 2025 FORECAST")
print("=" * 60)
print()

print("RECENT DATA (Dec 2-8, 2025):")
print("-" * 60)
for date, value in sorted(recent_data.items()):
    print(f"  {date}: {value:.2f}%")
print()

print("RECENT STATISTICS (Dec 2-8):")
print("-" * 60)
print(f"  Mean: {current_mean:.4f}%")
print(f"  Std Dev: {current_std:.4f}%")
print(f"  Range: [{current_min:.2f}%, {current_max:.2f}%]")
print(f"  Daily volatility: {current_std:.4f}%")
print()

# Question bounds
question_lower = 0.105485
question_upper = 0.7475
question_range = question_upper - question_lower

print("QUESTION BOUNDS:")
print("-" * 60)
print(f"  Lower bound: {question_lower:.6f}% (OPEN)")
print(f"  Upper bound: {question_upper:.4f}% (OPEN)")
print(f"  Total range: {question_range:.6f}%")
print()

# Forecast horizon analysis
forecast_date = datetime(2025, 12, 17)
current_date = datetime(2025, 12, 9)
days_ahead = (forecast_date - current_date).days

print("FORECAST HORIZON:")
print("-" * 60)
print(f"  Current date: {current_date.strftime('%Y-%m-%d')}")
print(f"  Forecast date: {forecast_date.strftime('%Y-%m-%d')}")
print(f"  Days ahead: {days_ahead}")
print()

# Estimate potential movement
# Assuming daily volatility continues at observed rate
estimated_movement_std = current_std * np.sqrt(days_ahead)

print("MOVEMENT ESTIMATION (8 days out):")
print("-" * 60)
print(f"  Recent daily std dev: {current_std:.4f}%")
print(f"  Estimated 8-day movement std: {estimated_movement_std:.4f}%")
print(f"  Current value: {recent_data['2025-12-08']:.2f}%")
print()

# Scenarios based on current value of 0.60%
base_value = 0.60

# Conservative estimate: spreads tend to be mean-reverting
# Historical average is 0.85%, current is 0.60%
# But recent trend is stable

print("SCENARIO ANALYSIS (from base of 0.60%):")
print("-" * 60)

# Scenario 1: Minimal change (high probability given recent stability)
scenario_1 = base_value
print(f"  Scenario 1 (Stable): {scenario_1:.2f}%")
print(f"    - Recent data shows tight 0.55-0.60% range")
print(f"    - Short forecast horizon")

# Scenario 2: Slight widening (Fed cuts rates, affects short end more)
scenario_2 = base_value + 0.03
print(f"  Scenario 2 (Slight widening): {scenario_2:.2f}%")
print(f"    - Fed rate cut could push 2-year yield down")
print(f"    - Modest increase in spread")

# Scenario 3: Slight narrowing (hawkish Fed, long end rises more)
scenario_3 = base_value - 0.03
print(f"  Scenario 3 (Slight narrowing): {scenario_3:.2f}%")
print(f"    - Hawkish Fed tone pushes long end up more")
print(f"    - Treasury auction effects")

# Scenario 4: Larger widening
scenario_4 = base_value + 0.08
print(f"  Scenario 4 (Larger widening): {scenario_4:.2f}%")
print(f"    - Market repricing after Fed meeting")
print(f"    - Strong short-end reaction")

# Scenario 5: Larger narrowing
scenario_5 = base_value - 0.08
print(f"  Scenario 5 (Larger narrowing): {scenario_5:.2f}%")
print(f"    - Risk-off sentiment, flight to long bonds")
print(f"    - Unexpected economic concerns")

print()

# Percentile distribution construction
# Given recent stability and short horizon, expect tight distribution
# Centered around current value with modest tails

print("DISTRIBUTION CONSTRUCTION GUIDANCE:")
print("-" * 60)
print()

# Central estimate
median = 0.60
print(f"  50th percentile (median): {median:.2f}%")

# Build conservative spread
# 10th-90th should capture ~80% of probability
# Given recent volatility of ~0.015% and 8-day horizon
# Use wider spread to avoid overconfidence

percentile_1 = 0.45  # Very conservative lower bound
percentile_10 = 0.52
percentile_25 = 0.56
percentile_50 = 0.60
percentile_75 = 0.64
percentile_90 = 0.68
percentile_99 = 0.72  # Conservative upper bound

print()
print("  Suggested percentiles:")
print(f"    1st:  {percentile_1:.2f}%")
print(f"    10th: {percentile_10:.2f}%")
print(f"    25th: {percentile_25:.2f}%")
print(f"    50th: {percentile_50:.2f}%")
print(f"    75th: {percentile_75:.2f}%")
print(f"    90th: {percentile_90:.2f}%")
print(f"    99th: {percentile_99:.2f}%")
print()

spread_10_90 = percentile_90 - percentile_10
spread_1_99 = percentile_99 - percentile_1
print(f"  10th-90th spread: {spread_10_90:.2f}% ({spread_10_90/question_range*100:.1f}% of question range)")
print(f"  1st-99th spread: {spread_1_99:.2f}% ({spread_1_99/question_range*100:.1f}% of question range)")
print()

print("RATIONALE:")
print("-" * 60)
print("  1. Recent data shows very tight range (0.55-0.60%)")
print("  2. Short 8-day forecast horizon limits major movements")
print("  3. Fed meeting is key event, but spread historically stable around Fed decisions")
print("  4. Current value (0.60%) is reasonable central estimate")
print("  5. Distribution accounts for:")
print("     - Fed rate cut impact (could widen spread slightly)")
print("     - Hawkish tone risk (could narrow spread)")
print("     - Treasury auction volatility")
print("     - Normal daily fluctuations")
print("  6. Using ~25% of question range (0.16%) for 10-90 spread")
print("     - Avoids overconfidence")
print("     - Acknowledges market can move on Fed guidance")
print("     - Still reasonably tight given recent stability")
print()

print("=" * 60)
