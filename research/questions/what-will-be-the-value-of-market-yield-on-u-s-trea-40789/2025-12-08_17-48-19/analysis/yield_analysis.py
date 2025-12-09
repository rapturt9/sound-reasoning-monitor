"""
Analysis of 20-Year Treasury Yield for December 4, 2025 Forecast
Backtesting scenario: Forecasting as if today is November 24, 2025
"""

import numpy as np
import json
from datetime import datetime

# Known data points from research
historical_data = {
    "2025-07-11": 4.96,      # 30-year yield (10Y at 4.43)
    "2025-08-01": 4.23,      # 10-year data point
    "2025-10-17": 4.02,      # 10-year low (below 4% for first time in year)
    "2025-10-22": 4.506,     # 20-year auction yield (key data point!)
    "2025-10-29": 4.00,      # 10-year (estimated after rate cut)
    "2025-11-07": 4.09,      # 10-year (from Nov 7 data)
    "2025-11-12": 4.064,     # 10-year (from Nov 12 auction day)
    "2025-11-18": 4.12,      # 10-year (from Nov 18)
    "2025-11-20": 4.68,      # 20-year ACTUAL (as stated in question)
}

# Analysis of 20-year to 10-year spread
ten_year_nov_20 = 4.12  # Latest 10-year from Nov 18, likely similar on Nov 20
twenty_year_nov_20 = 4.68  # Given in question

spread_oct = 4.506 - 4.00  # ~50 bps on Oct 22
spread_nov = 20_year_nov_20 - ten_year_nov_20  # ~56 bps

print("=" * 70)
print("20-YEAR TREASURY YIELD FORECAST ANALYSIS")
print("Backtesting Date: November 24, 2025")
print("Resolution Date: December 4, 2025")
print("=" * 70)

print("\n1. RECENT 20-YEAR DATA POINTS:")
print(f"   - Oct 22, 2025: 4.506% (auction)")
print(f"   - Nov 20, 2025: 4.68% (most recent actual data point)")
print(f"   - Change (Oct 22 to Nov 20): +17.4 bps (rising trend)")

print("\n2. 10-YEAR YIELD CONTEXT (for relationship analysis):")
print(f"   - Oct 17, 2025: 4.02%")
print(f"   - Oct 29 (post-Fed cut): ~4.00%")
print(f"   - Nov 12, 2025: 4.064%")
print(f"   - Nov 18, 2025: 4.12%")
print(f"   - Trend: Rising slightly after Oct lows")

print("\n3. YIELD CURVE SPREAD ANALYSIS:")
print(f"   - Oct 22 spread (20Y - 10Y): ~50 basis points")
print(f"   - Nov 20 implied spread: ~56 basis points")
print(f"   - Spread expanding (curve steepening)")

print("\n4. TIME PERIOD ANALYSIS:")
print(f"   - From Nov 20 to Dec 4: 14 days")
print(f"   - Only one FOMC meeting (Dec 10) after resolution date")
print(f"   - Limited major economic data releases before Dec 4")
print(f"   - Employment data delayed until Dec 9 (after resolution)")

print("\n5. VOLATILITY ANALYSIS:")
# Calculate typical movement ranges
movements = [
    4.506 - 4.02,   # Oct 22 vs Oct 17 = +48.6 bps
    4.68 - 4.506,   # Nov 20 vs Oct 22 = +17.4 bps (over ~29 days)
]
avg_movement = np.mean(movements)
std_dev = np.std(movements)

print(f"   - Oct 22-17 movement: {movements[0]:.1f} bps (daily ~2.3 bps)")
print(f"   - Oct 22-Nov 20 movement: {movements[1]:.1f} bps (daily ~0.6 bps)")
print(f"   - Recent trend: Much slower pace of change")
print(f"   - 10-day expected movement range: typically ±2-5 bps for long yields")

print("\n6. KEY FACTORS FOR NOVEMBER 24 - DECEMBER 4 PERIOD:")
print("   SUPPORTING STABILITY/SLIGHT DECLINE:")
print("   - Low expected volatility (no major data before Dec 4)")
print("   - Weakening labor market suggests potential rate cuts")
print("   - Mortgage/long-term rates may benefit from safe-haven demand")
print("   - Government shutdown still ongoing (uncertainty support)")
print("\n   SUPPORTING STABILITY/SLIGHT RISE:")
print("   - Inflation still elevated (3% YoY)")
print("   - Fiscal concerns (high debt, large deficits)")
print("   - Term premium elevated (supports higher long yields)")
print("   - $1 trillion Treasury issuance to absorb")
print("   - Recent trend has been rising (Oct 22 to Nov 20)")

print("\n7. SCENARIO ANALYSIS:")

scenarios = {
    "Bull Case (Lower yields)": {
        "probability": 0.25,
        "rationale": "Labor market data weak, safe-haven demand, Fed cuts",
        "target_range": [4.55, 4.62],
    },
    "Base Case (Stable)": {
        "probability": 0.50,
        "rationale": "Limited catalysts, range-bound trading, sticky inflation",
        "target_range": [4.62, 4.74],
    },
    "Bear Case (Higher yields)": {
        "probability": 0.25,
        "rationale": "Fiscal concerns, inflation sticky, term premium, UST supply",
        "target_range": [4.74, 4.85],
    },
}

total_prob = 0
weighted_midpoint = 0

for scenario, details in scenarios.items():
    midpoint = np.mean(details["target_range"])
    total_prob += details["probability"]
    weighted_midpoint += details["probability"] * midpoint

    print(f"\n   {scenario}")
    print(f"   - Probability: {details['probability']:.0%}")
    print(f"   - Range: {details['target_range'][0]:.2f}% - {details['target_range'][1]:.2f}%")
    print(f"   - Midpoint: {midpoint:.2f}%")
    print(f"   - Rationale: {details['rationale']}")

print(f"\n   WEIGHTED FORECAST: {weighted_midpoint:.3f}%")

print("\n8. PROBABILITY DISTRIBUTION ESTIMATION:")

# Create a probability distribution centered on weighted forecast
base_forecast = weighted_midpoint
lower_bound = 3.77791
upper_bound = 5.8075
range_size = upper_bound - lower_bound

print(f"   - Lower Bound: {lower_bound}")
print(f"   - Upper Bound: {upper_bound}")
print(f"   - Range Size: {range_size:.4f}")
print(f"   - Central Estimate: {base_forecast:.3f}")

# Build percentile distribution
# Use normal-ish distribution centered on base_forecast
# Standard deviation for 10-day period: ~0.15-0.20%

std_dev_10day = 0.12  # Conservative estimate for long-term yields over 10 days

percentiles = {
    "1": max(lower_bound, base_forecast - 3.5 * std_dev_10day),
    "5": max(lower_bound, base_forecast - 2.5 * std_dev_10day),
    "10": max(lower_bound, base_forecast - 2.0 * std_dev_10day),
    "20": max(lower_bound, base_forecast - 1.3 * std_dev_10day),
    "25": max(lower_bound, base_forecast - 1.1 * std_dev_10day),
    "30": max(lower_bound, base_forecast - 0.9 * std_dev_10day),
    "40": max(lower_bound, base_forecast - 0.4 * std_dev_10day),
    "50": base_forecast,  # Median
    "60": min(upper_bound, base_forecast + 0.4 * std_dev_10day),
    "70": min(upper_bound, base_forecast + 0.9 * std_dev_10day),
    "75": min(upper_bound, base_forecast + 1.1 * std_dev_10day),
    "80": min(upper_bound, base_forecast + 1.3 * std_dev_10day),
    "90": min(upper_bound, base_forecast + 2.0 * std_dev_10day),
    "95": min(upper_bound, base_forecast + 2.5 * std_dev_10day),
    "99": min(upper_bound, base_forecast + 3.5 * std_dev_10day),
}

print("\n   PERCENTILE DISTRIBUTION:")
print("   " + "-" * 50)
for pct in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    value = percentiles[pct]
    print(f"   {pct:>2}th percentile: {value:.4f}%")

print("\n" + "=" * 70)
print("FINAL FORECAST SUMMARY")
print("=" * 70)
print(f"\nCentral Estimate (50th percentile): {percentiles['50']:.4f}%")
print(f"10th-90th Percentile Spread: {percentiles['90'] - percentiles['10']:.4f}%")
print(f"Confidence Level: MEDIUM-HIGH")
print(f"\nReasoning:")
print(f"- Recent data (Nov 20): 4.68%, showing upward trend from Oct")
print(f"- Limited catalysts between Nov 24 and Dec 4")
print(f"- Sticky inflation supports higher long yields")
print(f"- Expected range: 4.60% - 4.80%")
print(f"- Most likely: 4.65% - 4.72% (near recent levels)")

# Save percentiles to JSON for submission
percentiles_clean = {k: round(v, 5) for k, v in percentiles.items()}

print("\n" + "=" * 70)
print("PERCENTILES FOR SUBMISSION (JSON FORMAT):")
print("=" * 70)
print(json.dumps(percentiles_clean, indent=2))

# Save to file
with open('/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40789/2025-12-08_17-48-19/analysis/percentiles.json', 'w') as f:
    json.dump(percentiles_clean, f, indent=2)

print("\nPercentiles saved to percentiles.json")
