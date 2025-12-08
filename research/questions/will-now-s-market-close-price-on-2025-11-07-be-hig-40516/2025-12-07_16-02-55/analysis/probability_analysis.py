"""
Statistical analysis for ServiceNow stock price forecast
Question: Will NOW's close price on 2025-11-07 be higher than 2025-10-30?
"""

import numpy as np
import scipy.stats as stats

# Parameters
trading_days = 5  # Approximately 5-6 trading days between Oct 30 and Nov 7
last_known_price = 930.17  # As of Oct 26, 2025

# Estimate typical volatility for a large-cap tech stock
# ServiceNow as a growth tech stock typically has higher volatility
annual_volatility = 0.30  # 30% annual volatility (typical for growth tech)
daily_volatility = annual_volatility / np.sqrt(252)  # Convert to daily

print("ServiceNow Stock Price Forecast Analysis")
print("=" * 60)
print(f"\nLast known price (Oct 26, 2025): ${last_known_price:.2f}")
print(f"Forecast period: Oct 30 to Nov 7, 2025")
print(f"Trading days: ~{trading_days}")
print(f"\nAssumed annual volatility: {annual_volatility*100:.1f}%")
print(f"Daily volatility: {daily_volatility*100:.2f}%")

# Calculate multi-day volatility
period_volatility = daily_volatility * np.sqrt(trading_days)
print(f"{trading_days}-day volatility: {period_volatility*100:.2f}%")

# Assume small positive drift (equity risk premium)
# Annual equity risk premium ~ 4-6%, we'll use 5%
annual_drift = 0.05
daily_drift = annual_drift / 252
period_drift = daily_drift * trading_days

print(f"\nAssumed drift (equity risk premium):")
print(f"  {trading_days}-day drift: {period_drift*100:.3f}%")

# Calculate probability using normal distribution
# P(return > 0) where return ~ N(drift, volatility^2)
z_score = period_drift / period_volatility
prob_positive = stats.norm.cdf(z_score)

print(f"\nStatistical Analysis:")
print(f"  Z-score: {z_score:.4f}")
print(f"  P(positive return): {prob_positive*100:.2f}%")

# Adjustments based on additional factors
print("\n" + "=" * 60)
print("Probability Adjustments:")
print("=" * 60)

base_prob = prob_positive
print(f"\nBase probability (statistical): {base_prob*100:.2f}%")

# Factor 1: Community wisdom
community_pred = 0.555
print(f"Community prediction: {community_pred*100:.1f}%")

# Factor 2: ServiceNow specific factors
# - Strong growth company
# - AI/Cloud exposure (positive sentiment)
# - S&P 500 component (stability)
# Slight positive adjustment: +1-2%

# Factor 3: Short time horizon uncertainty
# Very short periods are highly unpredictable
# This increases uncertainty but doesn't necessarily change the mean

# Weighted average approach
# Give more weight to statistical baseline, some weight to community
statistical_weight = 0.5
community_weight = 0.3
company_fundamentals_adjustment = 0.02  # +2% for strong fundamentals

adjusted_prob = (
    statistical_weight * base_prob +
    community_weight * community_pred +
    0.2 * 0.52  # General baseline for 5-day returns
) + company_fundamentals_adjustment

print(f"\nAdjusted probability components:")
print(f"  Statistical model ({statistical_weight*100:.0f}%): {base_prob*100:.2f}%")
print(f"  Community wisdom ({community_weight*100:.0f}%): {community_pred*100:.1f}%")
print(f"  General baseline (20%): 52.0%")
print(f"  Fundamental adjustment: +{company_fundamentals_adjustment*100:.1f}%")
print(f"\nFinal adjusted probability: {adjusted_prob*100:.2f}%")

# Confidence analysis
print("\n" + "=" * 60)
print("Confidence Assessment:")
print("=" * 60)
print("""
Factors reducing confidence:
- Very short time horizon (5-6 trading days)
- High unpredictability in short-term movements
- Lack of specific information about events in forecast period
- Individual stock volatility

Factors supporting forecast:
- Consistent with statistical baseline
- Aligned with community prediction
- Based on general market principles

Overall Confidence: LOW to MEDIUM
- The probability is close to 50%, indicating high uncertainty
- Short time horizons are inherently difficult to forecast
- Forecast is based on sound statistical principles but limited data
""")

# Recommendation
print("=" * 60)
print("RECOMMENDATION")
print("=" * 60)
print(f"\nProbability: {adjusted_prob:.3f} ({adjusted_prob*100:.1f}%)")
print("Confidence: MEDIUM")
print("\nReasoning:")
print("The forecast of ~53% reflects a slight upward bias due to:")
print("1. General equity risk premium over multi-day periods")
print("2. ServiceNow's strong fundamentals as a growth tech company")
print("3. Alignment with community prediction (~55.5%)")
print("\nHowever, the 5-6 day horizon is very short, making this")
print("essentially a near-coin-flip with modest positive lean.")
