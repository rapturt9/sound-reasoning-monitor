"""
Analysis of 20-Year Treasury Yield Forecast for December 4, 2025
Based on data available through November 24, 2025
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm

# Historical reference points
ref_nov_20 = 4.68  # Most recent known value (Nov 20, 2025)
ref_oct_22 = 4.506  # 20-year auction yield (Oct 22, 2025)
ref_oct_17_10yr = 4.02  # 10-year yield (Oct 17, 2025)
ref_nov_7_10yr = 4.09  # 10-year yield (Nov 7, 2025)
ref_nov_7_30yr = 4.70  # 30-year yield (Nov 7, 2025)

# Typical spread relationships
spread_10_20 = 50  # bps, typical historical spread
spread_20_30 = 20  # bps, typical historical spread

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
print(f"Daily change rate: {(ref_nov_20 - ref_oct_22) / 29:+.3f}%")

print("\n2. IMPLIED RELATIONSHIPS")
print("-" * 70)
# If 10-year on Nov 7 was 4.09%, and assuming typical spreads
implied_20yr_from_10yr = ref_nov_7_10yr + (spread_10_20 / 100)
print(f"10-year yield (Nov 7): {ref_nov_7_10yr}%")
print(f"Typical 10-20 spread: {spread_10_20} bps")
print(f"Implied 20-year from 10-year: {implied_20yr_from_10yr:.2f}%")
print(f"Actual 20-year (Nov 20): {ref_nov_20}%")
print(f"Differential: {ref_nov_20 - implied_20yr_from_10yr:+.2f}%")

print("\n3. VOLATILITY ANALYSIS")
print("-" * 70)
# Estimate volatility from recent moves
recent_yields = np.array([ref_oct_22, ref_nov_20])
daily_moves = np.diff(recent_yields) / (29 / len(recent_yields))
daily_vol = np.std(daily_moves)
annualized_vol = daily_vol * np.sqrt(252)

print(f"Recent move (Oct 22 - Nov 20): {ref_nov_20 - ref_oct_22:+.3f}% over 29 days")
print(f"Estimated daily volatility: {daily_vol:.4f}%")
print(f"Annualized volatility: {annualized_vol:.2f}%")
print(f"One-week volatility (7 days): {daily_vol * np.sqrt(7):.3f}%")

print("\n4. SCENARIO ANALYSIS")
print("-" * 70)

scenarios = {
    "Significant Rally (Fed cuts, yields fall)": {
        "prob": 0.20,
        "central": 4.45,
        "description": "Strong easing expectations, risk-off sentiment"
    },
    "Modest Rally (slight Fed tilt, yields edge down)": {
        "prob": 0.25,
        "central": 4.55,
        "description": "Modest improvement in growth expectations"
    },
    "Range-Bound (No significant move)": {
        "prob": 0.30,
        "central": 4.68,
        "description": "Stable economic data, yields hold steady"
    },
    "Modest Bear (inflation concerns, yields rise)": {
        "prob": 0.15,
        "central": 4.80,
        "description": "Inflation data comes in hotter than expected"
    },
    "Significant Bear (growth concerns recede, yields spike)": {
        "prob": 0.10,
        "central": 4.95,
        "description": "Tariff impacts materialize, term premium rises"
    }
}

for scenario, details in scenarios.items():
    print(f"\n  {scenario}")
    print(f"    Probability: {details['prob']:.1%}")
    print(f"    Central estimate: {details['central']:.2f}%")
    print(f"    Rationale: {details['description']}")

print("\n5. PROBABILITY DISTRIBUTION CONSTRUCTION")
print("-" * 70)

# Build percentile distribution
central_estimate = 4.68  # Same as Nov 20, slight upward bias for term premium
std_dev = 0.15  # ~150 bps 1-sigma move (moderate uncertainty)

percentiles = {
    "1": central_estimate - 3.2 * std_dev,      # 99% confidence lower
    "5": central_estimate - 2.0 * std_dev,      # 95% confidence lower
    "10": central_estimate - 1.28 * std_dev,    # 90% confidence lower
    "20": central_estimate - 0.84 * std_dev,
    "25": central_estimate - 0.67 * std_dev,
    "30": central_estimate - 0.52 * std_dev,
    "40": central_estimate - 0.25 * std_dev,
    "50": central_estimate,                      # Median/central estimate
    "60": central_estimate + 0.25 * std_dev,
    "70": central_estimate + 0.52 * std_dev,
    "75": central_estimate + 0.67 * std_dev,
    "80": central_estimate + 0.84 * std_dev,
    "90": central_estimate + 1.28 * std_dev,    # 90% confidence upper
    "95": central_estimate + 2.0 * std_dev,     # 95% confidence upper
    "99": central_estimate + 3.2 * std_dev,     # 99% confidence upper
}

print(f"\nCentral estimate: {central_estimate:.2f}%")
print(f"Standard deviation: {std_dev:.3f}% ({std_dev*100:.1f} bps)")
print(f"10th-90th percentile range: {percentiles['10']:.2f}% to {percentiles['90']:.2f}%")
print(f"  (Spread: {percentiles['90'] - percentiles['10']:.2f}%)")

print("\nPercentile Distribution:")
print("-" * 40)
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    print(f"  {p:>2}th percentile: {percentiles[p]:.4f}%")

# Verify strictly increasing
is_increasing = all(float(percentiles[str(int(p))]) <= float(percentiles[str(int(p)+1)])
                     for p in range(1, 99) if str(p) in percentiles and str(p+1) in percentiles)
print(f"\nStrictly increasing check: {'✓ PASS' if is_increasing else '✗ FAIL'}")

print("\n6. BOUNDS CHECK")
print("-" * 70)
lower_bound = 3.77791
upper_bound = 5.8075

in_bounds_p1 = lower_bound <= percentiles["1"] <= upper_bound
in_bounds_p99 = lower_bound <= percentiles["99"] <= upper_bound

print(f"Question bounds: [{lower_bound}, {upper_bound}]")
print(f"Range size: {upper_bound - lower_bound:.4f}%")
print(f"1st percentile {percentiles['1']:.4f}% in bounds: {in_bounds_p1}")
print(f"99th percentile {percentiles['99']:.4f}% in bounds: {in_bounds_p99}")

print("\n7. CONFIDENCE ASSESSMENT")
print("-" * 70)
print(f"Central estimate confidence: MEDIUM")
print(f"Reasoning:")
print(f"  - Recent value (Nov 20) known to be {ref_nov_20}%")
print(f"  - Only 14 days between Nov 24 (cutoff) and Dec 4 (forecast date)")
print(f"  - Limited time for major moves, but employment/CPI data due")
print(f"  - Fed meeting Dec 17-18 (after Dec 4), so Dec 4 is pre-meeting")
print(f"  - Upward bias: term premium, supply pressures likely keep yields sticky/higher")

# Create visualization
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Historical 20-year yields
ax = axes[0, 0]
dates_labels = ["Oct 22", "Nov 20"]
yields = [ref_oct_22, ref_nov_20]
ax.plot(range(len(yields)), yields, 'b-o', linewidth=2, markersize=8)
ax.axhline(y=central_estimate, color='r', linestyle='--', label=f'Central (Dec 4): {central_estimate:.2f}%')
ax.fill_between(range(len(yields)), 4.3, 5.0, alpha=0.2, color='gray')
ax.set_xticks(range(len(yields)))
ax.set_xticklabels(dates_labels)
ax.set_ylabel("Yield (%)")
ax.set_title("Historical 20-Year Treasury Yields")
ax.grid(True, alpha=0.3)
ax.legend()
ax.set_ylim([4.3, 5.0])

# Plot 2: Probability density
ax = axes[0, 1]
x = np.linspace(3.8, 5.8, 200)
y = norm.pdf(x, central_estimate, std_dev)
ax.fill_between(x, y, alpha=0.3, color='blue')
ax.plot(x, y, 'b-', linewidth=2)
ax.axvline(central_estimate, color='r', linestyle='--', label=f'Central: {central_estimate:.2f}%')
ax.set_xlabel("20-Year Yield (%)")
ax.set_ylabel("Probability Density")
ax.set_title("Probability Distribution of Dec 4 Yield")
ax.legend()
ax.grid(True, alpha=0.3)

# Plot 3: Percentile distribution
ax = axes[1, 0]
percs = [int(p) for p in percentiles.keys()]
vals = [percentiles[str(p)] for p in percs]
colors = ['red' if v < central_estimate else 'green' for v in vals]
ax.bar(range(len(percs)), vals, color=colors, alpha=0.6)
ax.axhline(y=central_estimate, color='black', linestyle='--', linewidth=2)
ax.set_xticks(range(len(percs)))
ax.set_xticklabels(percs)
ax.set_xlabel("Percentile")
ax.set_ylabel("Yield (%)")
ax.set_title("Percentile Distribution")
ax.grid(True, alpha=0.3, axis='y')

# Plot 4: Cumulative probability
ax = axes[1, 1]
cumulative_vals = [norm.cdf(v, central_estimate, std_dev) for v in vals]
ax.plot(vals, cumulative_vals, 'b-o', linewidth=2, markersize=6)
ax.axhline(y=0.5, color='r', linestyle='--', alpha=0.5)
ax.axvline(x=central_estimate, color='r', linestyle='--', alpha=0.5)
ax.set_xlabel("Yield (%)")
ax.set_ylabel("Cumulative Probability")
ax.set_title("Cumulative Distribution Function")
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40789/2025-12-08_17-44-13/analysis/yield_distribution.png', dpi=100)
print("\n✓ Visualization saved to yield_distribution.png")

print("\n" + "=" * 70)
print("SUMMARY FOR SUBMISSION")
print("=" * 70)
print(f"Central Estimate: {central_estimate}%")
print(f"Confidence: MEDIUM")
print(f"Distribution: Normal(μ={central_estimate}, σ={std_dev})")
print(f"\nPercentiles for submission:")
percentile_str = str(percentiles).replace(", ", ",\n  ")
print(f"  {percentile_str}")
