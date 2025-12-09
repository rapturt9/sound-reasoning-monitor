"""
Revised Analysis of 10-Year TIPS Yield (DFII10) for December 17, 2025 forecast
Incorporating longer historical volatility and FOMC event risk
"""

import numpy as np
import pandas as pd
from scipy import stats
import json

print("="*70)
print("REVISED 10-Year TIPS Yield (DFII10) Analysis")
print("Incorporating Longer Historical Data & Event Risk")
print("="*70)

# Extended historical data from YCharts (past 2+ months)
historical_data = {
    # October 2025
    '2025-10-22': 1.68,
    '2025-10-23': 1.71,
    '2025-10-28': 1.71,
    '2025-10-29': 1.78,
    '2025-10-30': 1.82,
    '2025-10-31': 1.81,
    # November 2025
    '2025-11-03': 1.82,
    '2025-11-04': 1.81,
    '2025-11-05': 1.87,
    '2025-11-06': 1.83,
    '2025-11-07': 1.83,
    '2025-11-10': 1.84,
    '2025-11-12': 1.81,
    '2025-11-13': 1.83,
    '2025-11-14': 1.86,
    '2025-11-17': 1.85,
    '2025-11-18': 1.85,
    '2025-11-19': 1.86,
    '2025-11-20': 1.86,
    '2025-11-21': 1.82,
    '2025-11-24': 1.81,
    '2025-11-25': 1.79,
    '2025-11-26': 1.77,
    '2025-11-28': 1.79,
    # December 2025
    '2025-12-01': 1.85,
    '2025-12-02': 1.85,
    '2025-12-03': 1.82,
    '2025-12-04': 1.85,
    '2025-12-05': 1.88,
    '2025-12-08': 1.89
}

dates = pd.to_datetime(list(historical_data.keys()))
values = np.array(list(historical_data.values()))

print(f"\nHistorical Data Summary:")
print(f"  Period: {dates[0].date()} to {dates[-1].date()}")
print(f"  Data Points: {len(values)}")
print(f"  Range: {values.min():.2f}% - {values.max():.2f}%")
print(f"  Spread: {(values.max() - values.min())*100:.1f} bps")

# Current value
current_value = values[-1]
print(f"\nCurrent Value (Dec 8): {current_value}%")

# Calculate daily changes
daily_changes = np.diff(values)
print(f"\nDaily Change Statistics:")
print(f"  Mean: {np.mean(daily_changes):.4f}% ({np.mean(daily_changes)*100:.2f} bps)")
print(f"  Std Dev: {np.std(daily_changes, ddof=1):.4f}% ({np.std(daily_changes, ddof=1)*100:.2f} bps)")
print(f"  Min: {np.min(daily_changes):.4f}% ({np.min(daily_changes)*100:.2f} bps)")
print(f"  Max: {np.max(daily_changes):.4f}% ({np.max(daily_changes)*100:.2f} bps)")

# Calculate volatility
daily_vol = np.std(daily_changes, ddof=1)
print(f"\nVolatility Estimates:")
print(f"  Daily Volatility: {daily_vol:.4f}% ({daily_vol*100:.2f} bps)")

# For 8-day forecast, use sqrt scaling
days_ahead = 8
period_vol_normal = daily_vol * np.sqrt(days_ahead)
print(f"  8-Day Volatility (normal): {period_vol_normal:.4f}% ({period_vol_normal*100:.2f} bps)")

# Add FOMC event risk premium (typically 1.5-2x normal volatility)
fomc_multiplier = 1.75
period_vol_with_event = period_vol_normal * fomc_multiplier
print(f"  8-Day Volatility (w/ FOMC risk, {fomc_multiplier}x): {period_vol_with_event:.4f}% ({period_vol_with_event*100:.2f} bps)")

# Historical range analysis
print(f"\nHistorical Context (Oct-Dec 2025):")
print(f"  Low: {values.min():.2f}%")
print(f"  High: {values.max():.2f}%")
print(f"  Mean: {values.mean():.4f}%")
print(f"  Current vs Mean: {current_value - values.mean():.4f}% ({(current_value - values.mean())*100:.2f} bps)")

# Scenario Analysis - Revised with Trading Economics forecast context
print(f"\n" + "="*70)
print("SCENARIO ANALYSIS")
print("="*70)

# Trading Economics forecasts: Q4 2025 = 1.75%, 12-month = 1.58%
# Current: 1.89%, which is 14 bps above their Q4 forecast

print("\nExternal Forecast Context:")
print("  Trading Economics Q4 2025 forecast: 1.75%")
print("  Trading Economics 12-month forecast: 1.58%")
print("  Current actual: 1.89%")
print("  Gap vs Q4 forecast: +14 bps")
print("\nReasoning: Current yields are running above forecasts, suggesting either:")
print("  1. Forecasts were too dovish on rate expectations")
print("  2. Inflation stickier than expected")
print("  3. Term premium higher than anticipated")

# Revised scenarios accounting for external forecasts
scenarios = {
    'Dovish Outcome (25%)': {
        'weight': 0.25,
        'target': 1.75,
        'description': 'Fed cuts + dovish guidance, move toward Trading Econ forecast'
    },
    'Mild Decline (30%)': {
        'weight': 0.30,
        'target': 1.82,
        'description': 'Fed cuts 25bp, balanced messaging, modest decline'
    },
    'Status Quo (25%)': {
        'weight': 0.25,
        'target': 1.89,
        'description': 'Fed cuts but hawkish on future, stays near current'
    },
    'Hawkish Outcome (20%)': {
        'weight': 0.20,
        'target': 1.98,
        'description': 'Hawkish Fed or inflation concerns, further rise'
    }
}

print("\nRevised Scenarios:")
weighted_sum = 0
for name, scenario in scenarios.items():
    print(f"  {name}: {scenario['target']:.2f}% (weight: {scenario['weight']:.0%})")
    print(f"    -> {scenario['description']}")
    weighted_sum += scenario['weight'] * scenario['target']

central_forecast = weighted_sum
print(f"\nWeighted Central Forecast: {central_forecast:.4f}%")

# Calculate drift from recent trend
recent_drift = np.mean(daily_changes[-10:]) if len(daily_changes) >= 10 else np.mean(daily_changes)
print(f"\nRecent Drift (last 10 days): {recent_drift:.4f}% per day ({recent_drift*100:.2f} bps/day)")
drift_implied_forecast = current_value + (recent_drift * days_ahead)
print(f"Drift-Implied 8-Day Forecast: {drift_implied_forecast:.4f}%")

# Reconciliation
print(f"\nForecast Reconciliation:")
print(f"  Scenario-weighted: {central_forecast:.4f}%")
print(f"  Drift-implied: {drift_implied_forecast:.4f}%")
print(f"  Difference: {abs(central_forecast - drift_implied_forecast):.4f}% ({abs(central_forecast - drift_implied_forecast)*100:.2f} bps)")
print(f"  -> Using scenario-weighted as it better captures event risk")

# Final forecast standard deviation
# Use the event-adjusted volatility
forecast_std = period_vol_with_event
print(f"\nForecast Standard Deviation: {forecast_std:.4f}% ({forecast_std*100:.2f} bps)")

# Generate percentiles
print(f"\n" + "="*70)
print("PERCENTILE DISTRIBUTION")
print("="*70)

percentiles_needed = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
percentile_values = {}

for p in percentiles_needed:
    z_score = stats.norm.ppf(p / 100)
    value = central_forecast + z_score * forecast_std
    percentile_values[str(p)] = round(value, 4)
    print(f"  {p:2d}th percentile: {value:.4f}%")

# Distribution metrics
p1 = percentile_values['1']
p10 = percentile_values['10']
p50 = percentile_values['50']
p90 = percentile_values['90']
p99 = percentile_values['99']
iqr = percentile_values['75'] - percentile_values['25']

print(f"\nDistribution Metrics:")
print(f"  1st-99th percentile spread: {p99 - p1:.4f}% ({(p99-p1)*100:.1f} bps)")
print(f"  10th-90th percentile spread: {p90 - p10:.4f}% ({(p90-p10)*100:.1f} bps)")
print(f"  Interquartile range (IQR): {iqr:.4f}% ({iqr*100:.1f} bps)")
print(f"  Median: {p50:.4f}%")

# Bounds check
lower_bound = 1.428
upper_bound = 2.66455

in_bounds = all(lower_bound <= v <= upper_bound for v in percentile_values.values())
print(f"\nBounds Check [{lower_bound}, {upper_bound}]:")
print(f"  All within bounds: {in_bounds}")

# Save results
results = {
    'forecast_date': '2025-12-17',
    'analysis_date': '2025-12-09',
    'current_value': float(current_value),
    'central_forecast': float(central_forecast),
    'forecast_std': float(forecast_std),
    'percentiles': percentile_values,
    'historical_stats': {
        'period': f'{dates[0].date()} to {dates[-1].date()}',
        'n_days': int(len(values)),
        'min': float(values.min()),
        'max': float(values.max()),
        'mean': float(values.mean()),
        'daily_vol': float(daily_vol),
        'period_vol_normal': float(period_vol_normal),
        'period_vol_with_event': float(period_vol_with_event)
    },
    'scenarios': scenarios
}

output_path = '/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-41020/2025-12-09_08-07-49/analysis/revised_forecast.json'
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\n" + "="*70)
print("FINAL SUMMARY")
print("="*70)
print(f"Target Date: December 17, 2025")
print(f"Current Value: {current_value:.2f}%")
print(f"Central Forecast: {central_forecast:.2f}%")
print(f"Expected Range (10th-90th): {p10:.2f}% - {p90:.2f}%")
print(f"Full Range (1st-99th): {p1:.2f}% - {p99:.2f}%")
print(f"\nKey Changes from Initial Analysis:")
print(f"  • Used {len(values)} days of data (vs 6 days)")
print(f"  • Increased volatility estimate from 7 to {period_vol_with_event*100:.0f} bps")
print(f"  • Widened 10th-90th spread from 36 to {(p90-p10)*100:.0f} bps")
print(f"  • Incorporated Trading Economics forecast (1.75%)")
print(f"  • Added FOMC event risk multiplier ({fomc_multiplier}x)")
print("="*70)
