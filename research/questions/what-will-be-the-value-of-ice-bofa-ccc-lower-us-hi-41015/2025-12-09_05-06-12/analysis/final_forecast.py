import numpy as np
import pandas as pd
import json

# Historical data
recent_data = {
    '2025-12-05': 12.36, '2025-12-04': 12.42, '2025-12-03': 12.39,
    '2025-12-02': 12.59, '2025-12-01': 12.62, '2025-11-30': 12.53,
    '2025-11-28': 12.71, '2025-11-27': 12.66, '2025-11-26': 12.66,
    '2025-11-25': 12.67, '2025-11-24': 12.74, '2025-11-21': 12.76,
    '2025-11-20': 12.79, '2025-11-19': 12.83, '2025-11-18': 12.85,
    '2025-11-17': 12.74, '2025-11-14': 12.69, '2025-11-13': 12.74,
    '2025-11-12': 12.58, '2025-11-11': 12.55, '2025-11-10': 12.54,
    '2025-11-07': 12.60, '2025-11-06': 12.53, '2025-11-05': 12.56,
    '2025-11-04': 12.64, '2025-11-03': 12.53, '2025-10-31': 12.33,
    '2025-10-30': 11.93, '2025-10-29': 11.82, '2025-10-28': 11.79,
}

df = pd.DataFrame(list(recent_data.items()), columns=['date', 'yield'])
df['date'] = pd.to_datetime(df['date'])
df = df.sort_values('date')
df['daily_change'] = df['yield'].diff()

print("="*80)
print("FINAL FORECAST - Resolving Contradiction")
print("="*80)

# Calculate 9-day historical moves
nine_day_moves = []
for i in range(len(df) - 9):
    start = df.iloc[i]['yield']
    end = df.iloc[i + 9]['yield']
    move = end - start
    nine_day_moves.append(move)

nine_day_moves = np.array(nine_day_moves)
current_value = 12.36

print("\n1. RECONCILING COMPETING FORCES")
print("="*80)
print("\nFORCE 1: Recent 5-day downtrend")
print(f"   Dec 1 → Dec 5: 12.62% → 12.36% = -26 bps")
print(f"   Daily average: -5.2 bps/day")
print(f"   If continued for 9 days: -47 bps → 11.89%")
print("   Direction: DOWNWARD pressure")

print("\nFORCE 2: Fed cut historical pattern (LIMITED SAMPLE)")
print("   October 2025 cut: Yields widened +70-80 bps in following week")
print("   September 2024 cut: Yields widened +20-40 bps over month")
print("   Pattern: CCC yields WIDEN after Fed cuts (credit risk > rate effect)")
print("   Direction: UPWARD pressure")
print("")
print("   CAVEAT: Only 2 data points - insufficient for strong conclusion")
print("   Could be confounded by other market factors in those periods")

print("\nFORCE 3: Current market positioning")
print("   CCC spreads at 8.68% (below 11.02% long-term avg)")
print("   BB/B bonds already tight (near historical lows)")
print("   Limited room for further compression in higher-rated HY")
print("   Direction: NEUTRAL to slight UPWARD bias")

print("\nFORCE 4: Year-end effects (qualitative)")
print("   Reduced liquidity in late December")
print("   Tax-loss harvesting could pressure some names")
print("   But also: potential year-end rally if risk-on")
print("   Direction: INCREASES VOLATILITY (both directions)")

print("\n2. RESOLUTION: BALANCED FORECAST")
print("="*80)
print("\nGiven the contradiction, the most defensible approach:")
print("1. Recent trend is SHORT-TERM momentum (5 days)")
print("2. Fed cut pattern is UNCERTAIN (only 2 observations)")
print("3. Both forces partially offset each other")
print("4. Result: Forecast NEAR CURRENT LEVEL with wide uncertainty")
print("")
print("MEDIAN FORECAST: 12.35% (essentially unchanged from 12.36%)")
print("")
print("Rationale:")
print("- Recent downtrend (-26 bps/5 days) likely moderates")
print("- Fed cut effect uncertain but could cause widening")
print("- These forces roughly balance out")
print("- High uncertainty warrants wide distribution")

# FINAL DISTRIBUTION
# Median very close to current (12.35% vs 12.36%)
# But WIDE distribution reflecting genuine uncertainty
# Slight upside bias (credit risk from Fed cut pattern)

median_estimate = 12.35

# Use historical 9-day volatility as base
base_vol = nine_day_moves.std()  # 0.333%

# More modest year-end adjustment (15% not 30%, acknowledging lack of data)
vol_adj_factor = 1.15
adjusted_vol = base_vol * vol_adj_factor  # 0.383%

print(f"\n3. DISTRIBUTION PARAMETERS")
print(f"   Median: {median_estimate:.2f}% (only {median_estimate - current_value:+.2f}% from current)")
print(f"   Base 9-day vol: {base_vol:.3f}%")
print(f"   Year-end adjusted vol: {adjusted_vol:.3f}%")
print(f"   (15% adjustment, more conservative than prior 30%)")

# Create distribution with MODEST upside skew
# Acknowledging Fed cut pattern while not over-weighting 2 observations
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

# Slight asymmetry: 1.15x more upside than downside
# (down from 1.35x - less aggressive given small sample)
percentile_values = {
    1: median_estimate - 2.4 * adjusted_vol * 0.95,   # Slightly compressed downside
    5: median_estimate - 1.70 * adjusted_vol * 0.95,
    10: median_estimate - 1.30 * adjusted_vol * 0.95,
    20: median_estimate - 0.85 * adjusted_vol * 0.95,
    25: median_estimate - 0.70 * adjusted_vol * 0.95,
    30: median_estimate - 0.53 * adjusted_vol * 0.95,
    40: median_estimate - 0.26 * adjusted_vol * 0.95,
    50: median_estimate,
    60: median_estimate + 0.26 * adjusted_vol * 1.05,  # Slightly extended upside
    70: median_estimate + 0.53 * adjusted_vol * 1.05,
    75: median_estimate + 0.70 * adjusted_vol * 1.05,
    80: median_estimate + 0.85 * adjusted_vol * 1.05,
    90: median_estimate + 1.30 * adjusted_vol * 1.05,
    95: median_estimate + 1.70 * adjusted_vol * 1.05,
    99: median_estimate + 2.4 * adjusted_vol * 1.05,
}

print("\n4. FINAL PERCENTILE FORECAST")
print("="*80)
for p in percentiles:
    value = percentile_values[p]
    diff_from_current = value - current_value
    diff_from_median = value - median_estimate
    print(f"   {p:2d}th: {value:.2f}%  ({diff_from_current:+.2f}% from current, {diff_from_median:+.2f}% from median)")

downside = median_estimate - percentile_values[1]
upside = percentile_values[99] - median_estimate

print(f"\n5. ASYMMETRY CHECK")
print(f"   Downside range (50th to 1st): {downside:.2f}% ({downside*100:.0f} bps)")
print(f"   Upside range (50th to 99th): {upside:.2f}% ({upside*100:.0f} bps)")
print(f"   Asymmetry ratio: {upside/downside:.2f}x")
print("")
print("   Justification for MODEST upside skew:")
print("   - Fed cut pattern suggests upside risk (but only 2 observations)")
print("   - Credit risk can dominate for CCC bonds")
print("   - Year-end volatility can amplify upward moves")
print("   - Ratio kept moderate (1.15x) given small sample size")

print("\n6. KEY UNCERTAINTIES ACKNOWLEDGED")
print("="*80)
print("✓ Fed cut sample size: Only 2 cuts observed (Sep 2024, Oct 2025)")
print("   - Cannot establish robust causal pattern")
print("   - Other factors may have driven widening in those periods")
print("   - This December cut could behave differently")
print("")
print("✓ Year-end volatility adjustment: 15% increase")
print("   - Based on qualitative understanding (thin markets, positioning)")
print("   - Lacks precise quantitative calibration")
print("   - Conservative adjustment to avoid over-fitting")
print("")
print("✓ Competing forces create genuine uncertainty")
print("   - Recent downtrend vs. potential Fed-induced widening")
print("   - Resolution: forecast NEAR current level with WIDE range")

print("\n7. FINAL SUMMARY")
print("="*80)
print(f"Current value: {current_value:.2f}%")
print(f"Median forecast: {median_estimate:.2f}% ({median_estimate - current_value:+.2f}% change)")
print(f"80% confidence interval: {percentile_values[10]:.2f}% to {percentile_values[90]:.2f}%")
print(f"Full range (1st-99th): {percentile_values[1]:.2f}% to {percentile_values[99]:.2f}%")
print("")
print("Central logic:")
print("- Near-term downtrend and potential Fed widening OFFSET")
print("- Forecast essentially unchanged from current level")
print("- Wide distribution reflects genuine uncertainty")
print("- Modest upside skew acknowledges credit risk (but not overstated)")

# Save
results = {
    'current_value': float(current_value),
    'median_estimate': float(median_estimate),
    'base_volatility': float(base_vol),
    'adjusted_volatility': float(adjusted_vol),
    'percentiles': {str(p): float(v) for p, v in percentile_values.items()},
    'asymmetry_ratio': float(upside / downside),
    'key_uncertainties': [
        'Small sample for Fed cut pattern (n=2)',
        'Year-end volatility adjustment qualitative',
        'Competing forces create genuine uncertainty'
    ]
}

with open('final_forecast_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n" + "="*80)
print("Final forecast saved to final_forecast_results.json")
print("="*80)
