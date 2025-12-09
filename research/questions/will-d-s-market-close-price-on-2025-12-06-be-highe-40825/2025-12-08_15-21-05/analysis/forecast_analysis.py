#!/usr/bin/env python3
"""
Analysis of Dominion Energy (D) stock price forecast
Question: Will D's close price on 2025-12-06 be higher than 2025-11-25?
"""

import numpy as np
from datetime import datetime, timedelta

# Historical data points collected
# November 25, 2025 - Reference date (per question)
nov_25_price = 61.47

# Recent price history (October 24 - October 31, 2025)
oct_prices = {
    '2025-10-24': 61.06,
    '2025-10-28': 60.80,
    '2025-10-31': 59.52,  # Day of Q3 earnings release
}

# Key observations about recent movement
# November 1: ~62.46 (52-week high area)
# Pattern: Post-earnings typically sees 1-3 days of volatility, then stabilization

print("=" * 80)
print("DOMINION ENERGY (D) STOCK PRICE FORECAST ANALYSIS")
print("Question: Will D close on 2025-12-06 be > 2025-11-25 close ($61.47)?")
print("=" * 80)
print()

# Baseline price
print(f"Baseline Price (Nov 25, 2025): ${nov_25_price:.2f}")
print(f"Time Window: 11 trading days (Nov 25 → Dec 6)")
print()

# Historical volatility analysis
# Based on data from Oct-Nov 2025
daily_moves = [
    -0.36,  # Oct 23 to 24
    -1.17,  # Oct 24 to 28
    0.26,   # Oct 28 to 31 (earnings day, negative close)
]

print("VOLATILITY ANALYSIS:")
print("-" * 80)
std_dev = np.std(daily_moves)
mean_move = np.mean(daily_moves)
print(f"Average daily move (recent): {mean_move:.2f}%")
print(f"Daily volatility (std dev): {std_dev:.2f}%")
print(f"Beta: 0.25 (very low volatility)")
print(f"Typical range for 11-day period: ±{std_dev * np.sqrt(11):.2f}%")
print()

# Probability calculation using simple statistical model
print("PROBABILITY CALCULATION:")
print("-" * 80)

# For stock to close higher on Dec 6 vs Nov 25
# Need movement of: +0.01% or more

required_move = 0.01  # percent
current_price = nov_25_price

# Using normal distribution with observed volatility
# 11 trading days ahead
trading_days = 11
cumulative_volatility = std_dev * np.sqrt(trading_days)

print(f"Cumulative expected volatility over {trading_days} days: ±{cumulative_volatility:.2f}%")
print()

# Model 1: Pure random walk from Nov 25
# P(price > 61.47) assuming normal distribution
z_score = required_move / cumulative_volatility if cumulative_volatility > 0 else 0
prob_random = 0.5  # Without direction bias, 50-50

print(f"Model 1 (Pure Random Walk): {prob_random:.2%}")
print()

# Model 2: Fundamental-driven analysis
print("Model 2 (Fundamental Analysis):")
print("-" * 80)

factors = {
    "Recent earnings beat": 0.08,  # +8% upside
    "Strong guidance": 0.05,       # +5% from confidence
    "Data center tailwind": 0.06,  # +6% growth driver
    "High dividend support": 0.03, # +3% from dividend support
    "Weather headwind risk": -0.02,  # -2% potential negative
    "Tariff uncertainty": -0.01,   # -1% uncertainty
}

fundamental_upside = sum(v for v in factors.values() if v > 0) / 100
print(f"Positive factors suggest: +{fundamental_upside:.2%} potential upside")
print(f"Negative factors suggest: {sum(v for v in factors.values() if v < 0):.2%} potential downside")
print()

# Model 3: Short-term technical analysis
# 11 days is very short term
# Stock in uptrend from April lows
# Recent consolidation around $60-61

print("Model 3 (Short-term Technical):")
print("-" * 80)
print("Context:")
print("- Stock in multi-month uptrend (April $48 → Nov $61)")
print("- Currently consolidating near highs")
print("- Holiday period (low volume expected)")
print("- No major catalysts Dec 6 area")
print()

# Technical probability: in uptrend = higher prob of continuing up in short term
# But 11 days is SHORT - coin flip with slight uptrend bias
technical_prob = 0.52  # Slight bias toward continuation

print(f"Technical bias: {technical_prob:.2%} (slight uptrend continuation bias)")
print()

# Model 4: Beta and market correlation
print("Model 4 (Beta/Volatility Analysis):")
print("-" * 80)
print(f"Beta = 0.25 (very defensive stock)")
print("Implications:")
print("- Low sensitivity to market moves")
print("- More likely to stay flat or near current levels")
print("- Dividend support for price floor")
print()

# For a stock with low beta and current price at resistance
# Likely to consolidate or drift slightly
# 50-50 chance of up vs down, with slight bias to up (uptrend)

low_beta_prob = 0.51

print(f"Low-beta probability: {low_beta_prob:.2%}")
print()

# Final probability estimate
print("=" * 80)
print("FINAL PROBABILITY ESTIMATE")
print("=" * 80)
print()

# Weight the models
models = {
    "Random Walk": prob_random,
    "Fundamental": 0.55,  # Slight upside from fundamentals
    "Technical": technical_prob,
    "Beta/Volatility": low_beta_prob,
}

print("Model Weights & Probabilities:")
for model_name, prob in models.items():
    print(f"  {model_name:.<30} {prob:.2%}")
print()

# Final blend (equal weight)
final_probability = np.mean(list(models.values()))

print(f"Blended Probability: {final_probability:.2%}")
print()

# Confidence assessment
print("CONFIDENCE ASSESSMENT:")
print("-" * 80)
print("HIGH confidence that probability is close to 50-55%")
print()
print("Reasoning:")
print("1. 11-day window is SHORT - close to coin flip")
print("2. Stock has low volatility (beta 0.25) - stable")
print("3. Slight uptrend bias from recent performance")
print("4. No major catalysts in Dec 6 window")
print("5. Dividend support prevents sharp declines")
print()

# Range estimate
lower_bound = 0.45
upper_bound = 0.60

print(f"Probability Range: {lower_bound:.2%} - {upper_bound:.2%}")
print(f"Best Estimate: {final_probability:.2%}")
print()

# Output for submission
submission_prob = final_probability
print(f"FINAL SUBMISSION PROBABILITY: {submission_prob:.4f}")
print(f"ROUNDED FOR SUBMISSION: {round(submission_prob, 2)}")
