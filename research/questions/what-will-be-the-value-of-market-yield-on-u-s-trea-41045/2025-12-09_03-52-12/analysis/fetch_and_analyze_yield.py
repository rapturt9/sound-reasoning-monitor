#!/usr/bin/env python3
"""
Fetch and analyze 7-year Treasury yield data from FRED
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

# FRED API endpoint
FRED_API_KEY = "demo"  # Using demo key - may have rate limits
SERIES_ID = "DGS7"
BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

def fetch_fred_data(series_id, start_date=None, end_date=None):
    """Fetch data from FRED API"""
    params = {
        'series_id': series_id,
        'api_key': FRED_API_KEY,
        'file_type': 'json',
        'sort_order': 'desc',
        'limit': 1000
    }

    if start_date:
        params['observation_start'] = start_date
    if end_date:
        params['observation_end'] = end_date

    try:
        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

        if 'observations' in data:
            df = pd.DataFrame(data['observations'])
            # Convert date and value columns
            df['date'] = pd.to_datetime(df['date'])
            df['value'] = pd.to_numeric(df['value'], errors='coerce')
            # Remove missing values (marked as '.')
            df = df[df['value'].notna()]
            return df.sort_values('date')
        else:
            print(f"No observations found in response: {data}")
            return None
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

def analyze_recent_trends(df, days=30):
    """Analyze recent trends in the yield data"""
    recent = df.tail(days).copy()

    stats = {
        'current_value': recent['value'].iloc[-1],
        'current_date': recent['date'].iloc[-1].strftime('%Y-%m-%d'),
        'mean': recent['value'].mean(),
        'median': recent['value'].median(),
        'std': recent['value'].std(),
        'min': recent['value'].min(),
        'max': recent['value'].max(),
        'range': recent['value'].max() - recent['value'].min(),
    }

    # Calculate daily changes
    recent['change'] = recent['value'].diff()
    stats['avg_daily_change'] = recent['change'].mean()
    stats['volatility'] = recent['change'].std()

    # Recent momentum (last 5 vs previous 5 days)
    if len(recent) >= 10:
        last_5 = recent['value'].tail(5).mean()
        prev_5 = recent['value'].tail(10).head(5).mean()
        stats['recent_momentum'] = last_5 - prev_5

    return stats, recent

def forecast_simple(df, days_ahead=10):
    """Simple forecasting methods"""
    recent_30 = df.tail(30)

    forecasts = {}

    # Method 1: Simple moving average
    forecasts['sma_30'] = recent_30['value'].mean()

    # Method 2: Exponentially weighted moving average
    forecasts['ewma'] = recent_30['value'].ewm(span=10).mean().iloc[-1]

    # Method 3: Linear trend extrapolation
    recent_30 = recent_30.copy()
    recent_30['days'] = range(len(recent_30))
    coeffs = np.polyfit(recent_30['days'], recent_30['value'], 1)
    forecasts['linear_trend'] = coeffs[0] * (len(recent_30) + days_ahead) + coeffs[1]
    forecasts['trend_slope'] = coeffs[0]

    # Method 4: Current value (random walk)
    forecasts['current_value'] = recent_30['value'].iloc[-1]

    # Method 5: Median of recent values
    forecasts['median'] = recent_30['value'].median()

    return forecasts

def main():
    print("Fetching 7-Year Treasury Yield data from FRED...")

    # Fetch last 6 months of data
    start_date = (datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    df = fetch_fred_data(SERIES_ID, start_date, end_date)

    if df is None or len(df) == 0:
        print("Failed to fetch data or no data available")
        return

    print(f"\nData fetched: {len(df)} observations")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")

    # Show most recent values
    print("\n=== Most Recent Values ===")
    print(df[['date', 'value']].tail(10).to_string(index=False))

    # Analyze recent trends
    print("\n=== 30-Day Statistics ===")
    stats, recent = analyze_recent_trends(df, days=30)
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")

    # Generate forecasts
    print("\n=== 10-Day Ahead Forecasts ===")
    forecasts = forecast_simple(df, days_ahead=10)
    for method, value in forecasts.items():
        print(f"{method}: {value:.4f}")

    # Calculate percentiles for submission
    print("\n=== Forecast Distribution Analysis ===")
    recent_30 = df.tail(30)['value']

    # Use recent volatility to create a distribution
    current = recent_30.iloc[-1]
    std = recent_30.std()
    mean = recent_30.mean()

    print(f"Current value: {current:.4f}")
    print(f"30-day mean: {mean:.4f}")
    print(f"30-day std: {std:.4f}")

    # Simple forecast: mean of forecasts
    forecast_mean = np.mean([forecasts['sma_30'], forecasts['ewma'],
                             forecasts['current_value'], forecasts['median']])
    print(f"\nCombined forecast (mean of methods): {forecast_mean:.4f}")

    # Save data for further analysis
    output = {
        'latest_data': df[['date', 'value']].tail(10).to_dict('records'),
        'stats': {k: float(v) if isinstance(v, (np.floating, float)) else str(v)
                 for k, v in stats.items()},
        'forecasts': forecasts,
        'combined_forecast': float(forecast_mean)
    }

    with open('yield_analysis.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)

    print("\nAnalysis saved to yield_analysis.json")

    # Calculate scenario-based percentiles
    print("\n=== Scenario Analysis ===")
    print("Assuming 10 days to resolution (Dec 19, 2025)")
    print("\nKey events:")
    print("- Fed meeting Dec 9-10 (87% chance of 25bp cut)")
    print("- Potential market reaction to Fed guidance")

    # Consider different scenarios
    scenarios = {
        'dovish_fed': current - 0.10,  # Fed signals more cuts
        'baseline': forecast_mean,      # Market expectations hold
        'hawkish_fed': current + 0.10,  # Fed signals fewer cuts
    }

    print("\nScenario forecasts for Dec 19:")
    for scenario, value in scenarios.items():
        print(f"{scenario}: {value:.4f}")

if __name__ == "__main__":
    main()
