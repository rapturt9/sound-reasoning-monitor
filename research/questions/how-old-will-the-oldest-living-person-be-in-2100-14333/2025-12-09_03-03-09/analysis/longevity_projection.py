#!/usr/bin/env python3
"""
Analysis of maximum human lifespan projections for year 2100
Forecasting as of January 26, 2023
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

# Historical data points
print("=" * 60)
print("MAXIMUM HUMAN LIFESPAN PROJECTION FOR 2100")
print("Forecast date: January 26, 2023")
print("=" * 60)

# Key historical maximum ages
historical_max_ages = {
    1997: 122.4,  # Jeanne Calment
    2023: 115.0,  # Maria Branyas (current oldest living)
}

print("\n1. HISTORICAL CONTEXT")
print("-" * 60)
print(f"Current record holder: Jeanne Calment (122.4 years, died 1997)")
print(f"Current oldest living: Maria Branyas (115 years as of Jan 2023)")
print(f"Years since record was set: 26 years")
print(f"Typical supercentenarian age range: 110-120 years")

# Time horizon
years_to_2100 = 2100 - 2023
print(f"\nTime horizon: {years_to_2100} years")

# Historical trend analysis
# Maximum verified age has grown slowly:
# ~1900: ~110 years (estimated)
# 1997: 122.4 years
# Growth: ~12 years over ~97 years = ~0.124 years per year

historical_growth_rate = 12.4 / 97  # years per year
print(f"\n2. HISTORICAL GROWTH RATE")
print("-" * 60)
print(f"Estimated growth rate (1900-1997): {historical_growth_rate:.4f} years/year")
print(f"That's about {historical_growth_rate * 10:.2f} years per decade")

# Projection scenarios
print(f"\n3. PROJECTION SCENARIOS FOR 2100")
print("-" * 60)

# Scenario 1: Continuation of historical trend
scenario_1 = 122.4 + (years_to_2100 * historical_growth_rate)
print(f"\nScenario 1 - Historical Trend Continues:")
print(f"  {scenario_1:.1f} years old")
print(f"  (122.4 + {years_to_2100} * {historical_growth_rate:.4f})")

# Scenario 2: Slower growth (biological limit hypothesis)
# Assume diminishing returns, only 50% of historical rate
slower_growth_rate = historical_growth_rate * 0.5
scenario_2 = 122.4 + (years_to_2100 * slower_growth_rate)
print(f"\nScenario 2 - Slower Growth (50% of historical):")
print(f"  {scenario_2:.1f} years old")

# Scenario 3: Hard biological limit plateau
# Assume we're near the limit, only modest gains
scenario_3 = 122.4 + 5  # Only 5 more years over 77 years
print(f"\nScenario 3 - Biological Limit Plateau:")
print(f"  {scenario_3:.1f} years old")

# Scenario 4: Breakthrough in anti-aging
# Assume significant progress around 2050-2070
# This could add 20-40 years beyond natural limits
breakthrough_bonus = 30  # median of 20-40
scenario_4 = 122.4 + (years_to_2100 * historical_growth_rate) + breakthrough_bonus
print(f"\nScenario 4 - Anti-Aging Breakthrough:")
print(f"  {scenario_4:.1f} years old")
print(f"  (Historical trend + breakthrough bonus)")

# Scenario 5: Radical life extension
# Major technological transformation
scenario_5 = 180
print(f"\nScenario 5 - Radical Life Extension:")
print(f"  {scenario_5:.1f} years old")
print(f"  (Speculative upper bound)")

# Statistical considerations
print(f"\n4. STATISTICAL CONSIDERATIONS")
print("-" * 60)

# Current sample size
print("Supercentenarian statistics:")
print("  - Very few people reach 115+ years")
print("  - Perhaps 100-200 verified supercentenarians ever")
print("  - Jeanne Calment is a significant outlier")
print("  - Sample size will increase dramatically by 2100")

# Population effect
print("\nPopulation growth effect:")
print("  - More people alive = more potential supercentenarians")
print("  - Better record keeping = better verification")
print("  - This alone could push maximum age higher")

# Uncertainty factors
print(f"\n5. KEY UNCERTAINTIES")
print("-" * 60)
print("Major factors affecting forecast:")
print("  1. Whether biological limits exist (~115-125 years)")
print("  2. Success/timing of anti-aging research")
print("  3. Global catastrophic risks (pandemics, climate, war)")
print("  4. Healthcare accessibility improvements")
print("  5. Sample size effects (more people = higher maximum)")

# Probability weighting
print(f"\n6. SCENARIO PROBABILITY WEIGHTING")
print("-" * 60)

scenarios = {
    "Biological Plateau (120-130)": 0.25,
    "Slow Growth (130-140)": 0.30,
    "Historical Trend (135-145)": 0.25,
    "Moderate Breakthrough (145-160)": 0.15,
    "Radical Extension (160-180+)": 0.05,
}

for scenario, prob in scenarios.items():
    print(f"  {scenario}: {prob*100:.0f}%")

# Calculate weighted percentiles
print(f"\n7. FORECAST DISTRIBUTION")
print("-" * 60)

# Create distribution components
np.random.seed(42)
n_samples = 10000

# Component distributions
plateau = np.random.normal(125, 4, int(n_samples * 0.25))
slow_growth = np.random.normal(135, 4, int(n_samples * 0.30))
historical = np.random.normal(140, 4, int(n_samples * 0.25))
moderate = np.random.normal(152, 6, int(n_samples * 0.15))
radical = np.random.gamma(4, 5, int(n_samples * 0.05)) + 150  # Skewed right

# Combine
all_samples = np.concatenate([plateau, slow_growth, historical, moderate, radical])
all_samples = np.clip(all_samples, 110, 200)  # Reasonable bounds

# Calculate percentiles
percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
values = np.percentile(all_samples, percentiles)

print("\nPercentile values:")
for p, v in zip(percentiles, values):
    print(f"  {p:3d}th percentile: {v:6.2f} years")

print(f"\nMedian (50th percentile): {values[percentiles.index(50)]:.1f} years")
print(f"Interquartile range (25-75): {values[percentiles.index(25)]:.1f} - {values[percentiles.index(75)]:.1f} years")
print(f"80% confidence interval (10-90): {values[percentiles.index(10)]:.1f} - {values[percentiles.index(90)]:.1f} years")

# Create visualization
plt.figure(figsize=(12, 8))

# Histogram
plt.subplot(2, 1, 1)
plt.hist(all_samples, bins=50, density=True, alpha=0.7, edgecolor='black')
plt.axvline(values[percentiles.index(50)], color='red', linestyle='--', linewidth=2, label=f'Median: {values[percentiles.index(50)]:.1f}')
plt.axvline(values[percentiles.index(25)], color='orange', linestyle='--', linewidth=1, label=f'25th: {values[percentiles.index(25)]:.1f}')
plt.axvline(values[percentiles.index(75)], color='orange', linestyle='--', linewidth=1, label=f'75th: {values[percentiles.index(75)]:.1f}')
plt.xlabel('Age (years)')
plt.ylabel('Probability Density')
plt.title('Forecast Distribution: Age of Oldest Living Person in 2100')
plt.legend()
plt.grid(True, alpha=0.3)

# CDF
plt.subplot(2, 1, 2)
sorted_samples = np.sort(all_samples)
cdf = np.arange(1, len(sorted_samples) + 1) / len(sorted_samples)
plt.plot(sorted_samples, cdf, linewidth=2)
plt.axhline(0.5, color='red', linestyle='--', alpha=0.5, label='Median')
plt.axhline(0.25, color='orange', linestyle='--', alpha=0.5, label='Q1')
plt.axhline(0.75, color='orange', linestyle='--', alpha=0.5, label='Q3')
plt.xlabel('Age (years)')
plt.ylabel('Cumulative Probability')
plt.title('Cumulative Distribution Function')
plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/how-old-will-the-oldest-living-person-be-in-2100-14333/2025-12-09_03-03-09/analysis/longevity_forecast.png', dpi=300, bbox_inches='tight')
print(f"\n8. VISUALIZATION")
print("-" * 60)
print("Chart saved to: analysis/longevity_forecast.png")

print("\n" + "=" * 60)
print("ANALYSIS COMPLETE")
print("=" * 60)
