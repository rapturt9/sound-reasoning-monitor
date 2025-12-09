"""
Analysis of 20-Year Treasury Yield Forecast for December 4, 2025
Based on data available through November 24, 2025
"""

# Historical reference points
ref_nov_20 = 4.68  # Most recent known value (Nov 20, 2025)
ref_oct_22 = 4.506  # 20-year auction yield (Oct 22, 2025)

print("=" * 70)
print("20-Year Treasury Yield Analysis for December 4, 2025")
print("Backtesting as of November 24, 2025")
print("=" * 70)

print("\n1. HISTORICAL CONTEXT")
print("-" * 70)
print(f"Most recent 20-year yield (Nov 20, 2025): {ref_nov_20}%")
print(f"20-year auction yield (Oct 22, 2025): {ref_oct_22}%")
print(f"Change from Oct 22 to Nov 20: {ref_nov_20 - ref_oct_22:+.3f}%")
print(f"Days elapsed: 29 days")
print(f"Daily change: {(ref_nov_20 - ref_oct_22) / 29:+.4f}% per day")

print("\n2. FORECAST PARAMETERS")
print("-" * 70)

# Build percentile distribution
central_estimate = 4.68  # Same as Nov 20, with slight upward bias
std_dev = 0.15  # 150 bps standard deviation (moderate uncertainty)

print(f"Central estimate: {central_estimate}%")
print(f"Standard deviation: {std_dev}% ({std_dev*100:.0f} bps)")
print(f"Rationale:")
print(f"  - Most recent value is known (Nov 20)")
print(f"  - Only 14 days to forecast date (Dec 4)")
print(f"  - Limited time for large moves")
print(f"  - Economic data TBD in this window (CPI, employment)")
print(f"  - Slight upward bias due to term premium and supply pressures")

print("\n3. PERCENTILE DISTRIBUTION")
print("-" * 70)

# Build percentile distribution using normal distribution approximation
percentiles = {
    "1": central_estimate + (-3.09 * std_dev),   # z-score for 1%
    "5": central_estimate + (-1.645 * std_dev),  # z-score for 5%
    "10": central_estimate + (-1.282 * std_dev), # z-score for 10%
    "20": central_estimate + (-0.842 * std_dev),
    "25": central_estimate + (-0.674 * std_dev),
    "30": central_estimate + (-0.524 * std_dev),
    "40": central_estimate + (-0.253 * std_dev),
    "50": central_estimate + (0.0 * std_dev),     # Median
    "60": central_estimate + (0.253 * std_dev),
    "70": central_estimate + (0.524 * std_dev),
    "75": central_estimate + (0.674 * std_dev),
    "80": central_estimate + (0.842 * std_dev),
    "90": central_estimate + (1.282 * std_dev),  # z-score for 90%
    "95": central_estimate + (1.645 * std_dev),  # z-score for 95%
    "99": central_estimate + (3.09 * std_dev),   # z-score for 99%
}

print("\nPercentile values:")
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles[p]
    print(f"  {p:>2}th percentile: {val:.4f}%")

print("\n4. DISTRIBUTION CHECKS")
print("-" * 70)

# Check if strictly increasing
prev_p = None
is_increasing = True
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles[p]
    if prev_p is not None and val <= prev_p:
        is_increasing = False
        print(f"  ERROR: {p}th ({val:.4f}) not greater than previous ({prev_p:.4f})")
    prev_p = val

print(f"Strictly increasing: {'✓ PASS' if is_increasing else '✗ FAIL'}")

# Check bounds
lower_bound = 3.77791
upper_bound = 5.8075
print(f"\nBounds check:")
print(f"  Question bounds: [{lower_bound:.5f}, {upper_bound:.5f}]")
print(f"  Range size: {upper_bound - lower_bound:.4f}%")
print(f"  Our 1st percentile: {percentiles['1']:.4f}% (in bounds: {lower_bound <= percentiles['1'] <= upper_bound})")
print(f"  Our 99th percentile: {percentiles['99']:.4f}% (in bounds: {lower_bound <= percentiles['99'] <= upper_bound})")

# Summary statistics
p10 = percentiles["10"]
p90 = percentiles["90"]
spread_10_90 = p90 - p10
print(f"\n10th-90th spread: {spread_10_90:.4f}% ({spread_10_90*100:.0f} bps)")
print(f"This represents ~68% of probability mass (1 sigma range)")

print("\n5. SCENARIO ANALYSIS")
print("-" * 70)

scenarios = [
    ("Major Fed Pivot + Deflation Fears", 0.10, 4.35),
    ("Modest Risk-Off, Yields Fall", 0.15, 4.50),
    ("Stable/Hold - Most Likely", 0.50, 4.68),
    ("Inflation Concerns Rise", 0.15, 4.85),
    ("Major Inflation Shock", 0.10, 5.05),
]

total_prob = 0
for scenario, prob, value in scenarios:
    total_prob += prob
    print(f"\n  {scenario}")
    print(f"    Probability: {prob:.0%}")
    print(f"    Yield: {value:.2f}%")

print(f"\n  Total probability: {total_prob:.0%}")

print("\n6. CONFIDENCE LEVEL")
print("-" * 70)
print("MEDIUM Confidence")
print("Reasons:")
print("  + Recent data point known (Nov 20: 4.68%)")
print("  + Short time horizon (only 14 days)")
print("  - New economic data will likely arrive (CPI, employment)")
print("  - Fed communication could shift expectations")
print("  - Yield curve dynamics still evolving")

print("\n7. KEY ASSUMPTIONS")
print("-" * 70)
print("  • No major geopolitical shocks")
print("  • Economic data releases between Nov 24-Dec 4 are not extreme")
print("  • Fed maintains cautious stance (no emergency actions)")
print("  • Term premium remains elevated (supports longer yields)")
print("  • Treasury supply absorbs normally")

print("\n" + "=" * 70)
print("READY FOR SUBMISSION")
print("=" * 70)
print("\nPercentile Distribution (JSON format):")
percentiles_json = ", ".join([f'"{p}": {percentiles[p]:.4f}' for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]])
print("{")
print("  " + percentiles_json)
print("}")

print(f"\nCentral Estimate: {central_estimate}%")
print(f"Confidence: medium")
print(f"Reasoning: Recent 20-year yield was 4.68% on Nov 20. Given only 14 days to forecast date and sticky inflation, expect yields to remain in the 4.5%-4.8% range with slight upward bias from term premium.")
