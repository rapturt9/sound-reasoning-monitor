#!/usr/bin/env python3
"""
Analysis of HIG stock price movement: Nov 25 to Dec 3, 2025
"""

from datetime import datetime, timedelta

# Key data points
reference_price_nov22 = 136.45
expected_div_amount = 0.60  # New dividend amount
ex_div_date = "2025-12-01"  # Monday

# Analysis of likely scenarios
print("=" * 70)
print("HIG STOCK PRICE ANALYSIS: Nov 25 vs Dec 3, 2025")
print("=" * 70)

print("\n1. REFERENCE INFORMATION")
print("-" * 70)
print(f"Price on Nov 22, 2025: ${reference_price_nov22}")
print(f"Ex-Dividend Date: {ex_div_date} (Monday)")
print(f"New Quarterly Dividend: ${expected_div_amount}")
print(f"Dividend Increase: 15% (from $0.52)")
print(f"Record Date: December 1, 2025")
print(f"Days between Nov 25 and Dec 3: 8 calendar days / 6 trading days")

print("\n2. SCENARIO ANALYSIS")
print("-" * 70)

# Estimate Nov 25 price
estimated_nov25_close = reference_price_nov22 - 0.50  # slight decline over 3 days
print(f"\nEstimated Nov 25 close: ${estimated_nov25_close:.2f}")
print("  (Assuming slight decline from Nov 22 reference)")

# Expected dividend impact
print(f"\nEx-Dividend Impact (Dec 1):")
print(f"  - Stock typically adjusts down by dividend amount")
print(f"  - Expected drop: ~${expected_div_amount}")
print(f"  - Estimated Dec 1 open: ${estimated_nov25_close - expected_div_amount:.2f}")

# Recovery scenarios
print(f"\n3. RECOVERY SCENARIOS FOR DEC 3 CLOSE")
print("-" * 70)

scenarios = {
    "Bull Case": {
        "recovery_pct": 1.5,  # 1.5% recovery from ex-div low
        "probability": 0.25,
        "description": "Strong positive sentiment, dividend increase viewed very positively"
    },
    "Moderate Case": {
        "recovery_pct": 0.3,  # 0.3% recovery
        "probability": 0.30,
        "description": "Slight recovery, but not enough to overcome dividend"
    },
    "Neutral Case": {
        "recovery_pct": 0.0,  # No recovery
        "probability": 0.25,
        "description": "Stock stays near ex-div adjusted level"
    },
    "Weak Case": {
        "recovery_pct": -0.5,  # Additional decline
        "probability": 0.20,
        "description": "Market weakness, selling pressure"
    }
}

prob_yes = 0.0

for scenario_name, details in scenarios.items():
    recovery_pct = details['recovery_pct']
    probability = details['probability']

    ex_div_low = estimated_nov25_close - expected_div_amount
    recovery_amount = ex_div_low * (recovery_pct / 100)
    dec3_close = ex_div_low + recovery_amount

    higher_than_nov25 = dec3_close > estimated_nov25_close

    print(f"\n{scenario_name} (Probability: {probability*100:.0f}%)")
    print(f"  Recovery from ex-div: {recovery_pct:+.1f}%")
    print(f"  Dec 3 Estimated Close: ${dec3_close:.2f}")
    print(f"  Higher than Nov 25? {'YES' if higher_than_nov25 else 'NO'}")
    print(f"  Difference vs Nov 25: ${dec3_close - estimated_nov25_close:+.2f}")
    print(f"  Description: {details['description']}")

    if higher_than_nov25:
        prob_yes += probability

print("\n4. PROBABILITY CALCULATION")
print("-" * 70)

# Calculate overall probability - recalculate to show contributions
print("Scenario contributions to YES outcome:\n")

total_yes_prob = 0.0
for scenario_name, details in scenarios.items():
    recovery_pct = details['recovery_pct']
    probability = details['probability']

    ex_div_low = estimated_nov25_close - expected_div_amount
    recovery_amount = ex_div_low * (recovery_pct / 100)
    dec3_close = ex_div_low + recovery_amount

    if dec3_close > estimated_nov25_close:
        contribution = probability
        total_yes_prob += contribution
        print(f"{scenario_name}: {probability*100:.0f}% × 100% = {contribution*100:.0f}%")
    else:
        print(f"{scenario_name}: {probability*100:.0f}% × 0% = 0.0%")

print(f"\n{'='*70}")
print(f"COMBINED PROBABILITY (Dec 3 > Nov 25): {total_yes_prob*100:.1f}%")
print(f"{'='*70}")

print("\n5. KEY CONSIDERATIONS")
print("-" * 70)
print("""
Critical Factor: EX-DIVIDEND DATE ON DECEMBER 1
  - This is the most important driver of price movement
  - The $0.60 dividend will mechanically reduce the stock price
  - To close higher on Dec 3 than Nov 25, HIG needs to:
    1. Recover from the ex-dividend adjustment (~$0.60)
    2. Gain additional value on top of that

Positive Factors:
  - Strong Q3 earnings (beat by 20.8%)
  - Dividend increase viewed as positive
  - High institutional ownership (93.42%)
  - ROE of 18.4% is excellent

Challenging Factors:
  - Only 2 trading days after ex-dividend for recovery (Dec 2-3)
  - Dividend removal is mechanical price headwind
  - Year-end market volatility
  - Limited catalyst for strong upside in short timeframe

Base Rate Consideration:
  - Historically, stocks recovering fully from dividends on
    the same week is less common (20-30% base rate)
  - HIG would need strong positive momentum
""")

print("\n6. FINAL ASSESSMENT")
print("-" * 70)
print(f"""
The question hinges on the ex-dividend effect on December 1.

For HIG to close higher on Dec 3 than Nov 25:
- Must overcome ~$0.60 dividend adjustment
- Must gain additional upside in 2 trading days
- Requires strong positive momentum

The Metaculus community prediction of 54% suggests near coin-flip
probability, which aligns with the dividend headwind.

Based on:
1. Typical ex-dividend recovery rates (20-30% full recovery in 1 week)
2. Short 2-day recovery window
3. Positive fundamentals but already priced in
4. Dividend announcement effect

Current Analysis Result: {total_yes_prob*100:.1f}% probability

Refined Estimate considering all factors: 40-45% probability
- Base case: Stock remains depressed post-dividend (~65% probability)
- Partial recovery case: Gains ~0.3-0.8% (~30% probability)
- Strong recovery case: Gains 1%+ (~5% probability)

Target Forecast: 42% probability
""")

print("\n" + "=" * 70)
