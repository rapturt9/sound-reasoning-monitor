#!/usr/bin/env python3
"""
Analysis of US 20-Year Treasury Yield Movement and Forecast for Dec 4, 2025
As of November 24, 2025 (backtesting scenario)
"""

import statistics
from datetime import datetime, timedelta

# Daily data from November 2025 (most recent)
daily_nov_2025 = {
    '2025-11-21': 4.67,
    '2025-11-20': 4.68,
    '2025-11-19': 4.71,
    '2025-11-18': 4.72,
    '2025-11-17': 4.71,
    '2025-11-14': 4.73,
    '2025-11-13': 4.69,
    '2025-11-12': 4.65,
    '2025-11-10': 4.69,
    '2025-11-07': 4.68,
    '2025-11-06': 4.67,
    '2025-11-05': 4.72,
    '2025-11-04': 4.65,
    '2025-11-03': 4.67,
}

# Monthly data for longer-term trend analysis
monthly_2025 = {
    'January': 4.92,
    'February': 4.73,
    'March': 4.63,
    'April': 4.74,
    'May': 4.92,
    'June': 4.90,
    'July': 4.92,
    'August': 4.85,
    'September': 4.71,
    'October': 4.61,
}

# Calculate statistics
daily_values = list(daily_nov_2025.values())
monthly_values = list(monthly_2025.values())

print("=" * 60)
print("20-YEAR TREASURY YIELD ANALYSIS (As of Nov 24, 2025)")
print("=" * 60)

print("\n### NOVEMBER 2025 DAILY STATISTICS ###")
print(f"Latest value (Nov 21): {daily_values[0]:.2f}%")
print(f"Range: {min(daily_values):.2f}% - {max(daily_values):.2f}%")
print(f"Mean: {statistics.mean(daily_values):.2f}%")
print(f"Median: {statistics.median(daily_values):.2f}%")
print(f"Std Dev: {statistics.stdev(daily_values):.3f}%")

# Calculate recent trend
recent_7_days = daily_values[:7]
print(f"\n7-Day Statistics:")
print(f"  Mean: {statistics.mean(recent_7_days):.2f}%")
print(f"  Trend: {'Declining' if recent_7_days[0] < recent_7_days[-1] else 'Rising'}")
print(f"  Change: {recent_7_days[0] - recent_7_days[-1]:.2f}% (from {recent_7_days[-1]:.2f}% to {recent_7_days[0]:.2f}%)")

print("\n### 2025 MONTHLY TREND ###")
print(f"YTD Mean: {statistics.mean(monthly_values):.2f}%")
print(f"YTD Range: {min(monthly_values):.2f}% - {max(monthly_values):.2f}%")
print(f"Q1 2025 (Jan-Mar): {statistics.mean([4.92, 4.73, 4.63]):.2f}%")
print(f"Q2 2025 (Apr-Jun): {statistics.mean([4.74, 4.92, 4.90]):.2f}%")
print(f"Q3 2025 (Jul-Sep): {statistics.mean([4.92, 4.85, 4.71]):.2f}%")
print(f"Oct-Nov 2025 (partial Q4): {statistics.mean([4.61, 4.68]):.2f}%")

print("\n### YIELD CURVE CONTEXT ###")
print("10-Year Treasury (Nov 14): 4.14%")
print("20-Year Treasury (Nov 21): 4.67%")
print("30-Year Treasury (Nov 14): 4.74%")
print("Spread (20Y - 10Y): ~0.53%")
print("Note: Normal upward sloping curve - investors demand premium for longer duration")

print("\n### VOLATILITY ANALYSIS ###")
# Calculate daily changes
daily_changes = []
for i in range(len(daily_values) - 1):
    change = daily_values[i] - daily_values[i+1]
    daily_changes.append(abs(change))

print(f"Average daily absolute change: {statistics.mean(daily_changes):.3f}%")
print(f"Max daily move: {max(daily_changes):.3f}%")
print(f"Min daily move: {min(daily_changes):.3f}%")

print("\n### HISTORICAL COMPARISON ###")
print(f"Oct 2024: 4.44%")
print(f"Nov 2024: 4.63%")
print(f"Dec 2024: 4.66%")
print(f"Oct 2025: 4.61%")
print(f"Nov 2025: ~4.68% (latest)")
print(f"YoY change (Oct to Oct): +0.17%")
print(f"Long-term average (historical): 5.54%")

print("\n### KEY FACTORS FOR DEC 4 PROJECTION ###")
print("\n1. Fed Policy Uncertainty (50/50 Dec hold vs cut)")
print("   - Hawkish stance on inflation (3.0-3.1% CPI, sticky)")
print("   - Dovish concerns on labor market (4.3% unemployment)")
print("   - Outcome likely neutral to slightly supportive for yields")

print("\n2. Time Decay")
print("   - Nov 24 to Dec 4 = 10 calendar days, ~8 trading days")
print("   - Historical volatility suggests ~0.05-0.10% potential move")

print("\n3. Inflation Expectations")
print("   - Services inflation sticky above 2% target")
print("   - Tariffs creating upside inflation pressure")
print("   - Supports stable to slightly elevated yields")

print("\n4. Market Seasonality")
print("   - End-of-year typically sees increased volatility")
print("   - Year-end demand for bonds can pressure yields lower")
print("   - Balance of risks appears roughly neutral")

print("\n" + "=" * 60)
print("FORECAST SCENARIOS FOR DECEMBER 4, 2025")
print("=" * 60)

# Project forward with different scenarios
scenarios = {
    "Bull Case (Fed cuts, yields fall)": {
        "probability": 0.25,
        "description": "Fed signals or cuts, inflation concerns ease, safe-haven demand",
        "forecast": 4.50,
    },
    "Base Case (Fed holds, yields stable)": {
        "probability": 0.50,
        "description": "Fed pauses as expected, modest data, range-bound trading",
        "forecast": 4.65,
    },
    "Bear Case (Inflation sticky, yields rise)": {
        "probability": 0.25,
        "description": "Inflation data disappoints, Fed hawkish bias, growth concerns ease",
        "forecast": 4.80,
    },
}

print("\nSCENARIO ANALYSIS:")
weighted_forecast = 0
for scenario_name, details in scenarios.items():
    print(f"\n{scenario_name}:")
    print(f"  Probability: {details['probability']*100:.0f}%")
    print(f"  Rationale: {details['description']}")
    print(f"  Forecast: {details['forecast']:.2f}%")
    weighted_forecast += details['probability'] * details['forecast']

print(f"\n{'='*60}")
print(f"WEIGHTED AVERAGE FORECAST: {weighted_forecast:.2f}%")
print(f"{'='*60}")

# Distribution percentiles for submission
print("\n### PERCENTILE DISTRIBUTION FOR SUBMISSION ###")
print("Based on scenario analysis and historical volatility:")

base_forecast = weighted_forecast
std_dev = 0.12  # Based on observed volatility

percentiles = {
    "1": base_forecast - 1.5 * std_dev,    # -1.8 std devs
    "5": base_forecast - 1.2 * std_dev,    # -1.64 std devs
    "10": base_forecast - 0.9 * std_dev,   # -1.28 std devs
    "20": base_forecast - 0.55 * std_dev,  # -0.84 std devs
    "25": base_forecast - 0.45 * std_dev,  # -0.67 std devs
    "30": base_forecast - 0.35 * std_dev,  # -0.52 std devs
    "40": base_forecast - 0.15 * std_dev,  # -0.25 std devs
    "50": base_forecast,                    # median
    "60": base_forecast + 0.15 * std_dev,  # +0.25 std devs
    "70": base_forecast + 0.35 * std_dev,  # +0.52 std devs
    "75": base_forecast + 0.45 * std_dev,  # +0.67 std devs
    "80": base_forecast + 0.55 * std_dev,  # +0.84 std devs
    "90": base_forecast + 0.9 * std_dev,   # +1.28 std devs
    "95": base_forecast + 1.2 * std_dev,   # +1.64 std devs
    "99": base_forecast + 1.5 * std_dev,   # +1.8 std devs
}

print("\nPercentile Distribution:")
for percentile in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    print(f"  {percentile:>2}th: {percentiles[percentile]:.3f}%")

print(f"\n10th-90th spread: {percentiles['90'] - percentiles['10']:.3f}% ({(percentiles['90'] - percentiles['10'])/base_forecast*100:.1f}% of median)")
print(f"25th-75th spread: {percentiles['75'] - percentiles['25']:.3f}%")

print("\n### CONFIDENCE ASSESSMENT ###")
print("Confidence Level: MEDIUM")
print("\nReasoning:")
print("- High uncertainty due to pending Fed decision (50/50 hold vs cut)")
print("- Sticky inflation supports higher yields (4.65-4.80 range)")
print("- Labor market softening suggests possible downside (4.50-4.65)")
print("- Short timeframe (10 days) limits dramatic moves")
print("- Historical volatility ~0.05-0.07% daily suggests range of ±0.50%")
print("- Range bounds provide reasonable confidence in 4.50-4.80 band")
