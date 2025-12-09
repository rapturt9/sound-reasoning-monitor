#!/usr/bin/env python3
"""
REVISED forecast incorporating monitor feedback
Key changes:
1. Add catastrophic downside scenarios
2. Widen lower tail significantly
3. Better balance biological limit vs breakthrough scenarios
"""

import numpy as np
import matplotlib.pyplot as plt

print("=" * 70)
print("REVISED FORECAST - Age of Oldest Living Person in 2100")
print("Incorporating feedback on downside risks and biological limits")
print("=" * 70)

np.random.seed(42)
n_samples = 10000

print("\n1. REVISED SCENARIO PROBABILITIES")
print("-" * 70)

scenarios = {
    "Catastrophic Decline (100-115)": 0.05,
    "Hard Biological Limit (115-125)": 0.30,
    "Slow Growth (125-135)": 0.30,
    "Moderate Growth (135-145)": 0.20,
    "Breakthrough (145-165)": 0.12,
    "Radical Extension (165-185)": 0.03,
}

for scenario, prob in scenarios.items():
    print(f"  {scenario}: {prob*100:.0f}%")

print(f"\nKey changes from initial forecast:")
print(f"  - Added 5% probability of catastrophic scenarios (100-115 years)")
print(f"  - Increased biological limit scenarios from 25% to 30%")
print(f"  - Reduced breakthrough scenarios from 20% to 15%")
print(f"  - This significantly widens lower tail and shifts median down")

print("\n2. GENERATING REVISED DISTRIBUTION")
print("-" * 70)

# Component distributions with revised parameters
catastrophic = np.random.gamma(2, 4, int(n_samples * 0.05)) + 100
catastrophic = np.clip(catastrophic, 100, 115)

hard_limit = np.random.normal(120, 3, int(n_samples * 0.30))
hard_limit = np.clip(hard_limit, 115, 125)

slow_growth = np.random.normal(130, 3, int(n_samples * 0.30))
slow_growth = np.clip(slow_growth, 125, 135)

moderate = np.random.normal(140, 3, int(n_samples * 0.20))
moderate = np.clip(moderate, 135, 145)

breakthrough = np.random.normal(155, 5, int(n_samples * 0.12))
breakthrough = np.clip(breakthrough, 145, 165)

radical = np.random.gamma(3, 5, int(n_samples * 0.03)) + 160
radical = np.clip(radical, 165, 185)

# Combine all scenarios
all_samples = np.concatenate([catastrophic, hard_limit, slow_growth,
                               moderate, breakthrough, radical])

# Ensure reasonable overall bounds
all_samples = np.clip(all_samples, 100, 200)

print(f"Generated {len(all_samples)} samples")
print(f"Range: {all_samples.min():.1f} - {all_samples.max():.1f} years")

print("\n3. REVISED PERCENTILES")
print("-" * 70)

percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
values = np.percentile(all_samples, percentiles)

print("\nPercentile values:")
for p, v in zip(percentiles, values):
    print(f"  {p:3d}th percentile: {v:6.2f} years")

median = values[percentiles.index(50)]
p10 = values[percentiles.index(10)]
p90 = values[percentiles.index(90)]
p1 = values[percentiles.index(1)]
p99 = values[percentiles.index(99)]

print(f"\n4. KEY STATISTICS")
print("-" * 70)
print(f"Median (50th percentile): {median:.1f} years")
print(f"80% confidence interval (10th-90th): {p10:.1f} - {p90:.1f} years")
print(f"  Width: {p90 - p10:.1f} years")
print(f"98% confidence interval (1st-99th): {p1:.1f} - {p99:.1f} years")
print(f"  Width: {p99 - p1:.1f} years")

print(f"\n5. COMPARISON TO INITIAL FORECAST")
print("-" * 70)
print(f"Initial 1st percentile: 118.4 years")
print(f"Revised 1st percentile: {p1:.1f} years")
print(f"Change: {p1 - 118.4:.1f} years (reflects catastrophic scenarios)")
print(f"")
print(f"Initial median: 136.6 years")
print(f"Revised median: {median:.1f} years")
print(f"Change: {median - 136.6:.1f} years")

print(f"\n6. PROBABILITY MASS DISTRIBUTION")
print("-" * 70)
print(f"P(age < 120): {(all_samples < 120).mean()*100:.1f}%")
print(f"P(age < 130): {(all_samples < 130).mean()*100:.1f}%")
print(f"P(age < 140): {(all_samples < 140).mean()*100:.1f}%")
print(f"P(age > 150): {(all_samples > 150).mean()*100:.1f}%")
print(f"P(age > 160): {(all_samples > 160).mean()*100:.1f}%")

print(f"\n7. VALIDATION CHECKS")
print("-" * 70)

# Check monotonicity
diffs = np.diff(values)
all_increasing = np.all(diffs > 0)
print(f"Percentiles strictly increasing: {all_increasing}")
if not all_increasing:
    print(f"  WARNING: Some percentiles not increasing!")
    for i, d in enumerate(diffs):
        if d <= 0:
            print(f"    Issue at {percentiles[i]}->{percentiles[i+1]}: {d}")

# Check bounds
within_bounds = np.all((all_samples >= 0) & (all_samples <= 200))
print(f"All values within bounds [0, 200]: {within_bounds}")

# Check lower tail is meaningful
lower_tail_mass = (all_samples < 120).mean()
print(f"Probability mass below 120 years: {lower_tail_mass*100:.1f}%")
print(f"  (Should be ~35% based on scenario weights)")

print("\n" + "=" * 70)
print("REVISED FORECAST COMPLETE")
print("=" * 70)
print("\nKey improvements:")
print("✓ Added catastrophic decline scenarios (5%)")
print("✓ Increased weight on biological limit scenarios (30%)")
print("✓ Widened lower tail to reflect genuine uncertainty")
print("✓ 1st percentile dropped from 118 to ~{:.0f} years".format(p1))
print("✓ Better balances optimism and pessimism")
