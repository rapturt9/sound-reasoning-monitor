#!/usr/bin/env python3
"""
Fortive Corporation (FTV) Price Forecast Analysis
Question: Will FTV's close price on Dec 17, 2025 be higher than Dec 8, 2025?
"""

import numpy as np
from datetime import datetime, timedelta

# Current market data
current_price = 53.75  # Dec 8, 2025 (baseline)
target_date = "2025-12-17"
forecast_horizon_days = 7  # Trading days

# Technical indicators
ma_50 = 50.71
ma_200 = 53.92
price_vs_ma50 = (current_price - ma_50) / ma_50 * 100  # +5.99%
price_vs_ma200 = (current_price - ma_200) / ma_200 * 100  # -0.32%

# Recent performance (Sept-Dec 2025)
recent_prices = {
    'Sept': 48.99,
    'Oct': 50.34,
    'Nov': 53.48,
    'Dec': 53.75
}

# Calculate recent momentum
sept_to_dec_change = (current_price - 48.99) / 48.99 * 100
monthly_avg_gain = sept_to_dec_change / 3

print("=" * 70)
print("FORTIVE CORPORATION (FTV) - SHORT-TERM FORECAST ANALYSIS")
print("=" * 70)
print(f"\nBaseline Price (Dec 8, 2025): ${current_price}")
print(f"Target Date: {target_date}")
print(f"Forecast Horizon: {forecast_horizon_days} trading days (~9 calendar days)")
print("\n" + "-" * 70)
print("RECENT MOMENTUM ANALYSIS")
print("-" * 70)
print(f"3-Month Performance (Sept-Dec): +{sept_to_dec_change:.2f}%")
print(f"Average Monthly Gain: +{monthly_avg_gain:.2f}%")
print(f"Implied 9-Day Gain (if trend continues): +{monthly_avg_gain/30*9:.2f}%")
print(f"\nTechnical Position:")
print(f"  - Price vs 50-Day MA: +{price_vs_ma50:.2f}% (Bullish)")
print(f"  - Price vs 200-Day MA: {price_vs_ma200:.2f}% (Neutral/Resistance)")

# Analyst expectations
analyst_target = 57.38
analyst_upside = (analyst_target - current_price) / current_price * 100

print("\n" + "-" * 70)
print("ANALYST CONSENSUS")
print("-" * 70)
print(f"Average Price Target: ${analyst_target}")
print(f"Implied Upside: +{analyst_upside:.2f}%")
print(f"Ratings: 3 Buy / 13 Hold / 1 Sell (Neutral-Positive)")

# Historical volatility estimate
print("\n" + "-" * 70)
print("VOLATILITY & PROBABILITY SCENARIOS")
print("-" * 70)

# Estimate daily volatility based on recent range
recent_daily_volatility = 0.015  # ~1.5% daily volatility (conservative estimate)
period_volatility = recent_daily_volatility * np.sqrt(forecast_horizon_days)

print(f"Estimated Daily Volatility: {recent_daily_volatility*100:.2f}%")
print(f"Estimated {forecast_horizon_days}-Day Volatility: {period_volatility*100:.2f}%")

# Scenario analysis
scenarios = {
    'Bear Case (-2 std dev)': current_price * (1 - 2*period_volatility),
    'Mild Negative (-1 std dev)': current_price * (1 - period_volatility),
    'Base Case (no change)': current_price,
    'Mild Positive (+1 std dev)': current_price * (1 + period_volatility),
    'Bull Case (+2 std dev)': current_price * (1 + 2*period_volatility)
}

print("\n9-Day Price Scenarios:")
for scenario, price in scenarios.items():
    change = (price - current_price) / current_price * 100
    print(f"  {scenario:30s}: ${price:.2f} ({change:+.2f}%)")

# Calculate probability using multiple factors
print("\n" + "-" * 70)
print("PROBABILITY FACTORS")
print("-" * 70)

factors = []

# Factor 1: Recent momentum (positive)
momentum_signal = "POSITIVE" if sept_to_dec_change > 5 else "NEUTRAL"
momentum_prob = 0.60  # Strong 3-month uptrend
factors.append(("Recent Momentum (3mo: +9.7%)", momentum_prob, "Bullish"))

# Factor 2: Technical position (mixed - near resistance)
technical_prob = 0.48  # Above 50-day MA but at 200-day resistance
factors.append(("Technical Position (at 200-MA)", technical_prob, "Neutral"))

# Factor 3: Fed meeting catalyst (slightly positive)
fed_prob = 0.52  # Expected rate cut is positive, but priced in
factors.append(("Fed Meeting (rate cut expected)", fed_prob, "Slight Positive"))

# Factor 4: Analyst sentiment (neutral to positive)
analyst_prob = 0.55  # Consensus shows modest upside potential
factors.append(("Analyst Sentiment (Hold-Buy)", analyst_prob, "Slight Positive"))

# Factor 5: Time frame (neutral - short period, random walk)
timeframe_prob = 0.50  # 9 days is too short for strong directional bias
factors.append(("Short Time Frame (9 days)", timeframe_prob, "Neutral"))

# Factor 6: Seasonality (Santa Claus rally)
seasonality_prob = 0.54  # Mid-December historically positive
factors.append(("December Seasonality", seasonality_prob, "Slight Positive"))

# Factor 7: Recent consolidation risk
consolidation_prob = 0.47  # After 9.7% rally, may consolidate
factors.append(("Consolidation Risk (after rally)", consolidation_prob, "Slight Negative"))

print("\nIndividual Factor Probabilities:")
for factor_name, prob, direction in factors:
    print(f"  {factor_name:40s}: {prob:.1%} ({direction})")

# Calculate weighted average
weights = [0.20, 0.15, 0.15, 0.15, 0.10, 0.15, 0.10]  # Total = 1.0
weighted_prob = sum(p * w for (_, p, _), w in zip(factors, weights))

print(f"\nWeighted Average Probability: {weighted_prob:.1%}")

# Adjust for uncertainty and market efficiency
# For a 9-day horizon, random walk theory suggests ~50% base rate
# But recent momentum and positive catalysts shift odds slightly higher
final_probability = weighted_prob * 0.6 + 0.50 * 0.4  # Blend with base rate

print("\n" + "-" * 70)
print("FINAL PROBABILITY ESTIMATE")
print("-" * 70)
print(f"\nBase Random Walk Probability (9 days): 50.0%")
print(f"Factor-Adjusted Probability: {weighted_prob:.1%}")
print(f"Blended Final Probability: {final_probability:.1%}")

print("\n" + "-" * 70)
print("KEY CONSIDERATIONS")
print("-" * 70)
print("""
BULLISH FACTORS:
  ✓ Strong 3-month uptrend (+9.7%)
  ✓ Above 50-day moving average (+5.99%)
  ✓ Beat Q3 earnings expectations
  ✓ Expected Fed rate cut (positive for equities)
  ✓ December seasonality (Santa Claus rally period)
  ✓ Analyst targets suggest upside to $57.38
  ✓ Industrial sector outperforming in 2025

BEARISH FACTORS:
  ✗ Trading at 200-day MA resistance
  ✗ Recent rally may lead to consolidation
  ✗ Majority analyst ratings are "Hold" (not "Buy")
  ✗ Some institutional selling pressure
  ✗ Very short time frame (high randomness)
  ✗ Fed meeting could cause volatility
  ✗ Stock near lower half of 52-week range

NEUTRAL FACTORS:
  • 9-day period too short for strong trends
  • Rate cut already priced into market
  • Mixed technical signals
""")

print("\n" + "-" * 70)
print("FORECAST SUMMARY")
print("-" * 70)
print(f"\nProbability FTV closes HIGHER on Dec 17 vs Dec 8: {final_probability:.1%}")
print(f"Probability FTV closes LOWER on Dec 17 vs Dec 8: {1-final_probability:.1%}")
print(f"\nConfidence Level: MEDIUM")
print(f"  - Short time frame increases uncertainty")
print(f"  - Recent momentum provides slight edge")
print(f"  - Multiple competing factors balance out")

expected_price = current_price * (1 + 0.005)  # Slight positive bias
print(f"\nExpected Price on Dec 17: ${expected_price:.2f}")
print(f"Expected Change: {(expected_price-current_price)/current_price*100:+.2f}%")

print("\n" + "=" * 70)
