"""
Analysis of DGS20 (20-Year Treasury Yield) for forecast on 2025-12-04
Data as of November 24, 2025 (backtesting scenario)
"""

import numpy as np
from datetime import datetime, timedelta

# Historical DGS20 values from November 2025
november_data = {
    "2025-11-21": 4.67,
    "2025-11-20": 4.68,  # Last data point in question description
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

# October 2025 data
october_data = {
    "2025-10-31": 4.61,
}

values = list(november_data.values())

print("=" * 70)
print("DGS20 FORECAST ANALYSIS - December 4, 2025")
print("=" * 70)
print()

# Basic statistics
print("NOVEMBER 2025 STATISTICS:")
print(f"  Count: {len(values)} trading days")
print(f"  Mean: {np.mean(values):.4f}%")
print(f"  Median: {np.median(values):.4f}%")
print(f"  Std Dev: {np.std(values):.4f}%")
print(f"  Min: {np.min(values):.4f}%")
print(f"  Max: {np.max(values):.4f}%")
print(f"  Range: {np.max(values) - np.min(values):.4f}%")
print()

# Recent trend (last 5 trading days before Nov 24)
recent_values = values[:5]  # Nov 21, 20, 19, 18, 17
print("RECENT TREND (Nov 17-21):")
print(f"  Nov 21: {values[0]:.2f}%")
print(f"  Nov 20: {values[1]:.2f}%")
print(f"  Change: {values[0] - values[1]:.2f}% (21st vs 20th)")
print(f"  5-day avg: {np.mean(recent_values):.4f}%")
print()

# Daily volatility
daily_changes = []
for i in range(len(values) - 1):
    daily_changes.append(abs(values[i] - values[i+1]))

print("DAILY VOLATILITY ANALYSIS:")
print(f"  Mean absolute daily change: {np.mean(daily_changes):.4f}%")
print(f"  Median daily change: {np.median(daily_changes):.4f}%")
print(f"  Max daily change: {np.max(daily_changes):.4f}%")
print(f"  Std dev of changes: {np.std(daily_changes):.4f}%")
print()

# Time to forecast
forecast_date = datetime(2025, 12, 4)
last_data_date = datetime(2025, 11, 21)
days_to_forecast = (forecast_date - last_data_date).days
print(f"FORECAST HORIZON:")
print(f"  Last data point: November 21, 2025 ({values[0]:.2f}%)")
print(f"  Forecast target: December 4, 2025")
print(f"  Days until forecast: {days_to_forecast} trading days (~{days_to_forecast} calendar days)")
print()

# Base case scenarios
print("FORECAST SCENARIOS:")
print()

# Scenario 1: Continuation of recent range
print("1. CONTINUATION SCENARIO (No major market shock):")
base_rate = np.mean(recent_values)
volatility = np.mean(daily_changes)
upper_bound = base_rate + (volatility * days_to_forecast * 1.5)  # Scaled for multiple days
lower_bound = base_rate - (volatility * days_to_forecast * 1.5)
print(f"   Base (recent mean): {base_rate:.4f}%")
print(f"   Expected range: {lower_bound:.4f}% to {upper_bound:.4f}%")
print(f"   Most likely: {base_rate:.4f}% ± {volatility:.4f}%")
print()

# Scenario 2: Dovish shock (Fed cuts, weaker data)
print("2. DOVISH SHOCK SCENARIO (Softer economy, Fed eases more):")
dovish_bias = -0.15  # 15 bps lower on dovish sentiment
dovish_estimate = base_rate + dovish_bias
print(f"   Expected: {dovish_estimate:.4f}% (15 bps lower)")
print(f"   Range: {dovish_estimate - 0.15:.4f}% to {dovish_estimate + 0.10:.4f}%")
print()

# Scenario 3: Hawkish shock (Inflation resurges, growth data better)
print("3. HAWKISH SHOCK SCENARIO (Inflation concerns, weaker Fed messaging):")
hawkish_bias = +0.20  # 20 bps higher on hawkish sentiment
hawkish_estimate = base_rate + hawkish_bias
print(f"   Expected: {hawkish_estimate:.4f}% (20 bps higher)")
print(f"   Range: {hawkish_estimate - 0.10:.4f}% to {hawkish_estimate + 0.20:.4f}%")
print()

# Probability-weighted forecast
print("PROBABILITY-WEIGHTED FORECAST:")
prob_continuation = 0.55  # Most likely continuation
prob_dovish = 0.25  # Dovish moves (weaker data, more cuts)
prob_hawkish = 0.20  # Hawkish moves (inflation, fiscal concerns)

weighted_forecast = (
    prob_continuation * base_rate +
    prob_dovish * dovish_estimate +
    prob_hawkish * hawkish_estimate
)
print(f"  Continuation (55%): {base_rate:.4f}%")
print(f"  Dovish (25%): {dovish_estimate:.4f}%")
print(f"  Hawkish (20%): {hawkish_estimate:.4f}%")
print(f"  Weighted forecast: {weighted_forecast:.4f}%")
print()

# Full distribution for Metaculus-style submission
print("DISTRIBUTION PERCENTILES FOR SUBMISSION:")
percentile_values = {
    "1": weighted_forecast - 0.50,   # Very pessimistic (lower yields)
    "5": weighted_forecast - 0.35,
    "10": weighted_forecast - 0.25,
    "20": weighted_forecast - 0.15,
    "25": weighted_forecast - 0.12,
    "30": weighted_forecast - 0.08,
    "40": weighted_forecast - 0.04,
    "50": weighted_forecast,          # Median
    "60": weighted_forecast + 0.04,
    "70": weighted_forecast + 0.08,
    "75": weighted_forecast + 0.12,
    "80": weighted_forecast + 0.15,
    "90": weighted_forecast + 0.25,
    "95": weighted_forecast + 0.35,
    "99": weighted_forecast + 0.50,
}

for percentile, value in percentile_values.items():
    print(f"  {percentile}th percentile: {value:.4f}%")

print()
print("=" * 70)
print(f"CENTRAL ESTIMATE: {weighted_forecast:.4f}% (around {weighted_forecast:.2f}%)")
print(f"10th-90th percentile range: {percentile_values['10']:.4f}% to {percentile_values['90']:.4f}%")
print(f"Total spread: {percentile_values['90'] - percentile_values['10']:.4f}%")
print("=" * 70)
