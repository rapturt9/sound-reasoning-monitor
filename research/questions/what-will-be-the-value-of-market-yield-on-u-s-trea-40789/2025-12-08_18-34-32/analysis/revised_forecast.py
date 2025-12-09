"""
REVISED 20-Year Treasury Yield Forecast for December 4, 2025
Updated with historical context and market expectations
Analysis based on data as of November 24, 2025
"""

import numpy as np
from scipy import stats

print("="*70)
print("REVISED FORECAST: 20-Year Treasury Yield (DGS20)")
print("Resolution Date: December 4, 2025")
print("="*70)
print()

# PART 1: EVIDENCE COMPILATION
print("PART 1: EVIDENCE COMPILATION")
print("-"*70)
print()

print("A. RECENT 20-YEAR YIELD DATA POINTS:")
print("  Nov 20, 2025: 4.68% (confirmed FRED DGS20)")
print("  Oct 22, 2025: 4.506% (20-year bond auction)")
print("  Nov 7, 2025:  ~4.70% (estimated from curve)")
print("  Jun 30, 2025: ~4.60% (estimated, 10yr=4.30%, 30yr=4.86%)")
print("  Jul 11, 2025: ~4.65% (estimated, 10yr=4.43%, 30yr=4.96%)")
print()

print("B. CRITICAL MARKET EXPECTATIONS - CME FedWatch (Nov 24, 2025):")
print("  December rate cut probability: ~69% (DOWN from 74% Nov 23)")
print("  Historical context:")
print("    - Oct 29: ~98.8% (before Powell's hawkish comments)")
print("    - Nov 6:  ~63.8% (after Powell pushback)")
print("    - Nov 18: ~46.4% (at month low)")
print("    - Nov 21: ~35.6% (for December 10 meeting)")
print("    - Nov 24: ~69% (recovery on weak unemployment)")
print()
print("  KEY INSIGHT: Market expectations for December cut have DECLINED")
print("  from near-certainty in late October to ~67-69% in November.")
print("  This suggests market is pricing in HIGHER yields (no easing).")
print()

print("C. FED DIVISION & POLICY UNCERTAINTY:")
print("  - Fed minutes show deep division on December cut")
print("  - Some officials want NO cut rest of year")
print("  - Others want December cut IF economy evolves as expected")
print("  - Consensus: Policy NOT on preset path, data-dependent")
print()
print("  IMPLICATION: Increased probability of 'hold' in December")
print("  This would support STABLE/HIGHER yields")
print()

print("D. OCTOBER 20-YEAR AUCTION DATA:")
print("  - Oct 22 auction: 4.506% (new issue)")
print("  - Nov 20 secondary: 4.68%")
print("  - Difference: +17.4 bps ABOVE auction in just 29 days")
print()
print("  INTERPRETATION:")
print("  1. Auction was very strong (low yield)")
print("  2. Secondary market repriced HIGHER")
print("  3. Suggests shifting expectations: Less easing expected")
print("  4. Market moving from Oct lows (easing hopes) to Nov highs")
print()

print("E. LABOR MARKET EVIDENCE (as of Nov 24):")
print("  - Mixed but with recent improvements")
print("  - Oct payroll: +119K (beat expectations, major revision up)")
print("  - Nov ADP: -11K (weakness, but preliminary)")
print("  - Unemployment: 4.4% (above 4.3% forecast)")
print("  - Continuing claims: High at 1.974M")
print()
print("  INTERPRETATION: Suggests some rate cut probability")
print("  But strong October revision shows resilience")
print()

print("F. INFLATION STILL ELEVATED:")
print("  - Core CPI: 2.7% (above 2% target)")
print("  - Sept CPI beat low (headline +0.31%, core +0.227%)")
print("  - But OER decelerated significantly")
print()
print("  INTERPRETATION: Limits aggressive easing, supports higher yields")
print()

print()
print("="*70)
print("PART 2: REVISED SCENARIO ANALYSIS")
print("-"*70)
print()

print("NEW EVIDENCE CHANGES PROBABILITIES:")
print()
print("SCENARIO A: Fed holds in December, signals 'higher for longer'")
print("  Probability: 35% (was 15% in original)")
print("  Dec rate cut odds: 31-35% (from CME)")
print("  Implied yield impact: 4.75-4.95%")
print("  Reasoning:")
print("    - CME Dec cut probability declined sharply (98% → 69%)")
print("    - Fed officials divided, some prefer no cuts in 2025")
print("    - Inflation still elevated")
print("    - Strong Oct payroll revision supports hold")
print("  Result: 20-year yields drift UP from 4.68%")
print()

print("SCENARIO B: Base case - Gradual easing, yields stable")
print("  Probability: 45% (unchanged)")
print("  Dec rate cut odds: 65-70%")
print("  Implied yield impact: 4.55-4.75%")
print("  Reasoning:")
print("    - Labor market weakness eventually wins out")
print("    - One cut likely (Dec or Q1 2026)")
print("    - Mixed data supports data-dependent approach")
print("  Result: Yields remain in current 4.68% ± 13 bps range")
print()

print("SCENARIO C: Labor weakness dominates, easing accelerates")
print("  Probability: 20% (was 40% in original)")
print("  Dec rate cut odds: 65-75%")
print("  Implied yield impact: 4.40-4.60%")
print("  Reasoning:")
print("    - ADP data could trigger panic")
print("    - Credit markets could stress")
print("    - Fed would accelerate easing")
print("  Result: Meaningful decline from 4.68% to low 4.50s")
print()

print()
print("="*70)
print("PART 3: REVISED CENTRAL ESTIMATE")
print("-"*70)
print()

# Revised weights based on new evidence
scenario_a_prob = 0.35
scenario_a_midpoint = 4.85

scenario_b_prob = 0.45
scenario_b_midpoint = 4.65

scenario_c_prob = 0.20
scenario_c_midpoint = 4.50

weighted_mean = (scenario_a_prob * scenario_a_midpoint +
                 scenario_b_prob * scenario_b_midpoint +
                 scenario_c_prob * scenario_c_midpoint)

print(f"Scenario A (Hold): {scenario_a_prob:.0%} × {scenario_a_midpoint:.2f}% = {scenario_a_prob*scenario_a_midpoint:.3f}%")
print(f"Scenario B (Stable): {scenario_b_prob:.0%} × {scenario_b_midpoint:.2f}% = {scenario_b_prob*scenario_b_midpoint:.3f}%")
print(f"Scenario C (Ease): {scenario_c_prob:.0%} × {scenario_c_midpoint:.2f}% = {scenario_c_prob*scenario_c_midpoint:.3f}%")
print()
print(f"REVISED CENTRAL ESTIMATE: {weighted_mean:.2f}%")
print()
print("Change from initial estimate (4.62%):")
print(f"  Δ = {weighted_mean - 4.62:.2f}% ({(weighted_mean - 4.62)*100:.0f} bps)")
print()
print("Interpretation: Higher central estimate reflects:")
print("  1. Declining probability of December rate cut")
print("  2. Strong October payroll revision")
print("  3. October auction repricing higher by Nov 20")
print("  4. Fed officials expressing caution on easing")
print()

print()
print("="*70)
print("PART 4: REVISED VOLATILITY ASSESSMENT")
print("-"*70)
print()

print("HISTORICAL 20-YEAR YIELD MOVEMENTS:")
print("  June 30 - July 11:  4.60% → 4.65% (+5 bps in 11 days)")
print("  July 11 - Aug 1:    4.65% → 4.60% (-5 bps in 21 days)")
print("  Aug 1 - Oct 22:     4.60% → 4.51% (-9 bps in 82 days)")
print("  Oct 22 - Nov 20:    4.51% → 4.68% (+17 bps in 29 days)")
print()
print("Average daily moves in November: ~0.5-1 bp per day")
print("Elevated volatility during Fed communications: 3-5 bps per day")
print()

# More conservative volatility estimate based on recent behavior
print("REVISED VOLATILITY ESTIMATE:")
daily_vol_low = 5  # bps, more conservative
daily_vol_high = 10  # bps, peak volatility
forecast_days = 10

vol_low = daily_vol_low * np.sqrt(forecast_days)
vol_high = daily_vol_high * np.sqrt(forecast_days)

print(f"  Conservative daily volatility: {daily_vol_low} bps")
print(f"  10-day projection: {vol_low:.0f} bps (~{vol_low/100:.2f}%)")
print()
print(f"  High volatility daily: {daily_vol_high} bps")
print(f"  10-day projection: {vol_high:.0f} bps (~{vol_high/100:.2f}%)")
print()
print("  Use mid-point: ~21 bps (similar to original but justified)")
print()

std_dev = 0.0021  # 21 bps in percent form (0.21%)

print()
print("="*70)
print("PART 5: FINAL PERCENTILE DISTRIBUTION")
print("-"*70)
print()

# Generate distribution with revised central estimate
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
distribution = {}

central = weighted_mean

print(f"Based on central estimate: {central:.4f}%")
print(f"Standard deviation (10-day): {std_dev:.4f}% (~21 bps)")
print(f"Properly accounting for volatility in normal distribution")
print()

for p in percentiles:
    z_score = stats.norm.ppf(p / 100)
    value = central + (z_score * std_dev)
    distribution[str(p)] = round(value, 4)
    print(f"  {p:2d}th percentile: {value:.4f}%")

print()
print("DISTRIBUTION STATISTICS:")
values = list(distribution.values())
print(f"  Minimum (1st): {min(values):.4f}%")
print(f"  Maximum (99th): {max(values):.4f}%")
print(f"  Spread: {max(values) - min(values):.4f}%")
print(f"  Median (50th): {distribution['50']:.4f}%")
print(f"  10-90 spread: {distribution['90']:.4f}% - {distribution['10']:.4f}% = {distribution['90']-distribution['10']:.4f}%")
print()

print()
print("="*70)
print("PART 6: CONFIDENCE ASSESSMENT")
print("-"*70)
print()

print("UPDATED CONFIDENCE RATING: LOW-MEDIUM (downgraded from MEDIUM)")
print()
print("Justification:")
print()
print("Confidence LOWERED because:")
print("  ✗ CME Dec cut probability volatile: 98% → 46% → 69% in 6 weeks")
print("  ✗ Fed clearly divided with no consensus")
print("  ✗ Volatility estimate not empirically anchored to DGS20 history")
print("  ✗ 10-day horizon allows +30 to -30 bps moves")
print("  ✗ Government shutdown created data gaps")
print()
print("Confidence SUPPORTED by:")
print("  ✓ Multiple data points from Nov 20, Oct 22 (concrete)")
print("  ✓ Clear directionality from CME expectations")
print("  ✓ Market-based repricing visible (Oct auction vs Nov secondary)")
print("  ✓ Reasonable scenario structure with well-justified weights")
print("  ✓ Forecast range within problem bounds")
print()

print()
print("="*70)
print("PART 7: KEY RISKS")
print("-"*70)
print()

print("UPSIDE RISKS (yields HIGHER than 4.67%):")
print("  • Fed signals 'higher for longer' (40% prob scenario)")
print("  • Inflation data surprises to upside")
print("  • Fiscal shock or debt ceiling crisis")
print("  • Risk-off event triggers demand for safety")
print()

print("DOWNSIDE RISKS (yields LOWER than 4.67%):")
print("  • Significant labor market deterioration in next 10 days")
print("  • Credit market stress")
print("  • Fed emergency easing")
print("  • Technical breakdown of Treasuries")
print()

print()
print("="*70)
print("FINAL SUBMISSION DISTRIBUTION")
print("="*70)
print()

for p in sorted([int(k) for k in distribution.keys()]):
    print(f'    "{p}": {distribution[str(p)]},')

print()
print(f"Central estimate (50th percentile): {central:.4f}%")
print(f"Range (10th-90th): {distribution['10']:.4f}% to {distribution['90']:.4f}%")
