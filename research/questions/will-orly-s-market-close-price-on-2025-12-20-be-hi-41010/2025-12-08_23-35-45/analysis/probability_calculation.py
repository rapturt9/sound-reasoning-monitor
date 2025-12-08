"""
ORLY Stock Price Forecast Analysis
Question: Will ORLY's close price on 2025-12-20 be higher than on 2025-12-09?

Time horizon: 11-12 trading days (Dec 9 to Dec 20)
"""

import numpy as np
from datetime import datetime, timedelta

# Current market data
current_price = 98.89  # Dec 5, 2025 close
recent_prices = {
    'Dec 2': 99.84,
    'Dec 3': 98.61,
    'Dec 4': 99.51,
    'Dec 5': 98.89
}

# Technical indicators
rsi = 31.7  # Oversold
daily_volatility = 0.025  # 2.5%
atr_pct = 0.019  # 1.9%
ma_50 = 99.76
ma_200 = 98.07
recent_high = 108.71  # Sep 29, 2025
recent_low = 78.30  # 52-week low

# Market statistics
positive_days_last_30 = 15
total_days_last_30 = 30
win_rate_recent = positive_days_last_30 / total_days_last_30
print(f"Recent win rate (last 30 days): {win_rate_recent:.2%}")

# Analyst consensus
analyst_target = 112.05
current_to_target_upside = (analyst_target - current_price) / current_price
print(f"Analyst target upside: {current_to_target_upside:.2%}")

# Time horizon analysis
trading_days = 9  # Approximate trading days between Dec 9 and Dec 20
calendar_days = 11  # Dec 9 to Dec 20

print(f"\nTime horizon: {trading_days} trading days, {calendar_days} calendar days")

# Scenario Analysis
print("\n" + "="*60)
print("SCENARIO ANALYSIS")
print("="*60)

# Scenario 1: Mean reversion from oversold
print("\nScenario 1: Mean Reversion Bounce (Most Likely)")
print("-" * 60)
oversold_bounce_target = ma_50  # Return to 50-day MA
expected_move_s1 = (oversold_bounce_target - current_price) / current_price
print(f"Target: ${oversold_bounce_target:.2f} (50-day MA)")
print(f"Expected move: {expected_move_s1:.2%}")
print(f"Probability: ~40-45%")
print("Rationale: RSI oversold (31.7), price near 200-day MA support")

# Scenario 2: Continued weakness
print("\nScenario 2: Continued Weakness")
print("-" * 60)
downside_target = 96.5  # Fibonacci support
expected_move_s2 = (downside_target - current_price) / current_price
print(f"Target: ~${downside_target:.2f} (Fib support)")
print(f"Expected move: {expected_move_s2:.2%}")
print(f"Probability: ~25-30%")
print("Rationale: Technical 'Strong Sell' signal, recent momentum negative")

# Scenario 3: Range-bound/flat
print("\nScenario 3: Range-bound (Neutral)")
print("-" * 60)
neutral_target = 99.0
expected_move_s3 = (neutral_target - current_price) / current_price
print(f"Target: ~${neutral_target:.2f}")
print(f"Expected move: {expected_move_s3:.2%}")
print(f"Probability: ~20-25%")
print("Rationale: Choppy action, holiday season low volume")

# Scenario 4: Strong rally
print("\nScenario 4: Strong Rally")
print("-" * 60)
rally_target = 102.0  # Above recent trading range
expected_move_s4 = (rally_target - current_price) / current_price
print(f"Target: ~${rally_target:.2f}")
print(f"Expected move: {expected_move_s4:.2%}")
print(f"Probability: ~10-15%")
print("Rationale: Fed rate cut catalyst, analyst upgrades, oversold bounce extends")

# Statistical approach
print("\n" + "="*60)
print("STATISTICAL PROBABILITY CALCULATION")
print("="*60)

# Method 1: Recent win rate adjusted
base_probability = win_rate_recent
print(f"\nBase probability (30-day win rate): {base_probability:.2%}")

# Adjustments
adjustments = {
    'Oversold RSI (bullish)': +0.08,
    'Near 200-day MA support (bullish)': +0.05,
    'Technical "Strong Sell" signal (bearish)': -0.06,
    'Recent downtrend (bearish)': -0.04,
    'Fed rate cut expected Dec 10 (bullish)': +0.05,
    'Analyst upgrades (bullish)': +0.04,
    'Low beta/low volatility (neutral to slight positive)': +0.02,
    'Holiday season (typically bullish but low volume)': +0.02,
}

print("\nAdjustments:")
adjusted_prob = base_probability
for factor, adjustment in adjustments.items():
    adjusted_prob += adjustment
    print(f"  {factor}: {adjustment:+.2%}")

print(f"\nAdjusted probability: {adjusted_prob:.2%}")

# Method 2: Volatility-based random walk
daily_vol = daily_volatility
expected_drift = 0.001  # Slight positive drift based on long-term trend
time_horizon_days = trading_days

# For a stock with drift, probability of positive return over T days:
# P(S_T > S_0) ≈ N((μ - 0.5*σ²)*T / (σ*sqrt(T)))
# Simplified: Use historical win rate with volatility adjustment

vol_adjusted_prob = 0.5 + (expected_drift * time_horizon_days) / (daily_vol * np.sqrt(time_horizon_days))
print(f"\nVolatility-based probability: {vol_adjusted_prob:.2%}")

# Method 3: Weighted scenario approach
scenario_probs = {
    'bounce': (0.425, 1),  # probability, outcome (1 = higher, 0 = lower/equal)
    'weakness': (0.275, 0),
    'neutral': (0.225, 0.5),  # Could go either way
    'rally': (0.125, 1),
}

weighted_prob = sum(prob * outcome for prob, outcome in scenario_probs.values())
print(f"Scenario-weighted probability: {weighted_prob:.2%}")

# Final synthesis
print("\n" + "="*60)
print("FINAL PROBABILITY ESTIMATE")
print("="*60)

# Weight the three methods
method_weights = {
    'adjusted': 0.4,
    'volatility': 0.2,
    'scenario': 0.4,
}

final_prob = (
    adjusted_prob * method_weights['adjusted'] +
    vol_adjusted_prob * method_weights['volatility'] +
    weighted_prob * method_weights['scenario']
)

print(f"\nMethod 1 (Adjusted historical): {adjusted_prob:.2%} (weight: {method_weights['adjusted']:.0%})")
print(f"Method 2 (Volatility-based): {vol_adjusted_prob:.2%} (weight: {method_weights['volatility']:.0%})")
print(f"Method 3 (Scenario-weighted): {weighted_prob:.2%} (weight: {method_weights['scenario']:.0%})")
print(f"\n{'*'*60}")
print(f"FINAL PROBABILITY: {final_prob:.2%}")
print(f"{'*'*60}")

# Confidence assessment
print("\n" + "="*60)
print("CONFIDENCE ASSESSMENT")
print("="*60)
print("\nFactors supporting MEDIUM confidence:")
print("✓ Clear technical setup (oversold bounce potential)")
print("✓ Recent fundamental strength (earnings beat, guidance raise)")
print("✓ Institutional support (85% ownership, recent buying)")
print("✓ Analyst consensus bullish ($112 target)")
print("✓ Low volatility stock = more predictable")
print("\nFactors limiting confidence:")
print("✗ Very short time horizon (9 trading days)")
print("✗ Holiday season = potential low volume/unpredictable moves")
print("✗ Conflicting technical signals (oversold but 'Strong Sell')")
print("✗ Recent momentum clearly negative")
print("✗ Fed meeting Dec 10 could create volatility")
print("\nOverall Confidence: MEDIUM")

# Key inflection points
print("\n" + "="*60)
print("KEY EVENTS & INFLECTION POINTS (Dec 9-20)")
print("="*60)
print("\nDec 10: Federal Reserve interest rate decision")
print("  - 86% probability of 0.25% cut priced in")
print("  - Could provide bullish catalyst if delivered")
print("\nDec 9-20: Holiday shopping season data")
print("  - Auto parts retail typically stable during holidays")
print("  - ORLY less affected by consumer discretionary trends")
print("\nTechnical levels to watch:")
print(f"  - Support: ${ma_200:.2f} (200-day MA), $96-97 (Fib)")
print(f"  - Resistance: ${ma_50:.2f} (50-day MA), $100-101")

print("\n" + "="*60)
print("FINAL RECOMMENDATION")
print("="*60)
print(f"\nProbability that Dec 20 close > Dec 9 close: {final_prob:.1%}")
print("Confidence level: MEDIUM")
print("\nKey reasoning:")
print("1. Oversold technical conditions favor near-term bounce")
print("2. Strong fundamentals and analyst support provide floor")
print("3. Fed rate cut on Dec 10 likely positive catalyst")
print("4. However, short time horizon and recent weakness create uncertainty")
print("5. Low volatility suggests modest moves in either direction")
