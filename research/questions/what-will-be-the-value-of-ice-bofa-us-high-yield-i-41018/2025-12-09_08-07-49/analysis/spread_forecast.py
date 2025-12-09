import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import json

# Recent historical data points (from search results)
recent_data = {
    '2025-11-17': 3.13,
    '2025-11-18': 3.20,
    '2025-11-19': 3.17,
    '2025-11-20': 3.17,
    '2025-11-21': 3.19,
    '2025-11-24': 3.15,
    '2025-11-25': 3.10,
    '2025-11-26': 3.00,
    '2025-11-27': 3.00,
    '2025-11-28': 2.95,
    '2025-11-30': 2.92,
    '2025-12-01': 2.94,
    '2025-12-02': 2.92,
    '2025-12-03': 2.89,
    '2025-12-04': 2.88,
    '2025-12-05': 2.85,
}

# Convert to DataFrame
df = pd.DataFrame(list(recent_data.items()), columns=['date', 'spread'])
df['date'] = pd.to_datetime(df['date'])
df = df.sort_values('date').reset_index(drop=True)

print("=" * 60)
print("ICE BofA US High Yield Spread Analysis")
print("=" * 60)
print(f"\nData range: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
print(f"Latest value (Dec 5): {df['spread'].iloc[-1]:.2f}%")

# Calculate daily changes
df['change'] = df['spread'].diff()
df['days_diff'] = df['date'].diff().dt.days

print("\n" + "=" * 60)
print("Recent Trend Analysis")
print("=" * 60)

# Calculate various period changes
last_value = df['spread'].iloc[-1]
week_ago_value = df[df['date'] >= df['date'].max() - timedelta(days=7)]['spread'].iloc[0]
two_weeks_ago_value = df[df['date'] >= df['date'].max() - timedelta(days=14)]['spread'].iloc[0]

print(f"\nCurrent (Dec 5): {last_value:.2f}%")
print(f"1 week ago: {week_ago_value:.2f}%")
print(f"2 weeks ago: {two_weeks_ago_value:.2f}%")
print(f"\nChange (1 week): {last_value - week_ago_value:.2f}% ({((last_value - week_ago_value)/week_ago_value)*100:.1f}%)")
print(f"Change (2 weeks): {last_value - two_weeks_ago_value:.2f}% ({((last_value - two_weeks_ago_value)/two_weeks_ago_value)*100:.1f}%)")

# Calculate average daily change (recent trend)
recent_5d = df.tail(5)
recent_10d = df.tail(10)

avg_change_5d = recent_5d['change'].mean()
avg_change_10d = recent_10d['change'].mean()

print(f"\nAverage daily change (last 5 days): {avg_change_5d:.4f}%")
print(f"Average daily change (last 10 days): {avg_change_10d:.4f}%")

# Project to December 17 (12 days from Dec 5, but accounting for weekends)
# Dec 6 (Fri), Dec 9-13 (Mon-Fri), Dec 16-17 (Mon-Tue) = 8 trading days
target_date = datetime(2025, 12, 17)
last_date = df['date'].max()
days_to_target = (target_date - last_date).days
trading_days_approx = 8  # Accounting for weekend

print("\n" + "=" * 60)
print("Forecast Scenarios")
print("=" * 60)
print(f"\nTarget date: December 17, 2025")
print(f"Trading days from Dec 5: ~{trading_days_approx}")

# Scenario 1: Continue recent 5-day trend
scenario_1 = last_value + (avg_change_5d * trading_days_approx)
print(f"\nScenario 1 (Continue 5-day trend): {scenario_1:.2f}%")

# Scenario 2: Continue recent 10-day trend
scenario_2 = last_value + (avg_change_10d * trading_days_approx)
print(f"Scenario 2 (Continue 10-day trend): {scenario_2:.2f}%")

# Scenario 3: Stabilization (mean of last 3 days)
scenario_3 = df.tail(3)['spread'].mean()
print(f"Scenario 3 (Stabilization at recent level): {scenario_3:.2f}%")

# Scenario 4: Slight rebound (Fed hawkish signal)
scenario_4 = last_value + 0.05  # 5 bps widening
print(f"Scenario 4 (Slight widening/pause): {scenario_4:.2f}%")

# Scenario 5: Continued compression (aggressive easing)
scenario_5 = last_value - 0.10  # 10 bps tightening
print(f"Scenario 5 (Continued compression): {scenario_5:.2f}%")

# Historical context
historical_low = 2.41
current_distance_from_low = last_value - historical_low

print("\n" + "=" * 60)
print("Historical Context")
print("=" * 60)
print(f"\nAll-time low (June 2007): {historical_low:.2f}%")
print(f"Current level: {last_value:.2f}%")
print(f"Distance from all-time low: {current_distance_from_low:.2f}% ({(current_distance_from_low/historical_low)*100:.1f}%)")

# Calculate volatility
volatility = df['change'].std()
print(f"\nRecent volatility (std dev of daily changes): {volatility:.4f}%")

# Probabilistic forecast
print("\n" + "=" * 60)
print("Probabilistic Forecast for December 17, 2025")
print("=" * 60)

# Base case: slight compression continues but slows
base_case = 2.82  # Slight compression from 2.85

# Calculate percentiles with realistic uncertainty
# Given the low level and potential for mean reversion, we need a wider distribution

print(f"\nBase case (50th percentile): {base_case:.2f}%")
print("\nKey considerations:")
print("1. Spreads are near historic lows (only 44 bps above all-time low)")
print("2. Recent compression trend has been rapid (-34 bps in 2 weeks)")
print("3. Fed rate cut highly likely (87% probability) - dovish for spreads")
print("4. Credit fundamentals are very strong (0.5% default rate)")
print("5. Limited room for further compression given proximity to historic low")
print("6. Mean reversion risk exists but fundamentals support tight spreads")

# Build distribution
# Using normal-ish distribution but bounded by practical limits
# Median: 2.82 (slight compression continues)
# Could go as low as 2.50 (approach historic low) with low probability
# Could widen to 3.10 (revert to Nov 25 level) with moderate probability

percentiles_target = {
    1: 2.55,   # Extreme compression - very unlikely but possible
    5: 2.60,   # Significant compression
    10: 2.65,  # Strong compression continues
    20: 2.70,  # Moderate compression
    25: 2.72,  # Slight compression
    30: 2.75,  # Slight compression
    40: 2.78,  # Minor compression
    50: 2.82,  # Base case - slight compression but slowing
    60: 2.86,  # Stabilization near current
    70: 2.90,  # Slight widening
    75: 2.93,  # Modest widening
    80: 2.96,  # Widening continues
    90: 3.03,  # More significant widening (Fed pause scenario)
    95: 3.08,  # Strong widening
    99: 3.18,  # Extreme widening (major shock)
}

print("\n" + "=" * 60)
print("Recommended Percentile Distribution")
print("=" * 60)
for p, v in percentiles_target.items():
    print(f"{p:2d}th percentile: {v:.2f}%")

# Check if strictly increasing
is_increasing = all(percentiles_target[k1] < percentiles_target[k2]
                   for k1, k2 in zip(sorted(percentiles_target.keys())[:-1],
                                     sorted(percentiles_target.keys())[1:]))
print(f"\nStrictly increasing: {is_increasing}")

# Calculate spread statistics
p10 = percentiles_target[10]
p90 = percentiles_target[90]
spread_10_90 = p90 - p10
print(f"\n10th-90th percentile spread: {spread_10_90:.2f}% ({(spread_10_90/base_case)*100:.1f}% of median)")

# Check bounds
lower_bound = 2.2185
upper_bound = 5.09749
print(f"\nQuestion bounds: [{lower_bound:.5f}, {upper_bound:.5f}]")
print(f"All values within bounds: {all(lower_bound < v < upper_bound for v in percentiles_target.values())}")

# Summary statistics
print("\n" + "=" * 60)
print("Distribution Summary")
print("=" * 60)
print(f"1st percentile:  {percentiles_target[1]:.2f}%")
print(f"25th percentile: {percentiles_target[25]:.2f}%")
print(f"50th percentile: {percentiles_target[50]:.2f}%")
print(f"75th percentile: {percentiles_target[75]:.2f}%")
print(f"99th percentile: {percentiles_target[99]:.2f}%")
print(f"\nInterquartile range (25-75): {percentiles_target[75] - percentiles_target[25]:.2f}%")
print(f"Full range (1-99): {percentiles_target[99] - percentiles_target[1]:.2f}%")

print("\n" + "=" * 60)
print("Reasoning")
print("=" * 60)
print("""
The forecast centers around 2.82% with a range of 2.55% to 3.18%:

CENTRAL CASE (2.82%):
- Slight continued compression from 2.85% current level
- Fed rate cut on Dec 10 likely (87% probability) supports tight spreads
- But compression rate should slow given proximity to historic lows
- Only 8 trading days for additional movement

DOWNSIDE SCENARIOS (lower spreads, better outcome):
- 10th percentile at 2.65%: Strong continued compression if Fed very dovish
- Could approach historic low of 2.41% but unlikely in just 8 trading days
- Strong credit fundamentals (0.5% default rate) support further tightening

UPSIDE SCENARIOS (higher spreads, worse outcome):
- 90th percentile at 3.03%: Modest widening if Fed signals pause ahead
- Mean reversion from extremely tight levels
- Market already priced in rate cut, could see "sell the news"
- Technical rebound after rapid compression

CONFIDENCE: Medium
- Clear recent trend but very close to historic extremes
- High probability of Fed cut is dovish, but already priced in
- Limited time for major moves (8 trading days)
- Strong fundamentals vs. potential mean reversion creates uncertainty
""")

# Save output
output = {
    "target_date": "2025-12-17",
    "last_observed_value": float(last_value),
    "last_observed_date": "2025-12-05",
    "base_case": float(base_case),
    "percentiles": {str(k): float(v) for k, v in percentiles_target.items()},
    "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}

with open('/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-ice-bofa-us-high-yield-i-41018/2025-12-09_08-07-49/analysis/forecast_output.json', 'w') as f:
    json.dump(output, f, indent=2)

print("\n" + "=" * 60)
print("Analysis complete. Output saved to forecast_output.json")
print("=" * 60)
