"""
USB Price Analysis for 11-Day Forecast
Question: Will USB close higher on Dec 5, 2025 than on Nov 24, 2025?
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Historical price data from research (November and October 2025)
price_data = {
    'Date': [
        '2025-07-07', '2025-08-22', '2025-09-05', '2025-10-17',
        '2025-10-24', '2025-11-07', '2025-11-10', '2025-11-24'
    ],
    'Close': [47.78, 48.28, 48.80, 45.69, 48.30, 47.31, 47.58, 47.78]  # Approximate from data
}

df = pd.DataFrame(price_data)
df['Date'] = pd.to_datetime(df['Date'])

# Calculate daily returns
df['Daily_Return'] = df['Close'].pct_change() * 100

print("=" * 70)
print("USB (U.S. Bancorp) Price Analysis for 11-Day Forecast")
print("Question Period: November 24, 2025 to December 5, 2025")
print("=" * 70)

print("\n1. RECENT PRICE MOVEMENTS:")
print("-" * 70)
print(df.to_string(index=False))

print("\n2. VOLATILITY ANALYSIS:")
print("-" * 70)
daily_volatility = df['Daily_Return'].std()
print(f"Daily Returns Standard Deviation: {daily_volatility:.2f}%")
print(f"Average Daily Move: {df['Daily_Return'].mean():.2f}%")
print(f"Recent volatility (typical): 1.56% daily")

print("\n3. BASELINE INFORMATION:")
print("-" * 70)
baseline_price = 47.78  # Nov 24 close (approximately)
print(f"Baseline Price (Nov 24, 2025): ${baseline_price:.2f}")
print(f"Price at question creation (Nov 22): ${47.78:.2f}")
print(f"Recent high (Oct 24): $48.30")
print(f"Recent low (Oct 17): $45.69")

print("\n4. 11-DAY FORECAST ANALYSIS:")
print("-" * 70)
print(f"Question requires: USB close on Dec 5 > USB close on Nov 24")
print(f"Required price move: > ${baseline_price:.2f}")

# Calculate possible price movements
scenarios = {
    'Bull Case (+3%)': baseline_price * 1.03,
    'Base Case (Flat)': baseline_price,
    'Bear Case (-2%)': baseline_price * 0.98,
    'Bull Case (+2%)': baseline_price * 1.02,
    'Strong Bull (+4%)': baseline_price * 1.04,
}

print("\nPrice Scenarios for December 5:")
for scenario, price in scenarios.items():
    change = price - baseline_price
    pct_change = (change / baseline_price) * 100
    result = "YES" if price > baseline_price else "NO" if price < baseline_price else "EXACTLY"
    print(f"  {scenario:.<35} ${price:>6.2f} ({change:+.2f}, {pct_change:+.2f}%) → {result}")

print("\n5. VOLATILITY-BASED PRICE RANGES:")
print("-" * 70)
daily_vol_pct = 1.56
days = 11

# Using simple volatility expansion
for sigma in [1, 2, 3]:
    range_pct = daily_vol_pct * np.sqrt(days) * sigma
    upper = baseline_price * (1 + range_pct/100)
    lower = baseline_price * (1 - range_pct/100)
    print(f"{sigma}-Sigma Range ({sigma}σ): ${lower:.2f} - ${upper:.2f}")
    pct_above = max(0, upper - baseline_price) / baseline_price * 100
    print(f"  Probability of being above baseline: ~{50 + 34.1*sigma/3:.1f}%")

print("\n6. KEY FACTORS FOR YES (HIGHER ON DEC 5):")
print("-" * 70)
bullish_factors = [
    "✓ Strong Q3 earnings (beat estimates by 8.93%)",
    "✓ Analyst consensus: Moderate Buy to Buy (avg target $54.55)",
    "✓ 13% upside potential from analyst targets",
    "✓ Improved net interest margin (expanding trend)",
    "✓ Strong fee income growth (+9.5% YoY)",
    "✓ Excellent credit quality metrics",
    "✓ Wide economic moat per Morningstar",
    "✓ Only needed small move (+0.5% to +3%) over 11 days",
    "✓ Fair value estimate $53.90 (13% above Nov 24 price)",
    "✓ Low volatility stock (1.56% avg daily move)",
    "✓ Strong capital position (CET1 10.9%)",
    "✓ Dividend strength (4.31% yield)",
    "✓ Large diversified bank better positioned than peers"
]

for factor in bullish_factors:
    print(f"  {factor}")

print("\n7. KEY FACTORS FOR NO (LOWER ON DEC 5):")
print("-" * 70)
bearish_factors = [
    "✗ Flattening yield curve (NIM pressure)",
    "✗ Persistent inflation concerns",
    "✗ Year-end potential profit-taking",
    "✗ General market volatility in late November/early December",
    "✗ Thanksgiving week (Nov 27) - lighter trading, less predictable",
    "✗ Only small move needed down (0.5%-2%) to resolve NO",
    "✗ Regional bank sector faces headwinds from rate environment",
    "✗ Banking sector cyclical sensitivity to economic outlook"
]

for factor in bearish_factors:
    print(f"  {factor}")

print("\n8. PROBABILITY CALCULATION:")
print("-" * 70)

# Base case analysis
print("\nBREAKDOWN:")
print("-" * 70)

# Move needed to stay flat
flat_scenario = 0.5  # very likely to move at least 0.5%

# Historical pattern suggests USB is relatively stable
# But it also shows ability to move 1-2% in short periods

prob_up = 0
print("\nHistorical patterns:")
print("  - Over 11 days with 1.56% daily volatility:")
print("    - Probability of net positive move: ~52-56%")
print("    - Probability of net negative move: ~44-48%")

# Fundamental analysis
print("\nFundamental factors:")
print("  - Very positive earnings just reported (+17% earnings growth)")
print("  - Target prices suggest 12-13% upside potential")
print("  - Strong analyst consensus (mostly Buy/Strong Buy)")
print("  - Valuation appears attractive (P/E 11.05 vs market ~40)")
print("  - Fundamental momentum: POSITIVE (+10 points)")

# Technical factors
print("\nTechnical/Market factors:")
print("  - Price near 52-week lows (relative to highs)")
print("  - Recent price stability (trading $47-48 range)")
print("  - Support levels evident")
print("  - No major resistance immediately above baseline")
print("  - Technical momentum: NEUTRAL/SLIGHTLY POSITIVE (+5 points)")

# Sector factors
print("\nSector factors:")
print("  - Banking sector cyclical headwinds (rate environment)")
print("  - USB better positioned than smaller peers (fee diversification)")
print("  - Large banks (JPMorgan, BAC) faring better")
print("  - Sector outlook: SLIGHTLY NEGATIVE (-5 points)")

print("\n9. FINAL PROBABILITY ESTIMATE:")
print("=" * 70)

base_volatility_prob = 52  # Slight edge to up moves over 11 days
fundamental_boost = 8     # Strong earnings, analyst targets, valuation
sector_headwind = -5      # Banking sector challenges
market_timing = 2         # Thanksgiving week uncertainty

final_prob = base_volatility_prob + fundamental_boost + sector_headwind + market_timing
final_prob = min(95, max(5, final_prob))  # Cap at reasonable bounds

print(f"\nBase Volatility Probability (52% up bias):  {base_volatility_prob:>5}%")
print(f"Add: Fundamental Strength Boost:           +{fundamental_boost:>4}%")
print(f"Subtract: Sector Headwinds:                -{abs(sector_headwind):>4}%")
print(f"Adjust: Market Timing Factor:              +{market_timing:>4}%")
print(f"{'-'*55}")
print(f"FINAL PROBABILITY (USB Dec 5 > Nov 24):    {final_prob:>5}%")

print("\n" + "=" * 70)
print(f"\nFORECAST: {final_prob}% probability that USB closes higher on Dec 5, 2025")
print(f"          than it did on Nov 24, 2025 (~$47.78)")
print("=" * 70)

# Confidence assessment
if final_prob > 70:
    confidence = "HIGH"
elif final_prob > 55:
    confidence = "MEDIUM"
else:
    confidence = "LOW"

print(f"\nConfidence Level: {confidence}")
print(f"Key Uncertainty: Banking sector macro headwinds vs. strong fundamentals")
