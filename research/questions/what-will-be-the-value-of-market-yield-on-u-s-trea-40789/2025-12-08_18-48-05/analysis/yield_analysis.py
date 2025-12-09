"""
20-Year Treasury Yield (DGS20) Forecasting Analysis
Target: December 4, 2025
Base: November 20, 2025 = 4.68%
Range: [3.77791, 5.8075]
"""

import json

# Key facts
base_value = 4.68  # Nov 20, 2025
target_date = "2025-12-04"
base_date = "2025-11-20"
days_forward = 10  # Calendar days from Nov 20 to Dec 4

# Historical range data
min_range = 3.77791
max_range = 5.8075
range_size = max_range - min_range

print(f"=" * 70)
print(f"20-Year Treasury Yield (DGS20) Forecast Analysis")
print(f"=" * 70)
print(f"\nBase Value (Nov 20, 2025): {base_value}%")
print(f"Target Date: {target_date} ({days_forward} days forward)")
print(f"Historical Range: [{min_range}, {max_range}]")
print(f"Range Size: {range_size:.4f} percentage points")
print(f"\nBase is {base_value - min_range:.4f} ({(base_value - min_range) / range_size * 100:.1f}%) above minimum")
print(f"Base is {max_range - base_value:.4f} ({(max_range - base_value) / range_size * 100:.1f}%) below maximum")

# Analysis of recent movements
print(f"\n" + "=" * 70)
print(f"RECENT YIELD MOVEMENTS")
print(f"=" * 70)

movements = {
    "Oct 17, 2025": 4.02,  # 10-year (proxy for longer yields were higher)
    "Oct 22, 2025": 4.506,  # 20-year auction
    "Oct 27, 2025": 4.625,  # Estimated from auction trends
    "Nov 13, 2025": 4.68,   # 30-year reference
    "Nov 20, 2025": 4.68,   # Most recent 20-year
}

for date, yield_val in movements.items():
    print(f"{date}: {yield_val}%")

# Simple volatility assessment
recent_yields_nov = [4.506, 4.625, 4.68, 4.68]
mean_recent = sum(recent_yields_nov) / len(recent_yields_nov)
variance = sum((x - mean_recent) ** 2 for x in recent_yields_nov) / len(recent_yields_nov)
volatility = variance ** 0.5

print(f"\nRecent yields std dev: {volatility:.4f}%")
print(f"Recent mean: {mean_recent:.4f}%")

# Probability distribution construction
print(f"\n" + "=" * 70)
print(f"PROBABILITY DISTRIBUTION CONSTRUCTION")
print(f"=" * 70)

# Scenario analysis
print("\nScenarios:")
print("1. STABLE (most likely, ~65%): 4.60-4.75% range")
print("   - No major catalyst changes")
print("   - Range-bound trading continues")
print("   - Fed uncertainty persists")
print("")
print("2. MODEST DECLINE (~25%): 4.50-4.65% range")
print("   - Risk-off sentiment leads to flight-to-safety")
print("   - Labor market deterioration feared")
print("   - Fed signals more cuts coming")
print("")
print("3. MODEST INCREASE (~10%): 4.75-4.90% range")
print("   - Inflation concerns resurface")
print("   - Treasury issuance pressure intensifies")
print("   - Fed signals caution on cuts")

# Expected value calculation
central_estimate = 4.65  # Slightly below current due to cautious Fed + weak labor market

print(f"\nCentral Estimate: {central_estimate}%")
print(f"Distribution: Roughly symmetric around {central_estimate}%")

# Building percentile distribution
# Using normal-like distribution centered around 4.65
# with tail risks on both sides

percentiles = {
    "1": 4.10,      # 1st percentile (99% confident above this)
    "5": 4.25,      # 5th percentile
    "10": 4.35,     # 10th percentile
    "20": 4.45,     # 20th percentile
    "25": 4.50,     # 25th percentile
    "30": 4.55,     # 30th percentile
    "40": 4.60,     # 40th percentile
    "50": 4.65,     # 50th percentile (median/central)
    "60": 4.70,     # 60th percentile
    "70": 4.75,     # 70th percentile
    "75": 4.80,     # 75th percentile
    "80": 4.85,     # 80th percentile
    "90": 4.95,     # 90th percentile
    "95": 5.10,     # 95th percentile
    "99": 5.40,     # 99th percentile (99% confident below this)
}

print(f"\n" + "=" * 70)
print(f"PERCENTILE DISTRIBUTION")
print(f"=" * 70)

for p, val in percentiles.items():
    print(f"{p:>3}th percentile: {val:.2f}%")

# Verify distribution properties
sorted_values = [percentiles[str(p)] for p in [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]]
p10_p90_spread = percentiles["90"] - percentiles["10"]
print(f"\n10th-90th percentile spread: {p10_p90_spread:.2f}% ({p10_p90_spread/range_size*100:.1f}% of total range)")

# Sanity checks
print(f"\n" + "=" * 70)
print(f"SANITY CHECKS")
print(f"=" * 70)

for p, val in percentiles.items():
    if val < min_range:
        print(f"⚠️  WARNING: {p}th percentile ({val}%) is BELOW minimum bound ({min_range})")
    if val > max_range:
        print(f"⚠️  WARNING: {p}th percentile ({val}%) is ABOVE maximum bound ({max_range})")

# Check if strictly increasing
percentile_keys = ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]
values_list = [percentiles[p] for p in percentile_keys]
is_increasing = all(values_list[i] < values_list[i+1] for i in range(len(values_list)-1))
print(f"\nPercentiles strictly increasing: {is_increasing}")

if is_increasing:
    print("✓ Distribution is valid")
else:
    print("✗ Distribution INVALID - not strictly increasing")

# Output as JSON
output_json = {
    "central_estimate": central_estimate,
    "base_value": base_value,
    "days_forward": days_forward,
    "target_date": target_date,
    "percentiles": percentiles,
    "confidence": "medium",
    "reasoning": (
        "Central estimate of 4.65% reflects modest decline from Nov 20 value of 4.68%. "
        "This is based on: (1) Cautious Fed positioning with uncertain December decision, "
        "(2) Weak labor market suggesting potential for further easing, (3) 10-day horizon "
        "is too short for major directional moves, (4) General market range-bound trading. "
        "Distribution reflects uncertainty around Fed decision and labor market trajectory."
    )
}

print(f"\n" + "=" * 70)
print(f"OUTPUT SUMMARY")
print(f"=" * 70)
print(json.dumps(output_json, indent=2))

# Save output
with open('yield_distribution.json', 'w') as f:
    json.dump(output_json, f, indent=2)

print(f"\nDistribution saved to: yield_distribution.json")
