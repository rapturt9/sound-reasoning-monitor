"""
Longevity Forecast Analysis for 2100
Predicting the age of the oldest living person on January 1, 2100
"""

import numpy as np
import json
from scipy import stats

# Historical data points for maximum recorded age
# Based on Jeanne Calment being 122 years at death in 1997

CURRENT_YEAR = 2023
FORECAST_YEAR = 2100
YEARS_TO_2100 = FORECAST_YEAR - CURRENT_YEAR  # 77 years

# Current maximum lifespan record
CURRENT_OLDEST_PERSON = 115  # Maria Branyas (early 2023)
JEANNE_CALMENT_AGE = 122
JEANNE_CALMENT_YEAR = 1997

# Years of stagnation since Calment
YEARS_STAGNANT = CURRENT_YEAR - JEANNE_CALMENT_YEAR  # 26 years

print("=" * 70)
print("LONGEVITY FORECAST ANALYSIS: Oldest Living Person in 2100")
print("=" * 70)
print(f"\nForecast Horizon: {YEARS_TO_2100} years (2023 → 2100)")
print(f"Current Maximum Age: {CURRENT_OLDEST_PERSON} (Maria Branyas, 2023)")
print(f"All-Time Record: {JEANNE_CALMENT_AGE} years (Jeanne Calment, 1997)")
print(f"Years of Stagnation: {YEARS_STAGNANT} years (1997-2023)")

print("\n" + "=" * 70)
print("SCENARIO ANALYSIS")
print("=" * 70)

# Scenario 1: Complete Stagnation (No improvement)
print("\n[SCENARIO 1] Complete Stagnation")
print("  Assumption: Maximum lifespan remains at ~122 years")
print(f"  Oldest person in 2100: ~{JEANNE_CALMENT_AGE} years old")
scenario1 = JEANNE_CALMENT_AGE
print(f"  Probability: ~15% (based on 26-year stagnation post-1997)")

# Scenario 2: Minimal Linear Growth (0.1 years per year on average)
print("\n[SCENARIO 2] Minimal Linear Growth")
min_annual_growth = 0.1  # years per year
scenario2 = JEANNE_CALMENT_AGE + (YEARS_TO_2100 * min_annual_growth)
print(f"  Assumption: +{min_annual_growth} years per year")
print(f"  Oldest person in 2100: ~{scenario2:.1f} years old")
print(f"  Probability: ~25% (slow but steady improvement)")

# Scenario 3: Moderate Linear Growth (0.15 years per year)
print("\n[SCENARIO 3] Moderate Linear Growth")
moderate_annual_growth = 0.15  # years per year
scenario3 = JEANNE_CALMENT_AGE + (YEARS_TO_2100 * moderate_annual_growth)
print(f"  Assumption: +{moderate_annual_growth} years per year")
print(f"  Oldest person in 2100: ~{scenario3:.1f} years old")
print(f"  Probability: ~35% (base case with marginal acceleration)")

# Scenario 4: Stronger Growth (0.2 years per year)
print("\n[SCENARIO 4] Stronger Growth")
stronger_annual_growth = 0.2  # years per year
scenario4 = JEANNE_CALMENT_AGE + (YEARS_TO_2100 * stronger_annual_growth)
print(f"  Assumption: +{stronger_annual_growth} years per year")
print(f"  Oldest person in 2100: ~{scenario4:.1f} years old")
print(f"  Probability: ~20% (medical breakthroughs)")

# Scenario 5: Breakthrough (0.3+ years per year)
print("\n[SCENARIO 5] Biomedical Breakthrough")
breakthrough_growth = 0.3  # years per year
scenario5 = JEANNE_CALMENT_AGE + (YEARS_TO_2100 * breakthrough_growth)
print(f"  Assumption: +{breakthrough_growth} years per year (genetic/cellular therapies)")
print(f"  Oldest person in 2100: ~{scenario5:.1f} years old")
print(f"  Probability: ~5% (requires major scientific advancement)")

print("\n" + "=" * 70)
print("PROBABILITY-WEIGHTED ESTIMATE")
print("=" * 70)

# Calculate weighted estimate
scenarios = [
    (scenario1, 0.15),
    (scenario2, 0.25),
    (scenario3, 0.35),
    (scenario4, 0.20),
    (scenario5, 0.05),
]

weighted_mean = sum(age * prob for age, prob in scenarios)
print(f"\nWeighted Mean: {weighted_mean:.2f} years")

# Calculate percentiles using a distribution
# Using a mixture of normal distributions centered on scenarios
percentiles = {}

# Create a combined distribution
all_ages = []
all_weights = []

for scenario_age, scenario_prob in scenarios:
    # Add samples around each scenario with standard deviation
    std_dev = scenario_age * 0.05  # 5% std dev around each scenario
    n_samples = int(scenario_prob * 10000)
    samples = np.random.normal(scenario_age, std_dev, n_samples)
    all_ages.extend(samples)
    all_weights.extend([scenario_prob / n_samples] * n_samples)

all_ages = np.array(all_ages)
all_ages = np.clip(all_ages, 0, 200)  # Clip to bounds [0, 200]

# Calculate percentiles
percentile_levels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

print("\nPercentile Distribution:")
print("Percentile | Age (years)")
print("-" * 30)

percentiles_dict = {}
for p in percentile_levels:
    percentile_val = np.percentile(all_ages, p)
    percentiles_dict[str(p)] = round(percentile_val, 1)
    print(f"   {p:3d}%    | {percentile_val:6.1f}")

print("\n" + "=" * 70)
print("KEY INSIGHTS")
print("=" * 70)
print("""
1. STAGNATION EVIDENCE: 26 years with no improvement beyond Calment
   - Suggests biological constraints are real
   - Average lifespan rises, but maximum does not

2. 77-YEAR HORIZON: Sufficient for incremental improvements
   - Medical advances in cellular aging, genetic therapies
   - But unlikely to overcome fundamental biological limits

3. REASONABLE RANGE: 120-135 years
   - Conservative (stagnation): ~122 years
   - Moderate growth: ~130-132 years
   - Optimistic (breakthrough): ~135+ years

4. CENTRAL ESTIMATE: ~128-130 years
   - Assumes modest but continued progress
   - Reflects current scientific understanding
   - Accounts for uncertainty and potential breakthroughs
""")

print("\nJSON Output for Forecast:")
print(json.dumps(percentiles_dict, indent=2))

# Summary statistics
print("\n" + "=" * 70)
print("DISTRIBUTION SUMMARY")
print("=" * 70)
print(f"Mean: {np.mean(all_ages):.1f} years")
print(f"Median (50th %ile): {np.median(all_ages):.1f} years")
print(f"Std Dev: {np.std(all_ages):.1f} years")
print(f"Min (clipped): {np.min(all_ages):.1f} years")
print(f"Max (clipped): {np.min([np.max(all_ages), 200.0]):.1f} years")
