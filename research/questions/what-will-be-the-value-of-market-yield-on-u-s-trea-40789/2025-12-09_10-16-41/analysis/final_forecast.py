#!/usr/bin/env python3
"""
REVISED FORECAST: Treasury 20-Year Yield Dec 4, 2025
Correcting for:
1. Historical volatility base-rate
2. Macro catalysts (JOLTS Dec 2, weekly claims)
3. Government shutdown impact on data
4. Statistically consistent percentiles
"""

import numpy as np
import json

print("=" * 75)
print("FINAL REVISED FORECAST: 20-YEAR TREASURY YIELD, DECEMBER 4, 2025")
print("=" * 75)

print("\n1. EVIDENCE ASSEMBLY")
print("-" * 75)

print("""
RECENT DATA (through Nov 24):
  - Nov 20-21: 4.67-4.68% (current level)
  - Nov range: 4.61% to 4.73% (12 bp range)
  - Nov mean: 4.69%
  - Oct: 4.61%

HISTORICAL VOLATILITY:
  - Typical daily move: 2-5 bp (normal environment)
  - Nov mean daily change: 2.77 bp
  - 10-day volatility (rule of sqrt time): ~26-50 bp sigma

MACRO CATALYSTS (Nov 24 - Dec 4):
  ✓ JOLTS (Job Openings) - scheduled Dec 2
  ✓ Weekly jobless claims - released Thursdays
  ✓ No major Fed communication expected
  ✓ CPI released AFTER (Dec 10) - won't affect
  ✓ Year-end positioning beginning

GOVERNMENT SHUTDOWN CONTEXT:
  - Recent shutdown disrupted data collection
  - Creates uncertainty about November labor data
  - Fed said Dec 9-10 rate cut is NOT foregone conclusion
  - Market pricing ~43% prob of Dec rate cut (as of mid-Nov)

FED POLICY STANCE:
  - Cautious on further cuts
  - Sticky inflation at 3.0% (above 2% target)
  - Will be data-dependent
""")

print("\n2. SCENARIO BUILDING")
print("-" * 75)

base_yield = 4.68
scenarios = {
    'Weak labor data → dovish pivot': {
        'prob': 0.20,
        'move_bps': -15,
        'description': 'JOLTS miss + weak claims → Fed signals Dec cut possible'
    },
    'Stable data, no surprise': {
        'prob': 0.55,
        'move_bps': 0,
        'description': 'In-line JOLTS/claims, market expects Fed pause'
    },
    'Strong labor market': {
        'prob': 0.20,
        'move_bps': +12,
        'description': 'Better-than-expected JOLTS/claims → inflation sticky'
    },
    'Risk-off market stress': {
        'prob': 0.05,
        'move_bps': -25,
        'description': 'Market dislocation, flight to safety'
    },
}

print("Scenario Analysis:")
weighted_move_bps = 0
for scenario, params in scenarios.items():
    move_pct = params['move_bps'] / 100
    forecast_yield = base_yield + move_pct
    print(f"  {scenario:35s}")
    print(f"    Prob: {params['prob']:.0%} | Move: {params['move_bps']:+3d} bps → {forecast_yield:.4f}%")
    print(f"    ({params['description']})")
    weighted_move_bps += params['prob'] * params['move_bps']
    print()

weighted_forecast = base_yield + weighted_move_bps / 100
print(f"Probability-weighted forecast: {weighted_forecast:.4f}%")
print(f"Expected move: {weighted_move_bps:+.1f} bps")

print("\n3. VOLATILITY CALIBRATION")
print("-" * 75)

# Volatility needs to incorporate:
# 1. Recent realized vol (2.77 bps/day)
# 2. Macro event risk (JOLTS, claims)
# 3. Market uncertainty (shutdown effects, Fed pause)

daily_vol_base = 0.030  # 30 bps (accounting for event risk)
trading_days = 7  # ~7 trading days in 10 calendar days
ten_day_sigma = daily_vol_base * np.sqrt(trading_days)

print(f"Base daily volatility: {daily_vol_base*100:.1f} bps")
print(f"Trading days: {trading_days}")
print(f"10-day volatility (sqrt-time rule): {ten_day_sigma*100:.0f} bps")
print(f"Standard deviation: σ = {ten_day_sigma:.4f}% ({ten_day_sigma*100:.1f} bps)")

# This should be used for the distribution
mu = 4.68
sigma = ten_day_sigma  # ~0.0796% or 79.6 bps

print(f"\nDistribution Parameters:")
print(f"  μ (mean): {mu:.4f}%")
print(f"  σ (std dev): {sigma:.4f}% ({sigma*100:.1f} bps)")

print("\n4. PERCENTILE CALCULATION (PROPER NORMAL DISTRIBUTION)")
print("-" * 75)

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
    99: 2.326,
}

percentiles = {}
print("Percentile | Yield (%) | Change (bps) | Interpretation")
print("-" * 65)
for p, z in sorted(z_scores.items()):
    value = mu + z * sigma
    change_bps = (value - mu) * 100
    percentiles[str(p)] = round(value, 4)

    if p == 50:
        interp = "Central forecast"
    elif p < 50:
        interp = f"Bullish scenario"
    else:
        interp = f"Bearish scenario"

    print(f"  {p:>3}      | {value:.4f}   | {change_bps:+6.1f}   | {interp}")

print("\n5. VALIDATION")
print("-" * 75)

pct_values = [percentiles[str(p)] for p in sorted(z_scores.keys())]
is_strictly_increasing = all(pct_values[i] <= pct_values[i+1] for i in range(len(pct_values)-1))
print(f"Strictly increasing: {is_strictly_increasing}")
print(f"Min: {min(pct_values):.4f}%")
print(f"Max: {max(pct_values):.4f}%")
print(f"Full range: {max(pct_values) - min(pct_values):.4f}%")
print(f"10th-90th range: {percentiles['90'] - percentiles['10']:.4f}% ({(percentiles['90'] - percentiles['10'])*100:.1f} bps)")
print(f"25th-75th range: {percentiles['75'] - percentiles['25']:.4f}% ({(percentiles['75'] - percentiles['25'])*100:.1f} bps)")

print("\n6. CONFIDENCE CALIBRATION")
print("-" * 75)

print(f"""
Confidence Level: LOW-MODERATE

Justification:
  ✓ Base case well-defined (current level ~4.68%)
  ✓ Recent data stable (Nov range 12 bps)
  ✗ Macro event risk present (JOLTS data Dec 2)
  ✗ Government shutdown created data fog
  ✗ Fed policy uncertain (43% prob Dec cut)
  ✗ Inflation regime sticky but uncertain

Distribution width: {(percentiles['90'] - percentiles['10'])*100:.0f} bps (10th-90th)
  → Reflects ~80% confidence in {percentiles['90']:.4f}% to {percentiles['10']:.4f}% range

Rationale for wider distribution:
  - Economic data releases (JOLTS, claims) can move yields 5-15 bps
  - Year-end positioning unwinds typically volatile
  - Recent government shutdown increases uncertainty
  - Fed communications could move market 5-10 bps
""")

print("\n7. SUMMARY FORECAST")
print("-" * 75)

print(f"""
POINT FORECAST: {mu:.4f}%
EXPECTED MOVE: {weighted_move_bps:+.1f} bps (roughly flat)

PROBABILITY DISTRIBUTION:
  Median (50th): {percentiles['50']:.4f}%

HIGH CONFIDENCE RANGE (80% prob):
  Lower: {percentiles['10']:.4f}%
  Upper: {percentiles['90']:.4f}%
  Range: {(percentiles['90'] - percentiles['10'])*100:.0f} bps

MEDIUM CONFIDENCE RANGE (50% prob):
  Lower: {percentiles['25']:.4f}%
  Upper: {percentiles['75']:.4f}%
  Range: {(percentiles['75'] - percentiles['25'])*100:.0f} bps

TAIL RISKS:
  1% worst case (1st pct): {percentiles['1']:.4f}% (yield drops {abs((percentiles['1']-mu)*100):.0f} bps)
  1% best case (99th pct): {percentiles['99']:.4f}% (yield rises {(percentiles['99']-mu)*100:.0f} bps)
""")

print("\n8. EXPORT FORECAST")
print("-" * 75)

forecast_export = {
    'date_cutoff': '2025-11-24',
    'forecast_date': '2025-12-04',
    'days_ahead': 10,
    'last_known_value': 4.68,
    'mean': mu,
    'std_dev': sigma,
    'percentiles': percentiles,
    'confidence': 'low-moderate',
    'reasoning': (
        'Central estimate 4.68% (no move) based on probability-weighted scenarios. '
        'Wider distribution (±80 bps at tails) reflects macro event risk (JOLTS Dec 2, '
        'weekly claims) and government shutdown data fog. Sticky 3% inflation and '
        'Fed caution support stable base case, but labor market surprise could shift market '
        '5-15 bps in either direction.'
    ),
    'scenarios': {
        'dovish (weak labor)': {'prob': 0.20, 'move_bps': -15},
        'base case': {'prob': 0.55, 'move_bps': 0},
        'hawkish (strong labor)': {'prob': 0.20, 'move_bps': +12},
        'risk_off': {'prob': 0.05, 'move_bps': -25},
    }
}

with open('submission_forecast.json', 'w') as f:
    json.dump(forecast_export, f, indent=2)

print("✓ Forecast exported to submission_forecast.json")

# Final verification
print("\n9. FINAL PERCENTILE TABLE (FOR SUBMISSION)")
print("-" * 75)
print(json.dumps(percentiles, indent=2))
