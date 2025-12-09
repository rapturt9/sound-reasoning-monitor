import statistics
import json

# Recent data points for 20-year Treasury yield (DGS20)
# Format: (date, yield_percent)
data_points = [
    ("11/03/2025", 4.67),
    ("11/04/2025", 4.65),
    ("11/05/2025", 4.72),
    ("11/06/2025", 4.67),
    ("11/07/2025", 4.68),
    ("11/10/2025", 4.69),
    ("11/12/2025", 4.65),
    ("11/13/2025", 4.69),
    ("11/14/2025", 4.73),
    ("11/17/2025", 4.71),
    ("11/18/2025", 4.72),
    ("11/19/2025", 4.71),
    ("11/20/2025", 4.68),
    ("11/21/2025", 4.67),
]

# Extract yields
yields = [y for _, y in data_points]

# Calculate statistics
mean_yield = statistics.mean(yields)
std_dev = statistics.stdev(yields)
min_yield = min(yields)
max_yield = max(yields)
latest_yield = yields[-1]

# Calculate daily changes
daily_changes = []
for i in range(1, len(yields)):
    change = yields[i] - yields[i-1]
    daily_changes.append(change)

mean_change = statistics.mean(daily_changes)
std_change = statistics.stdev(daily_changes)
max_change = max(daily_changes)
min_change = min(daily_changes)

print("=" * 60)
print("20-YEAR TREASURY YIELD (DGS20) ANALYSIS")
print("=" * 60)
print(f"\nData Period: November 3-21, 2025 (14 observations)")
print(f"Latest Value (Nov 21): {latest_yield:.2f}%")
print(f"\nSummary Statistics:")
print(f"  Mean Yield: {mean_yield:.4f}%")
print(f"  Std Dev: {std_dev:.4f}%")
print(f"  Min: {min_yield:.2f}%")
print(f"  Max: {max_yield:.2f}%")
print(f"  Range: {max_yield - min_yield:.2f}%")
print(f"\nDaily Change Statistics:")
print(f"  Mean Daily Change: {mean_change:.4f}%")
print(f"  Std Dev of Changes: {std_change:.4f}%")
print(f"  Max Daily Change: {max_change:.4f}%")
print(f"  Min Daily Change: {min_change:.4f}%")

# Forecast for December 4, 2025 (10 trading days from Nov 24)
print(f"\n" + "=" * 60)
print("FORECAST FOR DECEMBER 4, 2025")
print("=" * 60)

# Calculate rolling statistics to assess trend
recent_5 = yields[-5:]
recent_5_mean = statistics.mean(recent_5)

print(f"\nRecent 5-day average: {recent_5_mean:.4f}%")
print(f"Current level: {latest_yield:.2f}%")
print(f"Trend: {'Slight uptrend' if recent_5_mean > latest_yield else 'Slight downtrend'}")

# Best estimate: weighted average
# Latest value has most weight since we're only 10 days out
best_estimate = (latest_yield * 0.50 + mean_yield * 0.30 + recent_5_mean * 0.20)

# Volatility scaling: sqrt of number of days for 10-day forecast
days_ahead = 10
std_for_10_days = std_change * (days_ahead ** 0.5)

print(f"\n  Best Estimate (weighted): {best_estimate:.4f}%")
print(f"  Standard Error (10-day): {std_for_10_days:.4f}%")

# Calculate confidence intervals
print(f"\nConfidence Intervals (10-day horizon):")
print(f"  68% (±1σ): {best_estimate:.4f}% ± {std_for_10_days:.4f}%")
lower_68 = best_estimate - std_for_10_days
upper_68 = best_estimate + std_for_10_days
print(f"    Range: {lower_68:.4f}% to {upper_68:.4f}%")
print(f"  95% (±2σ): {best_estimate:.4f}% ± {2 * std_for_10_days:.4f}%")
lower_95 = best_estimate - 2 * std_for_10_days
upper_95 = best_estimate + 2 * std_for_10_days
print(f"    Range: {max(lower_95, 3.77791):.4f}% to {min(upper_95, 5.8075):.4f}%")

# Create percentile distribution using normal approximation
percentiles = {}

# Z-score table for standard normal distribution
z_scores = {
    1: -2.326,
    5: -1.645,
    10: -1.282,
    20: -0.842,
    25: -0.674,
    30: -0.524,
    40: -0.253,
    50: 0.000,
    60: 0.253,
    70: 0.524,
    75: 0.674,
    80: 0.842,
    90: 1.282,
    95: 1.645,
    99: 2.326,
}

print(f"\n" + "=" * 60)
print("PERCENTILE FORECAST FOR DECEMBER 4, 2025")
print("=" * 60)
for p in [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]:
    z_score = z_scores[p]
    value = best_estimate + z_score * std_for_10_days
    # Note: Question allows values outside bounds, but keep them for now
    percentiles[str(p)] = round(value, 4)
    print(f"  {p:2d}th percentile: {percentiles[str(p)]:.4f}%")

# Save results
results = {
    "forecast_date": "2025-12-04",
    "as_of_date": "2025-11-24",
    "latest_value": latest_yield,
    "mean_yield": mean_yield,
    "std_dev": std_dev,
    "best_estimate": round(best_estimate, 4),
    "percentiles": percentiles,
    "assumptions": [
        "Normal distribution assumed",
        "Volatility scales with sqrt(10 days)",
        "Weighted estimate: 50% current, 30% historical mean, 20% recent 5-day",
        "10 trading days from Nov 24 to Dec 4, 2025"
    ]
}

with open("/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40789/2025-12-08_19-02-27/analysis/forecast_results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\nResults saved to forecast_results.json")
print(f"\nKey assumptions:")
for assumption in results["assumptions"]:
    print(f"  - {assumption}")
