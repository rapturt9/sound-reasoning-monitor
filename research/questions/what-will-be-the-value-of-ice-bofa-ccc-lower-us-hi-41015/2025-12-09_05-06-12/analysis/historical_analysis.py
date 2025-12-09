import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import json

# Historical data from research (recent values)
recent_data = {
    '2025-12-05': 12.36,
    '2025-12-04': 12.42,
    '2025-12-03': 12.39,
    '2025-12-02': 12.59,
    '2025-12-01': 12.62,
    '2025-11-30': 12.53,
    '2025-11-28': 12.71,
    '2025-11-27': 12.66,
    '2025-11-26': 12.66,
    '2025-11-25': 12.67,
    '2025-11-24': 12.74,
    '2025-11-21': 12.76,
    '2025-11-20': 12.79,
    '2025-11-19': 12.83,
    '2025-11-18': 12.85,
    '2025-11-17': 12.74,
    '2025-11-14': 12.69,
    '2025-11-13': 12.74,
    '2025-11-12': 12.58,
    '2025-11-11': 12.55,
    '2025-11-10': 12.54,
    '2025-11-07': 12.60,
    '2025-11-06': 12.53,
    '2025-11-05': 12.56,
    '2025-11-04': 12.64,
    '2025-11-03': 12.53,
    '2025-10-31': 12.33,
    '2025-10-30': 11.93,
    '2025-10-29': 11.82,
    '2025-10-28': 11.79,
    '2025-10-27': 11.78,
    '2025-10-24': 11.92,
    '2025-10-23': 12.03,
    '2025-10-22': 12.00,
    '2025-10-21': 11.95,
    '2025-10-20': 11.96,
}

# Convert to DataFrame
df = pd.DataFrame(list(recent_data.items()), columns=['date', 'yield'])
df['date'] = pd.to_datetime(df['date'])
df = df.sort_values('date')
df['daily_change'] = df['yield'].diff()

print("="*70)
print("ICE BofA CCC & Lower US High Yield Index - Historical Analysis")
print("="*70)

print("\n1. CURRENT STATE (as of Dec 5, 2025)")
print(f"   Current Value: {df.iloc[-1]['yield']:.2f}%")
print(f"   Previous Day Change: {df.iloc[-1]['daily_change']:.2f} bps")

print("\n2. RECENT STATISTICS")
print(f"   Last 5 days:")
last_5 = df.tail(5)
print(f"      Mean: {last_5['yield'].mean():.2f}%")
print(f"      Std Dev: {last_5['yield'].std():.2f}%")
print(f"      Min: {last_5['yield'].min():.2f}%")
print(f"      Max: {last_5['yield'].max():.2f}%")
print(f"      Range: {last_5['yield'].max() - last_5['yield'].min():.2f}%")

print(f"\n   Last 30 days:")
print(f"      Mean: {df['yield'].mean():.2f}%")
print(f"      Std Dev: {df['yield'].std():.2f}%")
print(f"      Min: {df['yield'].min():.2f}%")
print(f"      Max: {df['yield'].max():.2f}%")
print(f"      Range: {df['yield'].max() - df['yield'].min():.2f}%")

print("\n3. DAILY CHANGE STATISTICS")
daily_changes = df['daily_change'].dropna()
print(f"   Mean daily change: {daily_changes.mean():.3f}%")
print(f"   Std dev of daily changes: {daily_changes.std():.3f}%")
print(f"   Largest increase: {daily_changes.max():.3f}%")
print(f"   Largest decrease: {daily_changes.min():.3f}%")

print("\n4. RECENT TRENDS")
# Last 5, 10, 20 days
last_5_trend = df.tail(5)['yield'].iloc[-1] - df.tail(5)['yield'].iloc[0]
last_10_trend = df.tail(10)['yield'].iloc[-1] - df.tail(10)['yield'].iloc[0]
last_20_trend = df.tail(20)['yield'].iloc[-1] - df.tail(20)['yield'].iloc[0]

print(f"   5-day trend: {last_5_trend:+.2f}% ({last_5_trend*100:+.0f} bps)")
print(f"   10-day trend: {last_10_trend:+.2f}% ({last_10_trend*100:+.0f} bps)")
print(f"   20-day trend: {last_20_trend:+.2f}% ({last_20_trend*100:+.0f} bps)")

print("\n5. VOLATILITY ANALYSIS")
# Rolling volatility
rolling_5 = df['yield'].rolling(5).std()
rolling_10 = df['yield'].rolling(10).std()
print(f"   5-day rolling volatility: {rolling_5.iloc[-1]:.3f}%")
print(f"   10-day rolling volatility: {rolling_10.iloc[-1]:.3f}%")

print("\n6. FORECAST SCENARIOS (Dec 18, 2025)")
print("   Days ahead: 9 trading days (~13 calendar days)")

current_value = df.iloc[-1]['yield']

# Scenario 1: Continue recent 5-day trend
recent_5day_daily_avg = last_5_trend / 5
scenario_1 = current_value + (recent_5day_daily_avg * 9)

# Scenario 2: Revert to recent mean
recent_mean = df.tail(20)['yield'].mean()
scenario_2 = current_value + 0.6 * (recent_mean - current_value)

# Scenario 3: Random walk with historical volatility
historical_std = daily_changes.std()
# For 9 days: sqrt(9) * daily_std
scenario_3_std = historical_std * np.sqrt(9)

# Scenario 4: Fed meeting impact (potential for compression)
# If Fed cuts as expected, might see 10-20 bps compression
scenario_4_low = current_value - 0.20
scenario_4_high = current_value - 0.10

print(f"\n   Scenario 1 (Continue 5-day trend):")
print(f"      Point estimate: {scenario_1:.2f}%")

print(f"\n   Scenario 2 (Partial mean reversion to 20-day avg):")
print(f"      Point estimate: {scenario_2:.2f}%")

print(f"\n   Scenario 3 (Random walk with historical vol):")
print(f"      Current: {current_value:.2f}%")
print(f"      1-sigma range: {current_value - scenario_3_std:.2f}% to {current_value + scenario_3_std:.2f}%")
print(f"      2-sigma range: {current_value - 2*scenario_3_std:.2f}% to {current_value + 2*scenario_3_std:.2f}%")

print(f"\n   Scenario 4 (Fed cut compression):")
print(f"      Range: {scenario_4_low:.2f}% to {scenario_4_high:.2f}%")

print("\n7. PROBABILITY DISTRIBUTION ESTIMATION")
# Use recent volatility and trends to estimate distribution
# Central estimate: weighted average of scenarios
central_estimate = 0.3 * scenario_1 + 0.2 * scenario_2 + 0.3 * current_value + 0.2 * (scenario_4_low + scenario_4_high) / 2

# Standard deviation: use historical volatility adjusted for 9 days
forecast_std = historical_std * np.sqrt(9)

print(f"   Central estimate (median): {central_estimate:.2f}%")
print(f"   Forecast std deviation: {forecast_std:.3f}%")

# Generate percentile estimates
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
z_scores = [-2.326, -1.645, -1.282, -0.842, -0.674, -0.524, -0.253, 0, 0.253, 0.524, 0.674, 0.842, 1.282, 1.645, 2.326]

print("\n   Percentile estimates:")
percentile_values = {}
for p, z in zip(percentiles, z_scores):
    value = central_estimate + z * forecast_std
    percentile_values[p] = value
    print(f"      {p:2d}th percentile: {value:.2f}%")

print("\n8. KEY CONSIDERATIONS")
print("   - Fed meeting Dec 10: 87% probability of 0.25% cut")
print("   - Recent trend: slight downward pressure")
print("   - Volatility: moderate (20-30 bps typical daily moves)")
print("   - Credit spreads: elevated but below long-term average")
print("   - Seasonal factors: year-end positioning, holiday period")
print("   - Data quality: daily updates, highly liquid market")

print("\n9. BOUNDS CHECK")
question_lower = 9.56743
question_upper = 17.13132
print(f"   Question bounds: [{question_lower:.2f}%, {question_upper:.2f}%]")
print(f"   Current value: {current_value:.2f}%")
print(f"   Forecast range (1-99 percentile): [{percentile_values[1]:.2f}%, {percentile_values[99]:.2f}%]")
print(f"   Within bounds: {percentile_values[1] >= question_lower and percentile_values[99] <= question_upper}")

# Save results
results = {
    'current_value': float(current_value),
    'forecast_date': '2025-12-18',
    'central_estimate': float(central_estimate),
    'forecast_std': float(forecast_std),
    'percentiles': {str(p): float(v) for p, v in percentile_values.items()},
    'scenarios': {
        'continue_trend': float(scenario_1),
        'mean_reversion': float(scenario_2),
        'fed_compression_low': float(scenario_4_low),
        'fed_compression_high': float(scenario_4_high)
    }
}

with open('forecast_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n" + "="*70)
print("Analysis complete. Results saved to forecast_results.json")
print("="*70)
