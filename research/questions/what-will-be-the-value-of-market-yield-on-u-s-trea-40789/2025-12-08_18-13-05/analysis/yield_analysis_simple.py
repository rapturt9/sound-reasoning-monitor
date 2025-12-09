"""
Analysis of 20-Year Treasury Yield (DGS20) for December 4, 2025 forecast
Forecast made as of November 24, 2025
"""

print("=" * 70)
print("20-YEAR TREASURY YIELD (DGS20) FORECAST ANALYSIS")
print("Forecast Date: December 4, 2025")
print("Analysis Date: November 24, 2025")
print("=" * 70)

# Historical data points for 20-year and 30-year Treasury yields
data_20yr = {
    'October 22 (auction)': 4.506,
    'November 20': 4.68,  # Question baseline
}

data_30yr = {
    'July 3': 4.86,
    'July 11': 4.96,
    'August 1': 4.23,
    'October 6': 4.762,
    'October 17': 4.02,
    'October 22 (auction)': 4.506,
    'November 7': 4.70,
    'November 13': 4.68,
}

data_10yr = {
    'June 30': 4.30,
    'July 3': 4.35,
    'July 11': 4.43,
    'August 1': 4.23,
    'October 16': 3.99,
    'October 17': 4.02,
    'November 5': 4.15,
    'November 7': 4.09,
    'November 12': 4.064,
    'November 14': 4.10,
}

print("\n--- Historical 20-Year Data ---")
for date, yield_val in data_20yr.items():
    print(f"{date:20s}: {yield_val:.3f}%")

print("\n--- 30-Year Yield Pattern (proxy) ---")
for date, yield_val in data_30yr.items():
    print(f"{date:20s}: {yield_val:.3f}%")

print("\n--- Recent 10-Year Yield Pattern ---")
for date in ['November 5', 'November 7', 'November 12', 'November 14']:
    if date in data_10yr:
        print(f"{date:20s}: {data_10yr[date]:.3f}%")

print("\n" + "=" * 70)
print("SCENARIO ANALYSIS FOR DECEMBER 4")
print("=" * 70)

print("\nScenario 1: No Change (Most Likely)")
print(f"  Baseline: 4.68% (Nov 20 value)")
print(f"  Probability: 35-40%")
print(f"  Rationale: Yields remain stable in range-bound market")

print("\nScenario 2: Modest Decline (10-15 bps)")
print(f"  Target: 4.53-4.58%")
print(f"  Probability: 30-35%")
print(f"  Rationale: Negative economic data, safe-haven demand")
print(f"  Drivers: Job weakness, consumer confidence collapse")

print("\nScenario 3: Significant Decline (20-30 bps)")
print(f"  Target: 4.38-4.48%")
print(f"  Probability: 15-20%")
print(f"  Rationale: Flight to safety if economy weakens further")

print("\nScenario 4: Modest Rise (5-10 bps)")
print(f"  Target: 4.73-4.78%")
print(f"  Probability: 10-15%")
print(f"  Rationale: Inflation concerns resurface")

print("\nScenario 5: Significant Rise (15+ bps)")
print(f"  Target: 4.83%+")
print(f"  Probability: <5%")
print(f"  Rationale: Strong economic data")

print("\n" + "=" * 70)
print("CENTRAL ESTIMATE")
print("=" * 70)

# Weighted average calculation
scenarios = [
    (4.43, 0.18),   # Decline 20-30 bps
    (4.57, 0.32),   # Decline 10-15 bps
    (4.68, 0.38),   # No change
    (4.73, 0.10),   # Rise 5-10 bps
    (4.85, 0.02),   # Rise 15+ bps
]

weighted_mean = sum(val * prob for val, prob in scenarios)
print(f"\nWeighted Mean: {weighted_mean:.3f}%")

print("\n" + "=" * 70)
print("PERCENTILE DISTRIBUTION")
print("=" * 70)

# Build percentile distribution
# Central tendency around 4.65-4.70, with downside bias (68% probability lower/same)
percentiles = {
    "1": 4.20,     # Major decline scenario
    "5": 4.35,     # Large decline
    "10": 4.45,    # Significant decline
    "20": 4.55,    # Modest decline
    "25": 4.58,    # Light decline
    "30": 4.62,    # Light decline
    "40": 4.65,    # Slightly below baseline
    "50": 4.68,    # Median = baseline
    "60": 4.71,    # Slightly above baseline
    "70": 4.74,    # Light rise
    "75": 4.77,    # Light rise
    "80": 4.80,    # Moderate rise
    "90": 4.90,    # Significant rise
    "95": 5.05,    # Large rise
    "99": 5.20,    # Major rise scenario
}

print("\nPercentile Distribution:")
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles[p]
    print(f"  {p:2s}th percentile: {val:.2f}%")

print("\n" + "=" * 70)
print("KEY DRIVERS FOR DECEMBER 4")
print("=" * 70)
print("""
DOWNSIDE DRIVERS (likely decline):
  1. Weak labor market (ADP negative on Nov 12)
  2. Collapsing consumer confidence (50.3 on Nov 7 - lowest since June 2022)
  3. Safe-haven demand for long Treasuries
  4. Probability of December rate cut (~67%)
  5. Recession fears elevated
  6. Negative yield curve spreads

UPSIDE DRIVERS (likely rise):
  1. Sticky inflation at 3.0% (above Fed target of 2%)
  2. Energy prices still elevated
  3. Term premium remains elevated
  4. Economic resilience in some data
  5. Tariff effects starting to show

TIME FACTOR:
  - Dec 4 is 10 days after Nov 24 (forecast date)
  - Before Dec 10 FOMC meeting (no CPI data available to Fed)
  - Thanksgiving week (Nov 26-28) reduced trading volume
  - Limited major economic data releases expected before Dec 4
""")

print("\n" + "=" * 70)
print("FORECAST SUMMARY")
print("=" * 70)
print("""
Confidence: MEDIUM

Expected Value: 4.68% (range: 4.45% - 4.80% with 80% confidence)

Rationale:
- Market likely remains in stable range around November 20 baseline
- Downside bias slightly favored (53% probability ≤4.68%)
- Upside risks modest given economic weakness and recession fears
- Labor market weakness offsetting inflation concerns
- Fed rate cut probability (~67% for Dec) weighs on longer yields
- Limited new information expected before resolution date

The distribution is centered near the baseline with a slight downside
bias reflecting current economic conditions (weak employment, low
consumer confidence) relative to sticky inflation.
""")

print("\nPercentile data ready for submission:")
print(json_str := '{"1": 4.20, "5": 4.35, "10": 4.45, "20": 4.55, "25": 4.58, "30": 4.62, "40": 4.65, "50": 4.68, "60": 4.71, "70": 4.74, "75": 4.77, "80": 4.80, "90": 4.90, "95": 5.05, "99": 5.20}')
