import json

# Revised percentile distribution with wider tails
# Based on feedback to account for tail risks better

percentiles_revised = {
    1: 2.52,   # Extreme compression - near historic low, very dovish Fed
    5: 2.60,   # Significant compression
    10: 2.65,  # Strong compression continues
    20: 2.71,  # Moderate compression
    25: 2.74,  # Slight compression
    30: 2.76,  # Slight compression
    40: 2.79,  # Minor compression
    50: 2.83,  # Base case - slight compression but slowing
    60: 2.87,  # Stabilization near current
    70: 2.92,  # Slight widening
    75: 2.96,  # Modest widening
    80: 3.00,  # Widening continues
    90: 3.08,  # More significant widening (Fed pause scenario)
    95: 3.20,  # Strong widening (risk-off event)
    99: 3.45,  # Extreme widening (major shock, credit stress, AI concerns)
}

print("Revised Percentile Distribution")
print("=" * 60)
for p, v in percentiles_revised.items():
    print(f"{p:2d}th percentile: {v:.2f}%")

# Validation
is_increasing = all(percentiles_revised[k1] < percentiles_revised[k2]
                   for k1, k2 in zip(sorted(percentiles_revised.keys())[:-1],
                                     sorted(percentiles_revised.keys())[1:]))
print(f"\nStrictly increasing: {is_increasing}")

# Check bounds
lower_bound = 2.2185
upper_bound = 5.09749
print(f"\nQuestion bounds: [{lower_bound:.5f}, {upper_bound:.5f}]")
print(f"All values within bounds: {all(lower_bound < v < upper_bound for v in percentiles_revised.values())}")

# Distribution statistics
p10 = percentiles_revised[10]
p90 = percentiles_revised[90]
spread_10_90 = p90 - p10
median = percentiles_revised[50]

print(f"\n10th-90th percentile spread: {spread_10_90:.2f}% ({(spread_10_90/median)*100:.1f}% of median)")
print(f"Interquartile range (25-75): {percentiles_revised[75] - percentiles_revised[25]:.2f}%")
print(f"Full range (1-99): {percentiles_revised[99] - percentiles_revised[1]:.2f}%")

print("\nKey Changes from Original:")
print(f"- 50th percentile: 2.82% -> 2.83% (slight adjustment to median)")
print(f"- 99th percentile: 3.18% -> 3.45% (wider upper tail for risk-off scenarios)")
print(f"- 1st percentile: 2.55% -> 2.52% (slight adjustment near historic low)")
print(f"- Full range: 0.63% -> 0.93% (+47% wider)")

print("\nRationale for Changes:")
print("1. Upper tail widened to account for:")
print("   - Private credit market stress ($3T industry with loosening standards)")
print("   - AI-related credit concerns (underperformance, CDS widening)")
print("   - Potential 'sell the news' on Fed cut")
print("   - Technical rebound from extreme tightness")
print("   - Geopolitical and systemic risks flagged by DBS, Goldman")
print("\n2. Lower tail slightly adjusted but constrained by:")
print("   - Historic low at 2.41% only 44 bps below current")
print("   - Limited room for compression in 8 trading days")
print("   - Psychological significance of all-time low level")

# Save
output = {
    "revised": True,
    "percentiles": {str(k): float(v) for k, v in percentiles_revised.items()},
    "reasoning": "Wider tails to account for tail risks. Upper tail expanded for credit stress, AI concerns, and technical rebound potential. Lower tail constrained by proximity to historic low."
}

with open('revised_forecast.json', 'w') as f:
    json.dump(output, f, indent=2)

print("\nRevised forecast saved.")
