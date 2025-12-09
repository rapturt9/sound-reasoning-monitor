#!/usr/bin/env python3
"""
Simple Analysis of Nominal Broad U.S. Dollar Index (DTWEXBGS)
Forecast for December 18, 2025
"""

import json
from datetime import datetime
import math

def create_data():
    """Create dataset from known recent values"""
    data = [
        ('2025-09-17', 119.61),
        ('2025-09-18', 120.10),
        ('2025-09-19', 120.22),
        ('2025-09-22', 120.25),
        ('2025-09-23', 120.06),
        ('2025-09-24', 120.60),
        ('2025-09-25', 120.96),
        ('2025-09-26', 120.86),
        ('2025-09-29', 120.54),
        ('2025-09-30', 120.56),
        ('2025-10-01', 120.58),
        ('2025-10-02', 120.84),
        ('2025-10-03', 120.52),
        ('2025-10-06', 120.70),
        ('2025-10-07', 120.91),
        ('2025-10-08', 121.19),
        ('2025-10-09', 121.50),
        ('2025-10-10', 121.52),
        ('2025-10-14', 121.58),
        ('2025-10-15', 121.27),
        ('2025-10-16', 121.08),
        ('2025-10-17', 121.12),
        ('2025-10-20', 121.04),
        ('2025-10-21', 121.30),
        ('2025-10-22', 121.31),
        ('2025-10-23', 121.36),
        ('2025-10-24', 121.34),
        ('2025-10-27', 121.20),
        ('2025-10-28', 121.03),
        ('2025-10-29', 120.93),
        ('2025-10-30', 121.66),
        ('2025-10-31', 121.77),
        ('2025-11-03', 121.84),
        ('2025-11-04', 122.21),
        ('2025-11-05', 122.23),
        ('2025-11-06', 122.08),
        ('2025-11-07', 121.78),
        ('2025-11-10', 121.69),
        ('2025-11-12', 121.45),
        ('2025-11-13', 121.18),
        ('2025-11-14', 121.36),
        ('2025-11-17', 121.51),
        ('2025-11-18', 121.60),
        ('2025-11-19', 121.88),
        ('2025-11-20', 122.07),
        ('2025-11-21', 122.24),
        ('2025-11-24', 122.28),
        ('2025-11-25', 122.00),
        ('2025-11-26', 121.62),
        ('2025-11-28', 121.43),
        ('2025-12-01', 121.3615),
        ('2025-12-02', 121.5149),
        ('2025-12-03', 121.1131),
        ('2025-12-04', 121.0614),
        ('2025-12-05', 121.0615),
    ]
    return data

def calculate_statistics(data):
    """Calculate key statistics"""
    values = [v for _, v in data]

    print("="*60)
    print("DTWEXBGS STATISTICAL ANALYSIS")
    print("="*60)

    current_value = values[-1]
    current_date = data[-1][0]

    print(f"\nCurrent Value (as of {current_date}): {current_value:.4f}")

    # Recent values
    print("\nLast 10 Values:")
    for date, val in data[-10:]:
        print(f"  {date}: {val:.4f}")

    # Calculate changes
    print("\nRecent Changes:")
    changes = {
        '1-day': values[-1] - values[-2],
        '5-day': values[-1] - values[-6],
        '10-day': values[-1] - values[-11],
        '20-day': values[-1] - values[-21],
        '30-day': values[-1] - values[-31],
    }

    for period, change in changes.items():
        pct_change = (change / (current_value - change)) * 100
        print(f"  {period}: {change:+.4f} ({pct_change:+.2f}%)")

    # Volatility
    returns = [(values[i] - values[i-1]) / values[i-1] for i in range(1, len(values))]

    def std_dev(data):
        mean = sum(data) / len(data)
        variance = sum((x - mean) ** 2 for x in data) / len(data)
        return variance ** 0.5

    print("\nVolatility (Daily Returns):")
    print(f"  Last 5 days std: {std_dev(returns[-5:]):.6f}")
    print(f"  Last 10 days std: {std_dev(returns[-10:]):.6f}")
    print(f"  Last 30 days std: {std_dev(returns[-30:]):.6f}")

    # Moving averages
    def moving_average(vals, window):
        if len(vals) < window:
            return None
        return sum(vals[-window:]) / window

    ma5 = moving_average(values, 5)
    ma10 = moving_average(values, 10)
    ma20 = moving_average(values, 20)

    print("\nMoving Averages:")
    print(f"  5-day MA: {ma5:.4f}")
    print(f"  10-day MA: {ma10:.4f}")
    print(f"  20-day MA: {ma20:.4f}")

    # Range
    recent_30 = values[-30:]
    print("\nRecent 30-Day Statistics:")
    print(f"  High: {max(recent_30):.4f}")
    print(f"  Low: {min(recent_30):.4f}")
    print(f"  Range: {max(recent_30) - min(recent_30):.4f}")
    print(f"  Mean: {sum(recent_30)/len(recent_30):.4f}")

    return current_value, returns, values

def forecast_scenarios(current_value, returns):
    """Generate forecast scenarios"""
    print("\n" + "="*60)
    print("FORECAST SCENARIOS FOR DECEMBER 18, 2025")
    print("="*60)

    # Calculate statistics
    daily_std = (sum((r - sum(returns)/len(returns))**2 for r in returns) / len(returns)) ** 0.5
    recent_mean = sum(returns[-20:]) / len(returns[-20:])

    print(f"\nForecasting Parameters:")
    print(f"  Base value (Dec 5): {current_value:.4f}")
    print(f"  Days to forecast: ~9 trading days")
    print(f"  Recent daily mean return: {recent_mean:.6f} ({recent_mean*100:.3f}%)")
    print(f"  Daily volatility (std): {daily_std:.6f} ({daily_std*100:.3f}%)")

    # Scenarios
    scenarios = {
        'Strong Decline': {
            'drift': -0.0015,
            'prob': 0.20,
            'description': 'Dovish Fed, continued dollar weakness'
        },
        'Moderate Decline': {
            'drift': -0.0007,
            'prob': 0.30,
            'description': 'Gradual downtrend continues'
        },
        'Sideways': {
            'drift': 0.0000,
            'prob': 0.25,
            'description': 'Range-bound trading'
        },
        'Moderate Rise': {
            'drift': 0.0005,
            'prob': 0.20,
            'description': 'Dollar finds support'
        },
        'Strong Rise': {
            'drift': 0.0012,
            'prob': 0.05,
            'description': 'Safe-haven rebound'
        }
    }

    days = 9
    results = {}

    print("\n" + "-"*60)
    print("Scenario Analysis:")
    print("-"*60)

    for name, params in scenarios.items():
        forecast = current_value * (1 + params['drift'] * days)
        uncertainty = current_value * daily_std * (days ** 0.5)

        results[name] = {
            'forecast': forecast,
            'lower': forecast - uncertainty,
            'upper': forecast + uncertainty,
            'prob': params['prob']
        }

        print(f"\n{name} (prob: {params['prob']*100:.0f}%):")
        print(f"  {params['description']}")
        print(f"  Forecast: {forecast:.4f}")
        print(f"  Range: [{forecast - uncertainty:.4f}, {forecast + uncertainty:.4f}]")

    # Weighted average
    central = sum(results[s]['forecast'] * scenarios[s]['prob'] for s in scenarios.keys())

    print("\n" + "="*60)
    print(f"WEIGHTED CENTRAL FORECAST: {central:.4f}")
    print("="*60)

    return results, central, daily_std, days

def generate_percentiles(central, current_value, daily_std, days):
    """Generate percentile distribution"""
    print("\n" + "="*60)
    print("PERCENTILE DISTRIBUTION FOR METACULUS")
    print("="*60)

    # Forecast standard deviation
    forecast_std = current_value * daily_std * (days ** 0.5)

    # Apply uncertainty multiplier (be conservative)
    # Include model uncertainty + market uncertainty
    adjusted_std = forecast_std * 1.5

    print(f"\nForecast Parameters:")
    print(f"  Central forecast: {central:.4f}")
    print(f"  Base std deviation: {forecast_std:.4f}")
    print(f"  Adjusted std (1.5x): {adjusted_std:.4f}")

    # Standard normal quantiles for each percentile
    z_scores = {
        1: -2.326,
        5: -1.645,
        10: -1.282,
        20: -0.842,
        25: -0.674,
        30: -0.524,
        40: -0.253,
        50: 0.000,
        60: 0.253,
        70: 0.524,
        75: 0.674,
        80: 0.842,
        90: 1.282,
        95: 1.645,
        99: 2.326
    }

    percentiles = {}
    print("\nPercentile Values:")
    print("-"*40)

    for p, z in z_scores.items():
        value = central + z * adjusted_std
        percentiles[str(p)] = round(value, 2)
        print(f"  {p:2d}th: {value:7.2f}")

    # Check validity
    print("\n" + "-"*40)
    print("Distribution Check:")
    range_10_90 = percentiles['90'] - percentiles['10']
    range_1_99 = percentiles['99'] - percentiles['1']
    print(f"  10th-90th range: {range_10_90:.2f} points")
    print(f"  1st-99th range: {range_1_99:.2f} points")
    print(f"  As % of question range (47.39): {range_10_90/47.39*100:.1f}%")

    # Bounds check
    lower_bound = 101.739962
    upper_bound = 149.126192

    print(f"\n  Question bounds: [{lower_bound:.2f}, {upper_bound:.2f}]")
    print(f"  Our 1st percentile: {percentiles['1']:.2f}")
    print(f"  Our 99th percentile: {percentiles['99']:.2f}")

    if percentiles['1'] < lower_bound or percentiles['99'] > upper_bound:
        print("  ⚠ Warning: Distribution extends beyond bounds (which is OK)")
    else:
        print("  ✓ Distribution within bounds")

    return percentiles

def main():
    """Main analysis"""
    print("\n")
    print("*"*60)
    print("NOMINAL BROAD U.S. DOLLAR INDEX (DTWEXBGS)")
    print("Forecast for December 18, 2025")
    print("Analysis Date: December 9, 2025")
    print("*"*60)

    # Load and analyze data
    data = create_data()
    current_value, returns, values = calculate_statistics(data)

    # Generate scenarios
    results, central, daily_std, days = forecast_scenarios(current_value, returns)

    # Generate percentiles
    percentiles = generate_percentiles(central, current_value, daily_std, days)

    # Final summary
    print("\n" + "="*60)
    print("EXECUTIVE SUMMARY")
    print("="*60)

    print(f"\nCurrent Value: {current_value:.4f} (as of December 5, 2025)")
    print(f"Target Date: December 18, 2025 (9 trading days ahead)")
    print(f"\nCentral Forecast: {central:.4f}")
    print(f"50th Percentile: {percentiles['50']}")
    print(f"Likely Range (10th-90th): [{percentiles['10']}, {percentiles['90']}]")

    print("\nKey Factors Supporting This Forecast:")
    print("  1. Fed rate cut expected Dec 10-11 (dovish for USD)")
    print("  2. Recent downtrend from 122.28 → 121.06")
    print("  3. Political uncertainty (Fed chair transition)")
    print("  4. Narrowing global rate differentials")
    print("  5. Year-end positioning/rebalancing")
    print("  6. Dollar near 5-week lows")

    print("\nRisks to Forecast:")
    print("  • Hawkish Fed surprise")
    print("  • Safe-haven demand (geopolitical events)")
    print("  • Year-end liquidity constraints")
    print("  • Unexpected economic data")

    print("\nConfidence Assessment: MEDIUM")
    print("  - Clear near-term catalyst (FOMC)")
    print("  - Established recent trend")
    print("  - But: Holiday volatility & short timeframe")

    print("\n" + "="*60)
    print("PERCENTILES FOR SUBMISSION:")
    print("="*60)
    print(json.dumps(percentiles, indent=2))

    return percentiles

if __name__ == "__main__":
    percentiles = main()
