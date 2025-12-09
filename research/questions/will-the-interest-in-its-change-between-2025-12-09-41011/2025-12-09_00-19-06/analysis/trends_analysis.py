"""
Analysis of Google Trends behavior for common function words
Focus: Probability of change >3 points over 11-day period
"""

import numpy as np
from scipy import stats

# Key assumptions based on research:
# 1. "its" is a generic function word with low, flat interest
# 2. Current value (Dec 6): 79 out of 100
# 3. No seasonal December pattern
# 4. Short timeframe: 11 days
# 5. Need change >3 to register as increase/decrease

def analyze_trend_stability():
    """
    Analyze expected stability of Google Trends for generic terms
    """

    print("=" * 70)
    print("GOOGLE TRENDS STABILITY ANALYSIS FOR 'ITS'")
    print("=" * 70)

    # Current baseline
    current_value = 79
    print(f"\nCurrent value (Dec 6, 2025): {current_value}")
    print(f"Comparison dates: Dec 9 vs Dec 20 (11 days apart)")
    print(f"Change threshold: ±3 points")

    # Key considerations
    print("\n" + "-" * 70)
    print("KEY CHARACTERISTICS OF 'ITS' AS A SEARCH TERM:")
    print("-" * 70)
    print("✓ Generic function word (possessive pronoun)")
    print("✓ Very low, flat interest pattern historically")
    print("✓ No seasonal December peaks")
    print("✓ Not trending or newsworthy")
    print("✓ High day-to-day stability expected")

    # Statistical reasoning
    print("\n" + "-" * 70)
    print("STATISTICAL REASONING:")
    print("-" * 70)

    # For stable, low-interest terms, we expect:
    # - Mean change close to 0
    # - Standard deviation relatively small
    # - Most changes within ±2-3 points

    # Conservative estimates for daily volatility
    # Generic terms typically show very low volatility
    estimated_daily_std = 2.0  # Conservative estimate

    # For 11-day comparison, accumulated uncertainty
    # Using sqrt(n) scaling for random walk
    days_between = 11
    estimated_period_std = estimated_daily_std * np.sqrt(days_between / 7)

    print(f"Estimated daily standard deviation: {estimated_daily_std:.2f}")
    print(f"Estimated 11-day period std dev: {estimated_period_std:.2f}")

    # Calculate probabilities
    print("\n" + "-" * 70)
    print("PROBABILITY CALCULATIONS:")
    print("-" * 70)

    # Assume normal distribution centered at 0 (no change expected)
    mean_change = 0
    std_change = estimated_period_std

    # P(increase > 3)
    p_increase = 1 - stats.norm.cdf(3, mean_change, std_change)

    # P(decrease < -3)
    p_decrease = stats.norm.cdf(-3, mean_change, std_change)

    # P(no change) = P(-3 <= change <= 3)
    p_no_change = stats.norm.cdf(3, mean_change, std_change) - stats.norm.cdf(-3, mean_change, std_change)

    print(f"P(Increase > 3): {p_increase:.4f} ({p_increase*100:.2f}%)")
    print(f"P(Decrease < -3): {p_decrease:.4f} ({p_decrease*100:.2f}%)")
    print(f"P(No Change ±3): {p_no_change:.4f} ({p_no_change*100:.2f}%)")
    print(f"Total probability: {p_increase + p_decrease + p_no_change:.4f}")

    # Sensitivity analysis with different volatility assumptions
    print("\n" + "-" * 70)
    print("SENSITIVITY ANALYSIS (varying volatility assumptions):")
    print("-" * 70)

    scenarios = [
        ("Very Low Volatility", 1.5),
        ("Low Volatility", 2.0),
        ("Moderate Volatility", 3.0),
        ("Higher Volatility", 4.0)
    ]

    results = []
    for scenario_name, daily_std in scenarios:
        period_std = daily_std * np.sqrt(days_between / 7)
        p_inc = 1 - stats.norm.cdf(3, 0, period_std)
        p_dec = stats.norm.cdf(-3, 0, period_std)
        p_stable = 1 - p_inc - p_dec

        results.append({
            'scenario': scenario_name,
            'daily_std': daily_std,
            'period_std': period_std,
            'p_increase': p_inc,
            'p_decrease': p_dec,
            'p_stable': p_stable
        })

        print(f"\n{scenario_name} (daily σ={daily_std}):")
        print(f"  11-day σ: {period_std:.2f}")
        print(f"  P(Increase): {p_inc*100:.2f}%")
        print(f"  P(Decrease): {p_dec*100:.2f}%")
        print(f"  P(Stable): {p_stable*100:.2f}%")

    # Additional factors
    print("\n" + "-" * 70)
    print("ADDITIONAL CONSIDERATIONS:")
    print("-" * 70)
    print("1. Google Trends rescaling:")
    print("   - Values are relative to peak in timeframe")
    print("   - Fixed date range in URL should minimize rescaling")
    print("   - But still possible with new data")
    print("\n2. Time of week effects:")
    print("   - Dec 9 is Monday, Dec 20 is Friday")
    print("   - Generic terms usually show minimal weekday effects")
    print("\n3. Holiday season:")
    print("   - Mid-December, approaching Christmas")
    print("   - No evidence 'its' correlates with holiday search patterns")
    print("\n4. Current value (79):")
    print("   - Relatively high for this term (vs. historical baseline)")
    print("   - Could indicate slight regression to mean")
    print("   - But still within normal range")

    # Recommended probabilities
    print("\n" + "=" * 70)
    print("RECOMMENDED PROBABILITY DISTRIBUTION:")
    print("=" * 70)

    # Based on analysis, expect high stability
    # Using moderate-low volatility assumption
    # Accounting for slight uncertainty and weekend effects

    rec_p_stable = 0.70  # High probability of stability
    rec_p_increase = 0.15  # Some chance of increase
    rec_p_decrease = 0.15  # Some chance of decrease

    print(f"\nP(Doesn't change): {rec_p_stable:.3f} ({rec_p_stable*100:.1f}%)")
    print(f"P(Increases):      {rec_p_increase:.3f} ({rec_p_increase*100:.1f}%)")
    print(f"P(Decreases):      {rec_p_decrease:.3f} ({rec_p_decrease*100:.1f}%)")
    print(f"Total:             {rec_p_stable + rec_p_increase + rec_p_decrease:.3f}")

    print("\n" + "-" * 70)
    print("RATIONALE:")
    print("-" * 70)
    print("✓ Generic function words show high stability")
    print("✓ No catalysts for significant change identified")
    print("✓ Short 11-day timeframe limits drift")
    print("✓ Symmetric increase/decrease due to no directional bias")
    print("✓ ±3 threshold is relatively narrow for 11-day period")

    return {
        'stable': rec_p_stable,
        'increase': rec_p_increase,
        'decrease': rec_p_decrease
    }

if __name__ == "__main__":
    probs = analyze_trend_stability()

    print("\n" + "=" * 70)
    print("FINAL RECOMMENDATION")
    print("=" * 70)
    print(f"\nSubmit probabilities:")
    print(f"  Increases:      {probs['increase']:.3f}")
    print(f"  Doesn't change: {probs['stable']:.3f}")
    print(f"  Decreases:      {probs['decrease']:.3f}")
    print("\nConfidence: MEDIUM")
    print("Reasoning: Generic term with historically flat, stable pattern")
