import numpy as np
from scipy import stats

print("=" * 70)
print("REVISED FORECAST ANALYSIS")
print("=" * 70)

current = 3.94
print(f"\nCurrent yield: {current:.2f}%")
print(f"Forecast horizon: 6 trading days")

print("\n" + "=" * 70)
print("REVISED REASONING")
print("=" * 70)

print("""
Key revision: Better incorporate the Fed cut impact

CONFLICTING FORCES:
1. DOWNWARD (Fed cut): -5 to -10 bps expected impact
2. UPWARD (hawkish guidance, supply): +5 to +10 bps
3. NET EFFECT: Likely to trade near current levels

The recent surge to 3.94% already prices in some hawkish expectations.
The Fed cut should provide temporary relief, but hawkish guidance on 2026
will limit the decline.

REVISED CENTRAL ESTIMATE: 3.93%
- Slightly below current (modest pullback after Fed cut)
- Reflects that upward momentum may pause
- Acknowledges Fed cut impact while maintaining supply concerns
""")

# Revised forecast parameters
median = 3.93  # Closer to current, slight pullback expected
std_dev = 0.08  # Keep similar uncertainty

print("\n" + "=" * 70)
print("REVISED FORECAST DISTRIBUTION")
print("=" * 70)

print(f"\nMedian: {median:.2f}%")
print(f"Standard deviation: {std_dev:.2f}%")
print(f"Current level: {current:.2f}%")
print(f"Implied change: {(median - current):.2f}%")

percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

print("\nPercentile values:")
forecast = {}
for p in percentiles:
    value = stats.norm.ppf(p/100, loc=median, scale=std_dev)
    forecast[p] = value
    print(f"  {p:2d}th: {value:.3f}%")

print("\n" + "=" * 70)
print("KEY RANGES")
print("=" * 70)
print(f"10th-90th percentile: {forecast[10]:.2f}% - {forecast[90]:.2f}% ({forecast[90]-forecast[10]:.2f} bps)")
print(f"25th-75th percentile: {forecast[25]:.2f}% - {forecast[75]:.2f}% ({forecast[75]-forecast[25]:.2f} bps)")

print("\n" + "=" * 70)
print("SCENARIO PROBABILITIES")
print("=" * 70)

# Calculate probability of various outcomes
prob_above_400 = 1 - stats.norm.cdf(4.00, loc=median, scale=std_dev)
prob_below_385 = stats.norm.cdf(3.85, loc=median, scale=std_dev)
prob_range_390_395 = stats.norm.cdf(3.95, loc=median, scale=std_dev) - stats.norm.cdf(3.90, loc=median, scale=std_dev)

print(f"\nP(yield > 4.00%): {prob_above_400:.1%}")
print(f"P(yield < 3.85%): {prob_below_385:.1%}")
print(f"P(3.90% < yield < 3.95%): {prob_range_390_395:.1%}")

print("\n" + "=" * 70)
print("COMPARISON TO PREVIOUS FORECAST")
print("=" * 70)

prev_median = 3.95
print(f"Previous median: {prev_median:.2f}%")
print(f"Revised median: {median:.2f}%")
print(f"Change: {(median - prev_median):.2f}%")
print(f"\nReason for revision: Better incorporation of Fed cut impact")
print(f"and recognition that current level may already reflect hawkish expectations")
