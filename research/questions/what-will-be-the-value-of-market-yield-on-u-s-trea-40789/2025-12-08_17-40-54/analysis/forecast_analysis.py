"""
Analysis for US Treasury 20-Year Yield (DGS20) forecast
Resolution Date: December 4, 2025
Current Date (Backtesting): November 24, 2025
Most Recent Data: November 20, 2025 (DGS20 = 4.68%)
"""

import numpy as np
import json

# Historical data for 20-year yield (from research)
historical_data = {
    '2025-11-20': 4.68,
    '2025-11-13': 4.67,  # Estimated from 30-year at 4.665%
    '2025-11-07': 4.70,  # Derived from 30-year = 4.70%
    '2025-10-22': 4.506,  # 20-year auction
    '2025-10-17': 4.02,  # 10-year (for reference)
    '2025-09-30': 4.15,  # 10-year at month-end (reference)
    '2025-07-11': 4.96,  # 30-year (reference for long-end)
}

print("=" * 70)
print("TREASURY 20-YEAR YIELD FORECAST ANALYSIS")
print("=" * 70)
print()

# Key metrics
recent_20yr = 4.68
recent_date = '2025-11-20'
forecast_date = '2025-12-04'
days_until_resolution = 14

print(f"Most Recent Data (20-year): {recent_20yr}% on {recent_date}")
print(f"Forecast Date: {forecast_date}")
print(f"Days Until Resolution: {days_until_resolution}")
print(f"Bounds: [3.77791, 5.8075]")
print()

# Historical statistics (30-year as proxy for long-end)
long_yields_recent = [4.96, 4.86, 4.70, 4.68, 4.67]
mean_long = np.mean(long_yields_recent)
std_long = np.std(long_yields_recent)

print("Recent Long-End Yield Statistics (last 5 months):")
print(f"  Mean: {mean_long:.2f}%")
print(f"  Std Dev: {std_long:.2f}%")
print(f"  Range: {min(long_yields_recent):.2f}% - {max(long_yields_recent):.2f}%")
print()

# Daily volatility estimate
daily_volatility = std_long / np.sqrt(20)  # Annualized to daily
print(f"Estimated Daily Volatility: {daily_volatility:.2f}%")
print()

# Scenario analysis
print("=" * 70)
print("SCENARIO ANALYSIS")
print("=" * 70)
print()

scenarios = {
    'Very Bullish (No cuts, bonds sell off)': {
        'probability': 0.10,
        'change_bps': 25,
        'description': 'Fed signals no December cut, inflation concerns resurface'
    },
    'Bullish (Modest rate cut, bonds rally)': {
        'probability': 0.20,
        'change_bps': -15,
        'description': 'December rate cut as expected, no surprises'
    },
    'Base Case (Stable)': {
        'probability': 0.45,
        'change_bps': -5,
        'description': 'Yields drift slightly lower on rate-cut expectations'
    },
    'Dovish (Strong rally)': {
        'probability': 0.20,
        'change_bps': -20,
        'description': 'Labor data weak, Fed signals multiple cuts'
    },
    'Dovish Extreme (Strong bond rally)': {
        'probability': 0.05,
        'change_bps': -40,
        'description': 'Recession signals, flight to quality'
    },
}

print("Scenario Probabilities and Outcomes:")
for scenario, details in scenarios.items():
    change = details['change_bps'] / 100
    outcome = recent_20yr + change
    print(f"\n{scenario}:")
    print(f"  Probability: {details['probability']:.0%}")
    print(f"  Yield Change: {details['change_bps']:+.0f} bps")
    print(f"  Outcome: {outcome:.3f}%")
    print(f"  Rationale: {details['description']}")

print()
print("=" * 70)
print("PROBABILITY DISTRIBUTION CONSTRUCTION")
print("=" * 70)
print()

# Build percentile-based distribution
# Central estimate: 4.63% (slight decline from 4.68%)
central = 4.63
lower_1pct = 4.30  # 1st percentile: very low, 99% confidence above this
lower_10pct = 4.45  # 10th percentile
upper_10pct = 4.78  # 90th percentile
upper_99pct = 5.15  # 99th percentile

# Construct smooth percentile distribution
percentiles_dict = {
    "1": 4.30,    # Extreme bearish (strong selloff)
    "5": 4.38,
    "10": 4.45,
    "20": 4.52,
    "25": 4.56,
    "30": 4.58,
    "40": 4.61,
    "50": 4.63,   # Median/Mode
    "60": 4.65,
    "70": 4.70,
    "75": 4.73,
    "80": 4.76,
    "90": 4.82,
    "95": 4.98,
    "99": 5.15,   # Extreme bullish (term premium expansion)
}

print("Percentile Distribution:")
print()
for pct in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles_dict[pct]
    print(f"  {pct:>2}th percentile: {val:.2f}%")

print()
print(f"10th-90th percentile range: {percentiles_dict['10']:.2f}% - {percentiles_dict['90']:.2f}%")
print(f"Range width: {percentiles_dict['90'] - percentiles_dict['10']:.2f}%")
print()

# Check monotonicity
pcts = [int(p) for p in percentiles_dict.keys()]
vals = [percentiles_dict[p] for p in percentiles_dict.keys()]
is_increasing = all(vals[i] <= vals[i+1] for i in range(len(vals)-1))
print(f"Distribution is strictly increasing: {is_increasing}")
print()

# Output for submission
print("=" * 70)
print("FORECAST PARAMETERS")
print("=" * 70)
print()

# Probability that yield will be within bounds
print(f"Lower Bound: 3.77791%")
print(f"Upper Bound: 5.8075%")
print(f"Question Range: [3.77791, 5.8075] (OPEN bounds)")
print()

prob_within_bounds = 0.99  # Very high confidence in staying within bounds
confidence = "high"

print(f"Estimated Probability Outcome is Numeric/Valid: {prob_within_bounds:.0%}")
print(f"Confidence Level: {confidence}")
print()

# Key uncertainties
print("Key Uncertainties:")
print("  1. December FOMC meeting outcome (Dec 9-10)")
print("  2. Labor data release (early December)")
print("  3. Tariff/fiscal policy developments")
print("  4. Inflation data surprises")
print("  5. Global financial stability")
print()

# Final reasoning
print("=" * 70)
print("REASONING SUMMARY")
print("=" * 70)
print()
print("""
Based on the analysis as of November 24, 2025:

1. RECENT LEVEL: 20-year yield at 4.68% as of Nov 20, 2025

2. SHORT-TERM OUTLOOK (14 days to resolution):
   - Limited time for major moves
   - Market expectations: December rate cut likely (~67% probability)
   - Expected direction: Modest decline (slight bond rally)
   - Central scenario: Yield declines 5-10 bps to ~4.58-4.63%

3. PROBABILITY DISTRIBUTION:
   - Peak probability: 4.63% (median)
   - Range: ~4.30% to ~5.15% (1st-99th percentiles)
   - 68% confidence: 4.45% to 4.82%

4. KEY DRIVERS:
   - Fed policy (dovish easing cycle)
   - Labor market weakness
   - Decelerating inflation
   - Fiscal term premium (partially offset by rate-cut expectations)
   - Curve steepening (long-end support)

5. RISK FACTORS:
   - Upside: Tariff escalation, inflation reacceleration, fiscal fears
   - Downside: Recession signals, demand for safety, Fed pivot to more cuts
""")

print()
print("Distribution saved to distribution.json for submission")

# Save distribution
output = {
    "percentiles": percentiles_dict,
    "central_estimate": 4.63,
    "confidence": "high",
    "reasoning": "Fed easing cycle, weak labor market, and curve steepening support modest decline from 4.68% to ~4.63%"
}

with open('/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40789/2025-12-08_17-40-54/analysis/distribution.json', 'w') as f:
    json.dump(output, f, indent=2)

print("Analysis complete.")
