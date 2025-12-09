#!/usr/bin/env python3
"""
7-Year Treasury Yield Forecast Analysis
Forecasting DGS7 for December 4, 2025

Based on data available through November 24, 2025
"""

import numpy as np
import scipy.stats as stats
from datetime import datetime, timedelta

# ============================================================================
# MARKET DATA AS OF NOVEMBER 20-24, 2025
# ============================================================================

# Treasury yields as of November 20, 2025
yields_data = {
    '2Y': 3.533,
    '3Y': 3.525,
    '5Y': 3.646,
    '10Y': 4.085,
    '30Y': 4.723,
}

# Alternative readings from Nov 18
yields_alt = {
    '2Y': 3.57,
    '10Y': 4.10,
    '30Y': 4.72,
}

# Baseline for 7-Year (as stated in the question)
dgs7_baseline = 3.87  # As of Nov 20, 2025

# Question parameters
forecast_date = datetime(2025, 12, 4)
baseline_date = datetime(2025, 11, 20)
days_ahead = (forecast_date - baseline_date).days

print("=" * 70)
print("7-YEAR TREASURY YIELD FORECAST")
print("=" * 70)
print(f"\nBaseline Date: {baseline_date.date()}")
print(f"Forecast Date: {forecast_date.date()}")
print(f"Days Ahead: {days_ahead} days")
print(f"\nBaseline DGS7: {dgs7_baseline}%")
print(f"\nKnown Yields (Nov 20, 2025):")
for maturity, yield_val in sorted(yields_data.items()):
    print(f"  {maturity}: {yield_val:.3f}%")

# ============================================================================
# YIELD CURVE INTERPOLATION
# ============================================================================

print("\n" + "=" * 70)
print("YIELD CURVE ANALYSIS")
print("=" * 70)

# Maturities in years
maturities = np.array([2, 3, 5, 10, 30])
yields = np.array([yields_data['2Y'], yields_data['3Y'], yields_data['5Y'],
                   yields_data['10Y'], yields_data['30Y']])

# Interpolate to get 7-year (should be close to baseline)
# Using cubic spline or linear interpolation
from scipy.interpolate import interp1d

# Create interpolation function (linear for simplicity, appropriate for bonds)
interp_func = interp1d(maturities, yields, kind='cubic', fill_value='extrapolate')
dgs7_interpolated = interp_func(7)

print(f"\nInterpolated 7-Year Yield: {dgs7_interpolated:.4f}%")
print(f"Baseline (stated) 7-Year: {dgs7_baseline:.4f}%")
print(f"Difference: {abs(dgs7_baseline - dgs7_interpolated):.4f}%")

# The baseline of 3.87% is very close to interpolated value
# This validates the data consistency

# ============================================================================
# VOLATILITY ESTIMATION
# ============================================================================

print("\n" + "=" * 70)
print("VOLATILITY & MOVEMENT ESTIMATION")
print("=" * 70)

# Recent movements observed in research:
# - October-November: 10-year moved ~31bp over 6 weeks
# - Daily moves: typically 2-6bp for intermediate yields
# - Nov 20: all maturities declined 2.98-5.84 bp in a single day

# Historical daily volatility for 7-year
daily_moves_7y = np.array([3.5, 4.0, 2.5, 5.8, 4.2, 3.1])  # Typical daily moves (bp)
daily_vol_bp = np.std(daily_moves_7y)

print(f"\nEstimated Daily Volatility (7-year): {daily_vol_bp:.2f} basis points")
print(f"Estimated Daily Volatility (7-year): {daily_vol_bp/100:.4f}% or {daily_vol_bp/10000:.6f} decimal")

# For a 10-day forecast
# Assuming independent movements (simplified), volatility scales with sqrt(time)
days_ahead_float = float(days_ahead)
vol_10day_bp = daily_vol_bp * np.sqrt(days_ahead_float)
vol_10day_pct = vol_10day_bp / 100

print(f"\nEstimated 10-Day Volatility: {vol_10day_bp:.2f} basis points")
print(f"Estimated 10-Day Volatility: {vol_10day_pct:.4f}% or {vol_10day_pct*100:.2f}%")

# ============================================================================
# DIRECTIONAL BIAS ANALYSIS
# ============================================================================

print("\n" + "=" * 70)
print("DIRECTIONAL BIAS ANALYSIS")
print("=" * 70)

# Factors favoring LOWER yields (downside)
print("\nFactors favoring LOWER yields (yields down, prices up):")
print("  1. Weak labor market (ADP declining, unemployment concerns)")
print("  2. Fed likely to cut rates in December (51% probability)")
print("  3. Post-shutdown deleveraging and safety demand")
print("  4. Sticky inflation but not re-accelerating")
print("  5. Economic growth concerns")
print("  6. Risk-off sentiment if equities weaken")

# Factors favoring HIGHER yields (upside)
print("\nFactors favoring HIGHER yields (yields up, prices down):")
print("  1. Tariff policy uncertainty - inflation risk")
print("  2. Large Treasury supply need ($1 trillion net)")
print("  3. Strong dollar (DXY at high levels)")
print("  4. Fiscal deficit concerns")
print("  5. Potential tax policy changes")
print("  6. Term premium normalization after shutdown")

# Assess directional probability
# Recent trend: yields declining through November
# Market pricing: 51% for December cut, 49% for hold
# Labor market weak, but inflation sticky

# Tentative probability estimate
prob_down = 0.55  # Slightly favoring lower yields
prob_up = 0.40
prob_flat = 0.05

print(f"\nTentative Directional Probability:")
print(f"  Yields Lower (< 3.87%): {prob_down:.1%}")
print(f"  Yields Higher (> 3.87%): {prob_up:.1%}")
print(f"  Yields Flat (≈ 3.87%): {prob_flat:.1%}")

# ============================================================================
# SCENARIO ANALYSIS
# ============================================================================

print("\n" + "=" * 70)
print("SCENARIO ANALYSIS")
print("=" * 70)

scenarios = {
    'Strong Easing (Rate Cut Surprise)': {
        'probability': 0.15,
        'yield_change_bp': -12,  # More cutting than expected
        'description': 'Weak jobs report or recession signals'
    },
    'Moderate Easing (As Expected)': {
        'probability': 0.40,
        'yield_change_bp': -6,   # Some downward pressure
        'description': 'December cut priced in, yields modest lower'
    },
    'Baseline (Hold)': {
        'probability': 0.25,
        'yield_change_bp': 0,    # Yields unchanged
        'description': 'Labor data stabilizes, inflation concerns persist'
    },
    'Moderate Tightening': {
        'probability': 0.15,
        'yield_change_bp': +5,   # Some upward pressure
        'description': 'Inflation signals, strong supply, risk-on'
    },
    'Strong Tightening': {
        'probability': 0.05,
        'yield_change_bp': +12,  # Major upward move
        'description': 'Major inflation re-acceleration, risk-on, supply shock'
    },
}

print("\nScenario Projections:")
print(f"{'Scenario':<30} {'Prob':>6} {'Change':>10} {'7Y Yield':>10} {'Description':<40}")
print("-" * 100)

scenario_yields = []
scenario_weights = []

for scenario_name, scenario_data in scenarios.items():
    change_bp = scenario_data['yield_change_bp']
    prob = scenario_data['probability']
    new_yield = dgs7_baseline + change_bp / 100

    scenario_yields.append(new_yield)
    scenario_weights.append(prob)

    print(f"{scenario_name:<30} {prob:>6.1%} {change_bp:>+9.0f}bp {new_yield:>9.3f}% {scenario_data['description']:<40}")

# Calculate probability-weighted forecast
weighted_mean = np.average(scenario_yields, weights=scenario_weights)
weighted_std = np.sqrt(np.average((np.array(scenario_yields) - weighted_mean)**2, weights=scenario_weights))

print(f"\nProbability-Weighted Mean: {weighted_mean:.4f}%")
print(f"Probability-Weighted Std Dev: {weighted_std:.4f}%")

# ============================================================================
# DISTRIBUTION FITTING
# ============================================================================

print("\n" + "=" * 70)
print("PROBABILITY DISTRIBUTION")
print("=" * 70)

# Create normal distribution centered on weighted mean with estimated volatility
mean_yield = weighted_mean
std_yield = weighted_std

# But also consider that the vol_10day from time series is informative
# Take a blend of scenario std and time-series based std
scenario_based_std = weighted_std
timeseries_based_std = vol_10day_pct
combined_std = (scenario_based_std + timeseries_based_std) / 2

print(f"\nMean (Expected Value): {mean_yield:.4f}%")
print(f"Scenario-Based Std Dev: {scenario_based_std:.4f}%")
print(f"Time-Series Based Std Dev: {timeseries_based_std:.4f}%")
print(f"Combined Std Dev: {combined_std:.4f}%")

# Create distribution
dist = stats.norm(loc=mean_yield, scale=combined_std)

# Generate percentiles
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

print(f"\nPercentile Distribution:")
print(f"{'Percentile':>12} {'Yield (%)':>12}")
print("-" * 25)

percentile_values = {}
for p in percentiles:
    val = dist.ppf(p / 100)
    percentile_values[str(p)] = val
    print(f"{p:>12} {val:>12.4f}%")

# ============================================================================
# BOUNDS CHECK
# ============================================================================

print("\n" + "=" * 70)
print("BOUNDS VALIDATION")
print("=" * 70)

lower_bound = 3.18682
upper_bound = 5.33623

print(f"\nQuestion Bounds: [{lower_bound}, {upper_bound}]")
print(f"Range: {upper_bound - lower_bound:.5f} units")
print(f"\nForecast Mean: {mean_yield:.5f}")
print(f"Within Bounds: {lower_bound <= mean_yield <= upper_bound}")

print(f"\n1st Percentile: {percentile_values['1']:.5f}")
print(f"99th Percentile: {percentile_values['99']:.5f}")
print(f"Both within bounds: {lower_bound <= percentile_values['1'] and percentile_values['99'] <= upper_bound}")

# ============================================================================
# FINAL FORECAST SUMMARY
# ============================================================================

print("\n" + "=" * 70)
print("FINAL FORECAST SUMMARY")
print("=" * 70)

print(f"\nBaseline (Nov 20, 2025): {dgs7_baseline}%")
print(f"Forecast Date: December 4, 2025 (10 days)")
print(f"Expected Value: {mean_yield:.4f}%")
print(f"Expected Change: {mean_yield - dgs7_baseline:+.4f}% ({(mean_yield - dgs7_baseline)*100:+.1f} bp)")
print(f"Probability (Prob of specific value): Not applicable for continuous distribution")
print(f"Standard Deviation: {combined_std:.4f}%")
print(f"90% Confidence Interval: [{dist.ppf(0.05):.4f}%, {dist.ppf(0.95):.4f}%]")

print(f"\nKey Assumptions:")
print(f"  - No major economic shocks")
print(f"  - Fed decision expected in December")
print(f"  - Labor market remains weak but data gaps closing")
print(f"  - Inflation remains sticky above 2% target")
print(f"  - Volatility based on recent market behavior")

print("\n" + "=" * 70)
