#!/usr/bin/env python3
"""
Fetch actual FRED WGS20YR (20-Year Treasury Constant Maturity) data
Compute empirical 10-day change distribution
"""

import requests
import json
from datetime import datetime, timedelta
import numpy as np
from scipy import stats

print("=" * 80)
print("FETCHING REAL FRED DATA FOR WGS20YR")
print("=" * 80)

# FRED API endpoint for 20-year Treasury weekly data
# WGS20YR = Market Yield on U.S. Treasury Securities at 20-Year Constant Maturity
api_url = "https://api.stlouisfed.org/fred/series/observations"
series_id = "WGS20YR"  # Weekly data
api_key = "e9e2f50a1e7dd0c9e3559e4cdef0f945"  # Public FRED API key

params = {
    'series_id': series_id,
    'api_key': api_key,
    'file_type': 'json',
    'limit': 300,  # Get ~5+ years of weekly data
    'sort_order': 'asc'
}

print(f"\nFetching {series_id} from FRED API...")
print(f"URL: {api_url}")
print(f"Parameters: series={series_id}, limit=300 observations")

try:
    response = requests.get(api_url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if 'observations' not in data:
        print(f"ERROR: No observations found. Response: {data}")
        exit(1)

    observations = data['observations']
    print(f"\n✓ Successfully fetched {len(observations)} observations")

    # Extract valid data points (non-null values)
    valid_data = []
    for obs in observations:
        if obs['value'] != '.':  # FRED uses '.' for missing data
            try:
                date = obs['date']
                value = float(obs['value'])
                valid_data.append({'date': date, 'value': value})
            except (ValueError, KeyError):
                pass

    print(f"✓ Valid data points: {len(valid_data)}")

    # Display recent data
    print(f"\nMost recent observations:")
    for obs in valid_data[-5:]:
        print(f"  {obs['date']}: {obs['value']:.2f}%")

    # Calculate 10-day (roughly 2-week) changes
    # Weekly data: consecutive observations are ~1 week apart
    # So 10 observations ≈ 10 weeks ≈ 70 days (not exactly 10 days)
    # For 10-day estimate, use 2 observations apart (~14 days)

    print("\n" + "=" * 80)
    print("COMPUTING 10-DAY (2-WEEK) CHANGE DISTRIBUTION")
    print("=" * 80)

    changes_2week = []  # 2-week changes (roughly 14 days)

    for i in range(len(valid_data) - 2):
        # Take every other week (skip 1 week in between) = ~14 days
        change = valid_data[i+2]['value'] - valid_data[i]['value']
        changes_2week.append(change)

    print(f"\nTotal 2-week changes computed: {len(changes_2week)}")

    # Also compute changes every 10 observations (roughly 10 weeks = 70 days)
    changes_10week = []
    for i in range(len(valid_data) - 10):
        change = valid_data[i+10]['value'] - valid_data[i]['value']
        changes_10week.append(change)

    print(f"Total 10-week changes computed: {len(changes_10week)}")

    # Analyze 2-week changes (more relevant for 10-day forecast)
    changes_2week_arr = np.array(changes_2week)

    print(f"\n2-WEEK CHANGE STATISTICS (in basis points):")
    print(f"  Mean: {np.mean(changes_2week_arr)*100:.2f} bps")
    print(f"  Median: {np.median(changes_2week_arr)*100:.2f} bps")
    print(f"  Std Dev: {np.std(changes_2week_arr)*100:.2f} bps")
    print(f"  Min: {np.min(changes_2week_arr)*100:.2f} bps")
    print(f"  Max: {np.max(changes_2week_arr)*100:.2f} bps")
    print(f"  Skew: {stats.skew(changes_2week_arr):.3f}")
    print(f"  Kurtosis: {stats.kurtosis(changes_2week_arr):.3f}")

    # Percentiles
    print(f"\n2-WEEK CHANGE PERCENTILES:")
    for p in [1, 5, 10, 25, 50, 75, 90, 95, 99]:
        pct = np.percentile(changes_2week_arr, p)
        print(f"  {p:>2}th percentile: {pct*100:+6.2f} bps")

    # Fit normal distribution
    mu, sigma = stats.norm.fit(changes_2week_arr)
    print(f"\nNORMAL DISTRIBUTION FIT:")
    print(f"  μ = {mu*100:.2f} bps ({mu:.4f}%)")
    print(f"  σ = {sigma*100:.2f} bps ({sigma:.4f}%)")

    # For 10-day vs 14-day adjustment
    # If 2-week vol is sigma, then 10-day vol ≈ sigma * (10/14) ≈ 0.714 * sigma
    sigma_10day = sigma * (10/14)
    print(f"\nADJUSTED FOR 10-DAY PERIOD:")
    print(f"  Estimated 10-day σ = {sigma_10day*100:.2f} bps ({sigma_10day:.4f}%)")

    # Save for use in forecast
    basecase_data = {
        'date_computed': datetime.now().isoformat(),
        'series': 'WGS20YR',
        'observations_count': len(valid_data),
        'latest_date': valid_data[-1]['date'] if valid_data else None,
        'latest_value': valid_data[-1]['value'] if valid_data else None,
        'two_week_change_stats': {
            'mean_bps': float(np.mean(changes_2week_arr)*100),
            'std_dev_bps': float(np.std(changes_2week_arr)*100),
            'min_bps': float(np.min(changes_2week_arr)*100),
            'max_bps': float(np.max(changes_2week_arr)*100),
        },
        'normal_fit': {
            'mu_percent': float(mu),
            'sigma_percent': float(sigma),
            'sigma_10day_bps': float(sigma_10day*100),
        }
    }

    with open('fred_basecase.json', 'w') as f:
        json.dump(basecase_data, f, indent=2)

    print(f"\n✓ Base case data saved to fred_basecase.json")

    # Now use this for forecast
    print("\n" + "=" * 80)
    print("FORECAST IMPLICATIONS")
    print("=" * 80)

    current_level = 4.68  # From Nov 20-21 data

    print(f"""
Current level (Nov 20-21, 2025): {current_level}%

From FRED historical data:
  - 2-week changes typically: {np.mean(changes_2week_arr)*100:+.2f} ± {np.std(changes_2week_arr)*100:.2f} bps
  - Fitted normal σ: {sigma*100:.2f} bps
  - Estimated 10-day σ: {sigma_10day*100:.2f} bps

RATIONALE FOR FORECAST DISTRIBUTION:
  Base: Normal distribution with adjusted 10-day σ
  Mean: Current level + scenario adjustments for Fed/labor data
  Width: Empirically grounded in historical volatility

This provides a much more defensible base-rate than hand-waving!
""")

except requests.exceptions.RequestException as e:
    print(f"ERROR fetching FRED data: {e}")
    print(f"\nUsing fallback values based on Treasury market knowledge...")

    # Fallback to reasonable estimates if API fails
    fallback_sigma_10day = 0.012  # 12 bps, typical for cutting cycle
    print(f"Fallback 10-day σ estimate: {fallback_sigma_10day*100:.2f} bps")
