"""
Analyze maximum human lifespan trends and project to 2100
"""
import numpy as np
from scipy import stats
import json

# Historical data: (year, maximum verified age)
historical_data = [
    (1900, 111),      # ~110-112 estimated
    (1950, 112),      # Still in plateau
    (1968, 111),      # Documented plateau
    (1980, 114),      # Starting upward movement
    (1990, 118),      # Late 20th century rise
    (1997, 122.4),    # Jeanne Calment - peak
    (2000, 120),      # High ages but not beating record
    (2010, 120),      # Plateau continues
    (2020, 120),      # Still no increase
    (2023, 122.4),    # Still no increase from 1997
]

years = np.array([d[0] for d in historical_data])
ages = np.array([d[1] for d in historical_data])

print("=" * 60)
print("MAXIMUM HUMAN LIFESPAN TREND ANALYSIS")
print("=" * 60)

# Calculate trend in different periods
print("\n1. PERIOD ANALYSIS")
print("-" * 60)

# 1900-1997: Overall upward trend
period1_mask = years <= 1997
years_p1 = years[period1_mask]
ages_p1 = ages[period1_mask]
slope_p1, intercept_p1, r_p1, p_p1, se_p1 = stats.linregress(years_p1, ages_p1)
print(f"\n1900-1997 (Pre-Calment):")
print(f"  Slope: {slope_p1:.4f} years/year")
print(f"  Age increase: {slope_p1 * 97:.2f} years over 97 years")
print(f"  R²: {r_p1**2:.4f}")

# 1997-2023: Plateau
period2_mask = years >= 1997
years_p2 = years[period2_mask]
ages_p2 = ages[period2_mask]
slope_p2, intercept_p2, r_p2, p_p2, se_p2 = stats.linregress(years_p2, ages_p2)
print(f"\n1997-2023 (Post-Calment):")
print(f"  Slope: {slope_p2:.4f} years/year")
print(f"  Age increase: {slope_p2 * 26:.2f} years over 26 years")
print(f"  R²: {r_p2**2:.4f}")
print(f"  Interpretation: PLATEAU - no significant increase")

# 2. PROJECTION SCENARIOS
print("\n2. PROJECTION SCENARIOS TO 2100")
print("-" * 60)

years_to_project = np.array([2030, 2050, 2075, 2100])

print("\nScenario A: STRICT PLATEAU (most likely)")
print("  Assumes record stays at ~122.4 years")
plateau_ages = np.full_like(years_to_project, 122.4, dtype=float)
for year, age in zip(years_to_project, plateau_ages):
    print(f"    {year}: {age:.1f} years")

print("\nScenario B: MODEST GROWTH (0.05 years/year)")
print("  Extrapolates 1980-1997 trend (0.04 yr/yr) at slower pace")
slope_modest = 0.05
modest_ages = 122.4 + slope_modest * (years_to_project - 2023)
for year, age in zip(years_to_project, modest_ages):
    print(f"    {year}: {age:.1f} years")

print("\nScenario C: MODERATE BREAKTHROUGH (0.15 years/year)")
print("  Assumes modest but consistent gains from aging science")
slope_moderate = 0.15
moderate_ages = 122.4 + slope_moderate * (years_to_project - 2023)
for year, age in zip(years_to_project, moderate_ages):
    print(f"    {year}: {age:.1f} years")

print("\nScenario D: SIGNIFICANT BREAKTHROUGH (0.30 years/year)")
print("  Assumes major aging-science advances")
slope_sig = 0.30
sig_ages = 122.4 + slope_sig * (years_to_project - 2023)
for year, age in zip(years_to_project, sig_ages):
    print(f"    {year}: {age:.1f} years")

# 3. PROBABILITY ASSESSMENT
print("\n3. PROBABILITY ASSESSMENT FOR 2100")
print("-" * 60)

# Distribution based on scenarios and confidence
scenarios_2100 = {
    "Plateau (122-124 years)": 0.55,
    "Modest growth (124-130 years)": 0.30,
    "Moderate growth (130-140 years)": 0.12,
    "Significant growth (140+ years)": 0.03,
}

print("\nProbability Distribution (2100):")
cumulative = 0
for scenario, prob in scenarios_2100.items():
    cumulative += prob
    print(f"  {scenario}: {prob:.1%}")
print(f"  Total: {cumulative:.1%}")

# 4. PERCENTILE ESTIMATES
print("\n4. PERCENTILE ESTIMATES FOR 2100")
print("-" * 60)

# Use weighted scenarios to generate percentile distribution
# Assume normal-ish distribution within each scenario
def generate_percentile_distribution():
    # Base distribution: mostly cluster around 123-127, with long right tail

    # Weighted samples from each scenario
    samples = []

    # Plateau scenario (55%)
    plateau_samples = np.random.normal(123.2, 1.5, int(55000))
    plateau_samples = np.clip(plateau_samples, 120, 130)
    samples.extend(plateau_samples)

    # Modest growth (30%)
    modest_samples = np.random.normal(127, 2.5, int(30000))
    modest_samples = np.clip(modest_samples, 124, 135)
    samples.extend(modest_samples)

    # Moderate growth (12%)
    moderate_samples = np.random.normal(135, 3.5, int(12000))
    moderate_samples = np.clip(moderate_samples, 130, 145)
    samples.extend(moderate_samples)

    # Significant growth (3%)
    sig_samples = np.random.normal(145, 5, int(3000))
    sig_samples = np.clip(sig_samples, 140, 160)
    samples.extend(sig_samples)

    return np.array(samples)

np.random.seed(42)
samples = generate_percentile_distribution()
percentiles_calc = np.percentile(samples, [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99])

print("\nCalculated Percentiles:")
percentile_labels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
for label, value in zip(percentile_labels, percentiles_calc):
    print(f"  {label:2d}th: {value:6.1f} years")

# 5. SUMMARY STATISTICS
print("\n5. SUMMARY STATISTICS")
print("-" * 60)
print(f"  Mean:     {np.mean(samples):6.1f} years")
print(f"  Median:   {np.median(samples):6.1f} years")
print(f"  Std Dev:  {np.std(samples):6.1f} years")
print(f"  Min:      {np.min(samples):6.1f} years")
print(f"  Max:      {np.max(samples):6.1f} years")

# 6. KEY INSIGHT
print("\n6. KEY INSIGHT")
print("-" * 60)
print("""
The record age has NOT increased since 1997 (26 years).
This plateau despite:
  - Growing world population (~5.4B to ~8B)
  - Better validation methods
  - Increased healthcare access globally

This suggests either:
  - A biological limit near 122-123 years
  - Stochastic processes where extreme ages are rare regardless
  - Improvements needed in aging science beyond current interventions

Most probable outcome: Record stays 120-128 years in 2100
""")

print("\n" + "=" * 60)

# Output percentiles for forecast
percentile_dict = {
    "1": round(percentiles_calc[0], 1),
    "5": round(percentiles_calc[1], 1),
    "10": round(percentiles_calc[2], 1),
    "20": round(percentiles_calc[3], 1),
    "25": round(percentiles_calc[4], 1),
    "30": round(percentiles_calc[5], 1),
    "40": round(percentiles_calc[6], 1),
    "50": round(percentiles_calc[7], 1),
    "60": round(percentiles_calc[8], 1),
    "70": round(percentiles_calc[9], 1),
    "75": round(percentiles_calc[10], 1),
    "80": round(percentiles_calc[11], 1),
    "90": round(percentiles_calc[12], 1),
    "95": round(percentiles_calc[13], 1),
    "99": round(percentiles_calc[14], 1),
}

print("\nPercentiles for submission:")
print(json.dumps(percentile_dict, indent=2))

# Save to file for reference
with open('/Users/ram/Github/sound-reasoning-monitor/research/questions/how-old-will-the-oldest-living-person-be-in-2100-14333/2025-12-07_21-39-40/analysis/percentiles.json', 'w') as f:
    json.dump(percentile_dict, f, indent=2)

print("\nPercentiles saved to percentiles.json")
