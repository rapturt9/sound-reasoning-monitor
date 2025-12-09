import numpy as np
import json
from scipy import stats

# Data as of November 24, 2025 (cutoff date)
# Last observed value: November 21, 2025 = 4.67%

# Key data points
latest_value = 4.67  # Nov 21
november_mean = 4.6886
november_min = 4.65
november_max = 4.73
daily_std = 0.0333

# Historical context
october_mean = 4.61
september_mean = 4.71
aug_sept_mean = (4.85 + 4.71) / 2  # 4.78

# Days until forecast
days_until_dec4 = 13

print("=" * 70)
print("FINAL 20-YEAR TREASURY YIELD FORECAST FOR DECEMBER 4, 2025")
print("=" * 70)

print(f"""
SITUATION AS OF NOVEMBER 24, 2025:
  Last observed value (Nov 21): {latest_value}%
  November 2025 trading range: {november_min}% - {november_max}%
  November mean: {november_mean:.4f}%
  Recent trend: Stable with slight downward bias
  Daily volatility: {daily_std:.4f}%

FORECAST APPROACH:
  1. Base case: Mean reversion toward ~4.67-4.68%
  2. Uncertainty: Account for 13 days of potential moves
  3. Distribution: Normal distribution centered on mean
  4. 95% confidence interval: ±2 sigma = ±0.08%
""")

# For 13 days forward with daily volatility of 0.033%:
# Expected range (95% conf): ±sqrt(13) * 0.033% = ±0.119%
forward_std = np.sqrt(days_until_dec4) * daily_std
confidence_95_range = 1.96 * forward_std

print(f"Projected uncertainty (95% CI): ±{confidence_95_range:.4f}%")
print(f"Reasonable range: {latest_value - confidence_95_range:.2f}% - {latest_value + confidence_95_range:.2f}%")

# Central estimate: Use November mean as anchor
central_estimate = november_mean
print(f"\nCentral estimate: {central_estimate:.4f}%")

# Create percentile distribution
# Using normal distribution centered on mean with calculated std dev
percentile_std = forward_std * 1.5  # Add some buffer for model uncertainty

percentiles_dict = {}
percentile_levels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

print("\n" + "=" * 70)
print("PERCENTILE FORECAST DISTRIBUTION")
print("=" * 70)

for p in percentile_levels:
    # Calculate z-score for this percentile
    z_score = stats.norm.ppf(p / 100.0)
    value = central_estimate + z_score * percentile_std
    percentiles_dict[str(p)] = value
    print(f"  {p:2d}th percentile: {value:.4f}%")

# Verify bounds
print("\n" + "=" * 70)
print("BOUNDS CHECK")
print("=" * 70)
print(f"Lower bound (1st %ile): {percentiles_dict['1']:.4f}% >= 3.77791? {percentiles_dict['1'] >= 3.77791}")
print(f"Upper bound (99th %ile): {percentiles_dict['99']:.4f}% <= 5.8075? {percentiles_dict['99'] <= 5.8075}")
print(f"Specified range: [3.77791, 5.8075]")
print(f"Our range: [{percentiles_dict['1']:.4f}, {percentiles_dict['99']:.4f}]")

# Confidence assessment
print("\n" + "=" * 70)
print("CONFIDENCE ASSESSMENT")
print("=" * 70)
print(f"""
The forecast is HIGH confidence because:
1. Treasury yields have been very stable in November 2025
2. Recent daily moves are small (max 0.07%, typical 0.03%)
3. No indication of major policy changes or market disruptions
4. Historical data shows mean reversion tendency
5. 13-day forecast window is relatively short
6. Most likely outcome is 4.65% - 4.70% range

RISK FACTORS (LOW probability):
- Unexpected inflation data
- Fed policy shift
- Market risk-off event
- Global economic shock
""")

# Summary statistics
prob_4_65_to_4_75 = stats.norm.cdf(4.75, central_estimate, percentile_std) - \
                     stats.norm.cdf(4.65, central_estimate, percentile_std)
print(f"\nProbability between 4.65% - 4.75%: {prob_4_65_to_4_75:.1%}")
print(f"Median (50th percentile): {percentiles_dict['50']:.4f}%")
print(f"Expected value: {central_estimate:.4f}%")

# Output for submission
print("\n" + "=" * 70)
print("FOR SUBMISSION")
print("=" * 70)
output = {
    "percentiles": {str(p): f"{percentiles_dict[str(p)]:.4f}" for p in percentile_levels},
    "central_estimate": f"{central_estimate:.4f}",
    "reasoning": "Treasury yields stable in Nov 2025 (4.65-4.73% range). Latest: 4.67%. Expect mean reversion toward 4.68% by Dec 4. Low daily volatility (~0.033%) supports tight distribution.",
    "confidence": "high"
}
print(json.dumps(output, indent=2))
