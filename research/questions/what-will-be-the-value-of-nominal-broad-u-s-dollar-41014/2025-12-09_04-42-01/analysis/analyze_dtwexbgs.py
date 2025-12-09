#!/usr/bin/env python3
"""
Analysis of Nominal Broad U.S. Dollar Index (DTWEXBGS)
Forecast for December 18, 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import requests
import json

# FRED API endpoint
FRED_API_KEY = "your_api_key_here"  # Note: Will use public data instead
SERIES_ID = "DTWEXBGS"

def fetch_fred_data():
    """Fetch recent DTWEXBGS data from FRED"""
    # Using the public observations endpoint
    url = f"https://api.stlouisfed.org/fred/series/observations"
    params = {
        'series_id': SERIES_ID,
        'api_key': FRED_API_KEY,
        'file_type': 'json',
        'sort_order': 'desc',
        'limit': 100
    }

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            return data
    except:
        print("Could not fetch from FRED API, using known data points")

    return None

def create_manual_data():
    """Create dataset from known recent values"""
    data = {
        'date': [
            '2025-12-05', '2025-12-04', '2025-12-03', '2025-12-02', '2025-12-01',
            '2025-11-28', '2025-11-26', '2025-11-25', '2025-11-24', '2025-11-21',
            '2025-11-20', '2025-11-19', '2025-11-18', '2025-11-17', '2025-11-14',
            '2025-11-13', '2025-11-12', '2025-11-10', '2025-11-07', '2025-11-06',
            '2025-11-05', '2025-11-04', '2025-11-03', '2025-10-31', '2025-10-30',
            '2025-10-29', '2025-10-28', '2025-10-27', '2025-10-24', '2025-10-23',
            '2025-10-22', '2025-10-21', '2025-10-20', '2025-10-17', '2025-10-16',
            '2025-10-15', '2025-10-14', '2025-10-10', '2025-10-09', '2025-10-08',
            '2025-10-07', '2025-10-06', '2025-10-03', '2025-10-02', '2025-10-01',
            '2025-09-30', '2025-09-29', '2025-09-26', '2025-09-25', '2025-09-24',
            '2025-09-23', '2025-09-22', '2025-09-19', '2025-09-18', '2025-09-17'
        ],
        'value': [
            121.0615, 121.0614, 121.1131, 121.5149, 121.3615,
            121.43, 121.62, 122.00, 122.28, 122.24,
            122.07, 121.88, 121.60, 121.51, 121.36,
            121.18, 121.45, 121.69, 121.78, 122.08,
            122.23, 122.21, 121.84, 121.77, 121.66,
            120.93, 121.03, 121.20, 121.34, 121.36,
            121.31, 121.30, 121.04, 121.12, 121.08,
            121.27, 121.58, 121.52, 121.50, 121.19,
            120.91, 120.70, 120.52, 120.84, 120.58,
            120.56, 120.54, 120.86, 120.96, 120.60,
            120.06, 120.25, 120.22, 120.10, 119.61
        ]
    }

    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df['value'] = pd.to_numeric(df['value'])
    df = df.sort_values('date')

    return df

def calculate_statistics(df):
    """Calculate key statistics"""
    print("\n" + "="*60)
    print("DTWEXBGS Statistical Analysis")
    print("="*60)

    # Recent values
    print("\nMost Recent Values:")
    print(df.tail(10).to_string(index=False))

    # Current value and trends
    current_value = df.iloc[-1]['value']
    current_date = df.iloc[-1]['date']

    print(f"\nCurrent Value (as of {current_date.strftime('%Y-%m-%d')}): {current_value:.4f}")

    # Calculate changes
    changes = {
        '1-day': df['value'].iloc[-1] - df['value'].iloc[-2],
        '5-day': df['value'].iloc[-1] - df['value'].iloc[-6],
        '10-day': df['value'].iloc[-1] - df['value'].iloc[-11],
        '20-day': df['value'].iloc[-1] - df['value'].iloc[-21],
        '30-day': df['value'].iloc[-1] - df['value'].iloc[-31],
    }

    print("\nRecent Changes:")
    for period, change in changes.items():
        pct_change = (change / (current_value - change)) * 100
        print(f"  {period}: {change:+.4f} ({pct_change:+.2f}%)")

    # Volatility analysis
    df['returns'] = df['value'].pct_change()

    print("\nVolatility Analysis:")
    print(f"  5-day volatility (std): {df['returns'].tail(5).std():.6f}")
    print(f"  10-day volatility (std): {df['returns'].tail(10).std():.6f}")
    print(f"  30-day volatility (std): {df['returns'].tail(30).std():.6f}")

    # Moving averages
    df['MA5'] = df['value'].rolling(window=5).mean()
    df['MA10'] = df['value'].rolling(window=10).mean()
    df['MA20'] = df['value'].rolling(window=20).mean()

    print("\nMoving Averages:")
    print(f"  5-day MA: {df['MA5'].iloc[-1]:.4f}")
    print(f"  10-day MA: {df['MA10'].iloc[-1]:.4f}")
    print(f"  20-day MA: {df['MA20'].iloc[-1]:.4f}")

    # Range statistics
    print("\nRecent Range Statistics:")
    print(f"  30-day high: {df['value'].tail(30).max():.4f}")
    print(f"  30-day low: {df['value'].tail(30).min():.4f}")
    print(f"  30-day range: {df['value'].tail(30).max() - df['value'].tail(30).min():.4f}")

    return df, current_value

def forecast_scenarios(df, current_value, target_date='2025-12-18'):
    """Generate forecast scenarios"""
    print("\n" + "="*60)
    print("Forecast Scenarios for December 18, 2025")
    print("="*60)

    # Calculate days to forecast
    current_date = df.iloc[-1]['date']
    target = pd.to_datetime(target_date)
    days_ahead = (target - current_date).days

    print(f"\nForecasting from {current_date.strftime('%Y-%m-%d')} to {target_date}")
    print(f"Days ahead: {days_ahead}")

    # Historical volatility
    daily_std = df['returns'].std()
    daily_mean = df['returns'].tail(20).mean()  # Recent trend

    print(f"\nHistorical Statistics:")
    print(f"  Daily mean return (last 20 days): {daily_mean:.6f} ({daily_mean*100:.3f}%)")
    print(f"  Daily std deviation: {daily_std:.6f} ({daily_std*100:.3f}%)")

    # Scenario analysis
    scenarios = {
        'Strong Downtrend': {'drift': -0.0015, 'description': 'Dovish Fed, dollar weakness continues'},
        'Mild Downtrend': {'drift': -0.0007, 'description': 'Gradual dollar decline'},
        'Sideways': {'drift': 0.0000, 'description': 'Stable, range-bound trading'},
        'Mild Uptrend': {'drift': 0.0005, 'description': 'Dollar finds support'},
        'Strong Uptrend': {'drift': 0.0012, 'description': 'Dollar rebound on safe-haven demand'}
    }

    print("\nScenario Forecasts:")
    print("-" * 60)

    results = {}
    for scenario_name, params in scenarios.items():
        # Simple drift model with some randomness
        forecast = current_value * (1 + params['drift'] * days_ahead)

        # Add uncertainty bounds (1 std dev)
        uncertainty = current_value * daily_std * np.sqrt(days_ahead)
        lower_bound = forecast - uncertainty
        upper_bound = forecast + uncertainty

        results[scenario_name] = {
            'forecast': forecast,
            'lower': lower_bound,
            'upper': upper_bound,
            'description': params['description']
        }

        print(f"\n{scenario_name}:")
        print(f"  Description: {params['description']}")
        print(f"  Point estimate: {forecast:.4f}")
        print(f"  Range (±1σ): [{lower_bound:.4f}, {upper_bound:.4f}]")

    # Central forecast (weighted average of scenarios)
    # Weight scenarios: Strong Down (20%), Mild Down (30%), Sideways (25%), Mild Up (20%), Strong Up (5%)
    weights = [0.20, 0.30, 0.25, 0.20, 0.05]
    scenario_values = [v['forecast'] for v in results.values()]
    central_forecast = sum(w * v for w, v in zip(weights, scenario_values))

    print("\n" + "="*60)
    print("WEIGHTED CENTRAL FORECAST:")
    print(f"  Point Estimate: {central_forecast:.4f}")
    print(f"  Weighting: Biased toward downside given Fed policy")
    print("="*60)

    return results, central_forecast

def generate_percentiles(central_forecast, current_value, df):
    """Generate percentile forecasts for Metaculus submission"""
    print("\n" + "="*60)
    print("Percentile Distribution Generation")
    print("="*60)

    # Estimate volatility for 9 trading days
    days_ahead = 9  # Assuming weekdays only
    daily_std = df['returns'].std()
    forecast_std = current_value * daily_std * np.sqrt(days_ahead)

    print(f"\nCentral Forecast: {central_forecast:.4f}")
    print(f"Forecast Std Dev: {forecast_std:.4f}")

    # Generate percentiles assuming roughly normal distribution
    # But we'll be slightly conservative given uncertainty
    percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

    # Use a slightly wider distribution to avoid overconfidence
    adjusted_std = forecast_std * 1.3  # Increase uncertainty

    from scipy import stats
    percentile_values = {}

    print("\nPercentile Forecasts:")
    print("-" * 40)
    for p in percentiles:
        z_score = stats.norm.ppf(p / 100)
        value = central_forecast + z_score * adjusted_std

        # Ensure values are strictly increasing
        if percentile_values and value <= list(percentile_values.values())[-1]:
            value = list(percentile_values.values())[-1] + 0.01

        percentile_values[str(p)] = round(value, 2)
        print(f"  {p:2d}th percentile: {value:.2f}")

    # Check range
    range_span = percentile_values['90'] - percentile_values['10']
    print(f"\n10th-90th percentile range: {range_span:.2f} points")
    print(f"This represents {range_span/47.39*100:.1f}% of the total question range (47.39)")

    return percentile_values

def plot_analysis(df, results, central_forecast):
    """Create visualization"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    # Plot 1: Historical data with forecast
    ax1.plot(df['date'], df['value'], 'b-', linewidth=2, label='Historical')
    ax1.plot(df['date'].tail(20), df['MA5'].tail(20), 'g--', label='5-day MA')
    ax1.plot(df['date'].tail(20), df['MA10'].tail(20), 'r--', label='10-day MA')

    # Add forecast point
    target_date = pd.to_datetime('2025-12-18')
    ax1.plot(target_date, central_forecast, 'ro', markersize=10, label=f'Forecast: {central_forecast:.2f}')

    # Add scenario ranges
    colors = ['darkred', 'indianred', 'gray', 'lightgreen', 'darkgreen']
    for i, (name, res) in enumerate(results.items()):
        ax1.fill_between([df['date'].iloc[-1], target_date],
                         [res['lower'], res['lower']],
                         [res['upper'], res['upper']],
                         alpha=0.1, color=colors[i])

    ax1.set_xlabel('Date')
    ax1.set_ylabel('Index Value')
    ax1.set_title('DTWEXBGS: Historical Data and Forecast to Dec 18, 2025')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.axhline(y=central_forecast, color='r', linestyle=':', alpha=0.5)

    # Plot 2: Recent trend detail
    recent_df = df.tail(30)
    ax2.plot(recent_df['date'], recent_df['value'], 'b-', linewidth=2, marker='o')
    ax2.plot(target_date, central_forecast, 'ro', markersize=10, label=f'Forecast: {central_forecast:.2f}')
    ax2.set_xlabel('Date')
    ax2.set_ylabel('Index Value')
    ax2.set_title('Recent 30-Day Trend')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('dtwexbgs_forecast.png', dpi=300, bbox_inches='tight')
    print("\nChart saved as 'dtwexbgs_forecast.png'")

    return fig

def main():
    """Main analysis function"""
    print("="*60)
    print("NOMINAL BROAD U.S. DOLLAR INDEX (DTWEXBGS)")
    print("Forecast Analysis for December 18, 2025")
    print("="*60)

    # Load data
    df = create_manual_data()

    # Statistical analysis
    df, current_value = calculate_statistics(df)

    # Generate scenarios
    results, central_forecast = forecast_scenarios(df, current_value)

    # Generate percentiles for submission
    percentile_values = generate_percentiles(central_forecast, current_value, df)

    # Create visualization
    try:
        plot_analysis(df, results, central_forecast)
    except Exception as e:
        print(f"\nNote: Could not create plot: {e}")

    # Summary
    print("\n" + "="*60)
    print("FINAL SUMMARY")
    print("="*60)
    print(f"\nCurrent Value (Dec 5, 2025): {current_value:.4f}")
    print(f"Target Date: December 18, 2025")
    print(f"Central Forecast: {central_forecast:.4f}")
    print(f"\nKey Factors:")
    print("  ✓ Fed rate cut expected Dec 10-11 (dovish for dollar)")
    print("  ✓ Recent downtrend from 122.28 to 121.06")
    print("  ✓ Political uncertainty around Fed leadership")
    print("  ✓ Year-end positioning effects")
    print("  ✓ Lower liquidity during holidays")

    print("\nPercentile Distribution (for Metaculus):")
    print(json.dumps(percentile_values, indent=2))

    return df, results, central_forecast, percentile_values

if __name__ == "__main__":
    # Try to import scipy, if not available, provide simpler alternative
    try:
        from scipy import stats
        df, results, central_forecast, percentiles = main()
    except ImportError:
        print("\nNote: scipy not available. Using simplified analysis.")
        df = create_manual_data()
        df, current_value = calculate_statistics(df)
        results, central_forecast = forecast_scenarios(df, current_value)
        print(f"\nCentral Forecast: {central_forecast:.4f}")
