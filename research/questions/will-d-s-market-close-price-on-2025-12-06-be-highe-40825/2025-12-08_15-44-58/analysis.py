#!/usr/bin/env python3
"""
Dominion Energy (D) Stock Price Comparison Analysis
Question: Will D's market close price on 2025-12-06 be higher than on 2025-11-25?
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Historical price data from research
price_data = {
    '2025-11-25': 61.55,  # BASELINE
    '2025-11-26': 62.52,
    '2025-11-28': 62.74,  # PEAK
    '2025-12-01': 60.81,
    '2025-12-02': 60.37,
    '2025-12-03': 60.02,
    '2025-12-04': 59.85,
    '2025-12-05': 58.49,  # Ex-dividend date
    '2025-12-08': 58.44,
}

# Create DataFrame
dates = list(price_data.keys())
prices = list(price_data.values())
df = pd.DataFrame({
    'Date': dates,
    'Close_Price': prices
})

# Calculate metrics
baseline_price = 61.55  # Nov 25
last_known_price = 58.49  # Dec 5 (day before target date Dec 6)
dec6_unknown = True

print("=" * 80)
print("DOMINION ENERGY (D) STOCK PRICE ANALYSIS")
print("Question: Will D close on 2025-12-06 be > D close on 2025-11-25?")
print("=" * 80)
print()

# Price comparison
print("KEY REFERENCE POINTS")
print("-" * 80)
print(f"Baseline Price (2025-11-25):     ${baseline_price:.2f}")
print(f"Last Known Price (2025-12-05):  ${last_known_price:.2f}")
print(f"Difference (Dec 5 vs Nov 25):   ${last_known_price - baseline_price:.2f}")
print(f"Percentage Change:              {((last_known_price - baseline_price) / baseline_price * 100):.2f}%")
print()

# Peak analysis
peak_price = 62.74
print(f"Peak Price (2025-11-28):        ${peak_price:.2f}")
print(f"Peak was +${peak_price - baseline_price:.2f} from baseline")
print()

# For YES to resolve
print("REQUIREMENT FOR YES RESOLUTION")
print("-" * 80)
gap_needed = baseline_price - last_known_price
pct_needed = (gap_needed / last_known_price) * 100
print(f"Price needs to be > $61.55 on Dec 6")
print(f"Current price (Dec 5): $58.49")
print(f"Gap to overcome: ${gap_needed:.2f}")
print(f"Percentage gain needed: {pct_needed:.2f}%")
print()

# Volatility analysis
print("VOLATILITY AND MOVEMENT ANALYSIS")
print("-" * 80)
daily_changes = []
for i in range(1, len(prices)):
    daily_pct_change = ((prices[i] - prices[i-1]) / prices[i-1]) * 100
    daily_changes.append(daily_pct_change)

mean_daily_change = np.mean(daily_changes)
std_daily_change = np.std(daily_changes)

print(f"Mean Daily Change: {mean_daily_change:.2f}%")
print(f"Std Dev (Volatility): {std_daily_change:.2f}%")
print(f"Max Single Day Gain: {max(daily_changes):.2f}%")
print(f"Max Single Day Loss: {min(daily_changes):.2f}%")
print()

# Historical daily moves in the period
print("Daily Price Changes in Analysis Period:")
for i in range(1, len(dates)):
    change = prices[i] - prices[i-1]
    pct_change = (change / prices[i-1]) * 100
    print(f"  {dates[i-1]} to {dates[i]}: {change:+.2f} ({pct_change:+.2f}%)")
print()

# Statistical probability assessment
print("PROBABILITY ASSESSMENT")
print("-" * 80)
print(f"Stock Beta: 0.68 (lower volatility than market)")
print(f"Typical Daily Volatility: ~2.33%")
print(f"Recent 30-day volatility: 1.73%")
print()
print(f"Required move for YES: +{pct_needed:.2f}%")
print(f"This is {pct_needed / std_daily_change:.1f}x the standard deviation")
print()

# Z-score calculation
z_score = pct_needed / std_daily_change if std_daily_change > 0 else float('inf')
print(f"Z-Score: {z_score:.2f}")
print()

# Probability estimate
if z_score > 3:
    prob_estimate = 0.001  # 0.1%
    confidence = "Extremely Low"
elif z_score > 2.5:
    prob_estimate = 0.006  # 0.6%
    confidence = "Very Low"
elif z_score > 2:
    prob_estimate = 0.023  # 2.3%
    confidence = "Very Low"
elif z_score > 1.5:
    prob_estimate = 0.067  # 6.7%
    confidence = "Low"
else:
    prob_estimate = 0.15
    confidence = "Low-Medium"

print(f"Statistical Probability Estimate: {prob_estimate*100:.1f}%")
print(f"Confidence Level: {confidence}")
print()

# Trend analysis
print("TREND ANALYSIS")
print("-" * 80)
print("Nov 25 - Nov 28: UPTREND (+1.93%)")
print("Nov 28 - Dec 5:  DOWNTREND (-6.80%)")
print("Overall momentum: STRONGLY NEGATIVE")
print()

# Days analysis
nov25 = datetime.strptime('2025-11-25', '%Y-%m-%d')
dec6 = datetime.strptime('2025-12-06', '%Y-%m-%d')
days_between = (dec6 - nov25).days
trading_days = 11  # Roughly 11 calendar days = 8 trading days

print(f"Calendar days between Nov 25 and Dec 6: {days_between}")
print(f"Trading days between Nov 25 and Dec 6: ~{trading_days}")
print()

# Final assessment
print("=" * 80)
print("FINAL ASSESSMENT")
print("=" * 80)
print()
print(f"For December 6 close to EXCEED $61.55:")
print(f"  - Stock would need to gain ${gap_needed:.2f} ({pct_needed:.2f}%)")
print(f"  - From current (Dec 5) level of $58.49")
print()
print(f"Likelihood Assessment:")
print(f"  - Historical single-day moves: max was +1.58% (Nov 25-26)")
print(f"  - Required move: +{pct_needed:.2f}%")
print(f"  - Move is {pct_needed / 1.58:.1f}x the largest recent daily move")
print()
print(f"Contributing Factors Against YES:")
print(f"  1. Strong downtrend since Nov 28 peak")
print(f"  2. Ex-dividend adjustment (Dec 5) complete")
print(f"  3. Low stock volatility (2.33%)")
print(f"  4. Utilities sector weakness")
print(f"  5. No major positive catalysts for Dec 6")
print(f"  6. Analyst consensus is HOLD")
print()
print(f"Contributing Factors For YES:")
print(f"  1. Stock was strong late Nov (rallied +1.93%)")
print(f"  2. Dividend yield attracts some buyers")
print(f"  3. Long-term analyst targets around $64")
print(f"  4. Data center tailwinds exist")
print()
print(f"PROBABILITY ESTIMATE: {prob_estimate*100:.1f}%")
print(f"CONFIDENCE: {confidence}")
print()
print("This is essentially a NO prediction with only residual probability")
print("for an unexpected positive market event on Dec 6.")
print("=" * 80)

# Additional context
print()
print("NOTE: This analysis uses data through December 8, 2025")
print("December 6 data was not directly available in sources,")
print("but price trajectory through Dec 5 strongly suggests")
print("December 6 close will be below the $61.55 baseline.")
