#!/usr/bin/env python3
"""
Analyze 7-year Treasury yield based on known recent data
"""

import numpy as np
import json
from datetime import datetime

# Recent data from research (YCharts and FRED sources)
recent_data = {
    '2025-12-05': 3.90,
    '2025-12-04': 3.87,
    '2025-12-03': 3.82,
    '2025-12-02': 3.85,
    '2025-12-01': 3.86,
    '2025-11-28': 3.78,
    '2025-11-26': 3.75,
    '2025-11-25': 3.77,
    '2025-11-24': 3.80,
    '2025-11-21': 3.82,
    '2025-11-20': 3.87,
    '2025-11-19': 3.90,
    '2025-11-18': 3.89,
    '2025-11-17': 3.90,
    '2025-11-14': 3.92,
    '2025-11-13': 3.89,
    '2025-11-12': 3.86,
    '2025-11-10': 3.90,
    '2025-11-07': 3.87,
    '2025-11-06': 3.87,
    '2025-11-05': 3.95,
    '2025-11-04': 3.88,
    '2025-11-03': 3.90,
    '2025-10-31': 3.89,
    '2025-10-30': 3.90,
    '2025-10-29': 3.87,
    '2025-10-28': 3.77,
    '2025-10-27': 3.79,
    '2025-10-24': 3.79,
    '2025-10-23': 3.79,
}

def analyze_data():
    """Analyze the recent yield data"""
    values = np.array(list(recent_data.values()))
    dates = list(recent_data.keys())

    print("=" * 70)
    print("7-YEAR TREASURY YIELD ANALYSIS")
    print("=" * 70)
    print(f"\nCurrent Date: 2025-12-09 (today)")
    print(f"Target Date: 2025-12-19 (10 days ahead)")
    print(f"\nMost Recent Value (2025-12-05): {values[0]:.4f}%")
    print(f"Data points analyzed: {len(values)}")
    print(f"Date range: {dates[-1]} to {dates[0]}")

    # Basic statistics
    print("\n" + "=" * 70)
    print("STATISTICAL SUMMARY (30-day recent period)")
    print("=" * 70)
    print(f"Mean:                {np.mean(values):.4f}%")
    print(f"Median:              {np.median(values):.4f}%")
    print(f"Standard Deviation:  {np.std(values):.4f}%")
    print(f"Minimum:             {np.min(values):.4f}%")
    print(f"Maximum:             {np.max(values):.4f}%")
    print(f"Range:               {np.max(values) - np.min(values):.4f}%")

    # Calculate daily changes
    changes = np.diff(values[::-1])  # Reverse to get chronological order
    print(f"\nAverage Daily Change: {np.mean(changes):.4f}%")
    print(f"Daily Volatility:     {np.std(changes):.4f}%")

    # Recent momentum
    last_5_avg = np.mean(values[:5])
    prev_5_avg = np.mean(values[5:10])
    momentum = last_5_avg - prev_5_avg

    print(f"\nRecent Momentum (last 5 vs prev 5 days): {momentum:+.4f}%")
    if momentum > 0:
        print("  → Upward trend")
    elif momentum < 0:
        print("  → Downward trend")
    else:
        print("  → Neutral")

    # Week-over-week comparison
    current_week = np.mean(values[:5])  # Last 5 days
    prev_week = np.mean(values[5:10])   # Previous 5 days
    two_weeks_ago = np.mean(values[10:15])

    print(f"\nWeekly Averages:")
    print(f"  Current week:    {current_week:.4f}%")
    print(f"  Previous week:   {prev_week:.4f}%")
    print(f"  Two weeks ago:   {two_weeks_ago:.4f}%")

    # Forecasting
    print("\n" + "=" * 70)
    print("FORECAST METHODS FOR DEC 19, 2025")
    print("=" * 70)

    current_value = values[0]

    # Method 1: Current value (random walk / no change)
    f1 = current_value
    print(f"\n1. Current Value (Random Walk):     {f1:.4f}%")

    # Method 2: 30-day mean
    f2 = np.mean(values)
    print(f"2. 30-Day Mean:                      {f2:.4f}%")

    # Method 3: Weighted recent average (exponential weighting)
    weights = np.exp(np.linspace(-1, 0, len(values[:10])))
    weights = weights / weights.sum()
    f3 = np.sum(values[:10] * weights)
    print(f"3. Exponentially Weighted (10 days): {f3:.4f}%")

    # Method 4: Linear trend extrapolation
    x = np.arange(len(values))
    coeffs = np.polyfit(x, values[::-1], 1)  # Reverse for chronological order
    days_ahead = 10 + (len(values) - 1)  # Extrapolate 10 days beyond most recent
    f4 = coeffs[0] * days_ahead + coeffs[1]
    print(f"4. Linear Trend (slope={coeffs[0]:.4f}):  {f4:.4f}%")

    # Method 5: Median
    f5 = np.median(values[:10])
    print(f"5. Recent Median (10 days):          {f5:.4f}%")

    # Ensemble forecast
    forecasts = [f1, f2, f3, f4, f5]
    ensemble = np.mean(forecasts)
    print(f"\n{'=' * 70}")
    print(f"ENSEMBLE FORECAST (Mean of methods): {ensemble:.4f}%")
    print(f"{'=' * 70}")

    # Scenario analysis
    print("\n" + "=" * 70)
    print("SCENARIO ANALYSIS")
    print("=" * 70)

    # Based on Fed meeting outcomes
    scenarios = {
        'dovish_surprise': {
            'prob': 0.15,
            'value': ensemble - 0.15,
            'description': 'Fed signals aggressive easing (more cuts than expected)'
        },
        'baseline_dovish': {
            'prob': 0.45,
            'value': ensemble - 0.05,
            'description': 'Expected 25bp cut with dovish guidance'
        },
        'baseline_neutral': {
            'prob': 0.25,
            'value': ensemble,
            'description': 'Expected 25bp cut with neutral guidance'
        },
        'hawkish_surprise': {
            'prob': 0.15,
            'value': ensemble + 0.10,
            'description': 'Fed signals fewer cuts ahead or pauses'
        }
    }

    print("\nBased on Fed Meeting (Dec 9-10) and market reaction:")
    for name, scenario in scenarios.items():
        print(f"\n{name.upper()}")
        print(f"  Probability: {scenario['prob']*100:.0f}%")
        print(f"  Forecast:    {scenario['value']:.4f}%")
        print(f"  {scenario['description']}")

    # Probability-weighted forecast
    weighted_forecast = sum(s['prob'] * s['value'] for s in scenarios.values())
    print(f"\nProbability-weighted forecast: {weighted_forecast:.4f}%")

    # Generate percentile distribution
    print("\n" + "=" * 70)
    print("PERCENTILE DISTRIBUTION FOR SUBMISSION")
    print("=" * 70)

    # Use ensemble forecast as central estimate
    # Use historical volatility and scenario spread to estimate uncertainty
    std_10day = np.std(changes) * np.sqrt(10)  # Scale volatility for 10 days

    # Add scenario uncertainty
    scenario_values = [s['value'] for s in scenarios.values()]
    scenario_spread = np.std(scenario_values)

    # Combined uncertainty
    total_uncertainty = np.sqrt(std_10day**2 + scenario_spread**2)

    print(f"\nCentral Estimate (50th percentile): {weighted_forecast:.4f}%")
    print(f"10-day volatility estimate:         {std_10day:.4f}%")
    print(f"Scenario uncertainty:               {scenario_spread:.4f}%")
    print(f"Total uncertainty (combined):       {total_uncertainty:.4f}%")

    # Generate percentiles using normal distribution
    percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

    # Use a slightly wider distribution to avoid overconfidence
    # Multiply uncertainty by 1.5 for safety margin
    uncertainty_factor = 1.3
    adjusted_std = total_uncertainty * uncertainty_factor

    print(f"\nAdjusted uncertainty (safety margin): {adjusted_std:.4f}%")
    print(f"\nPercentile estimates:")

    from scipy import stats
    percentile_values = {}

    for p in percentiles:
        z_score = stats.norm.ppf(p / 100)
        value = weighted_forecast + z_score * adjusted_std
        percentile_values[str(p)] = round(value, 5)
        print(f"  {p:2d}th percentile: {value:.4f}%")

    # Bounds checking
    lower_bound = 3.18291
    upper_bound = 5.33623

    print(f"\n{'=' * 70}")
    print("BOUNDS CHECK")
    print(f"{'=' * 70}")
    print(f"Question bounds: [{lower_bound}, {upper_bound}]")
    print(f"Our range: [{percentile_values['1']:.4f}, {percentile_values['99']:.4f}]")

    if percentile_values['1'] < lower_bound:
        print(f"  ⚠ 1st percentile is below lower bound")
    if percentile_values['99'] > upper_bound:
        print(f"  ⚠ 99th percentile is above upper bound")

    print(f"\nRange coverage: {(percentile_values['99'] - percentile_values['1']):.4f}% of yield")
    print(f"Percentage of question range: {((percentile_values['99'] - percentile_values['1']) / (upper_bound - lower_bound) * 100):.1f}%")

    # Save results
    output = {
        'analysis_date': '2025-12-09',
        'target_date': '2025-12-19',
        'current_value': float(current_value),
        'statistics': {
            'mean': float(np.mean(values)),
            'median': float(np.median(values)),
            'std': float(np.std(values)),
            'min': float(np.min(values)),
            'max': float(np.max(values)),
            'daily_volatility': float(np.std(changes)),
        },
        'forecasts': {
            'current_value': float(f1),
            'mean_30day': float(f2),
            'ewma': float(f3),
            'linear_trend': float(f4),
            'median': float(f5),
            'ensemble': float(ensemble),
            'weighted_by_scenarios': float(weighted_forecast),
        },
        'uncertainty': {
            'std_10day': float(std_10day),
            'scenario_spread': float(scenario_spread),
            'total_uncertainty': float(total_uncertainty),
            'adjusted_std': float(adjusted_std),
        },
        'percentiles': percentile_values,
        'scenarios': {k: {'prob': v['prob'], 'value': float(v['value']), 'desc': v['description']}
                     for k, v in scenarios.items()}
    }

    with open('yield_analysis.json', 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n{'=' * 70}")
    print("Analysis complete! Results saved to yield_analysis.json")
    print(f"{'=' * 70}")

    return output

if __name__ == "__main__":
    # Import scipy for percentile calculations
    try:
        from scipy import stats
    except ImportError:
        print("Installing scipy...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'scipy', '-q'])
        from scipy import stats

    analyze_data()
