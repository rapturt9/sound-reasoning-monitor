"""
Analysis of Dominion Energy (D) stock price comparison
Between November 25, 2025 and December 6, 2025
"""

from datetime import datetime

print("=" * 70)
print("DOMINION ENERGY (D) STOCK PRICE ANALYSIS")
print("=" * 70)

# Known data points
prices = {
    '2025-11-22': 61.47,
    '2025-12-05': 58.85,
    '2025-12-07': 58.64,
    '2025-12-08': 58.49
}

print("\nKnown Price Data:")
for date, price in prices.items():
    print(f"  {date}: ${price:.2f}")

# Calculate changes
print("\n" + "=" * 70)
print("PRICE MOVEMENTS:")
print("=" * 70)

nov22_price = 61.47
dec5_price = 58.85

price_change = ((dec5_price - nov22_price) / nov22_price) * 100
print(f"\nNov 22 to Dec 5:")
print(f"  Change: ${dec5_price - nov22_price:.2f} ({price_change:.2f}%)")
print(f"  Days: 13")
print(f"  Average daily change: {price_change/13:.3f}% per day")

# Estimate Nov 25 price using linear interpolation
print("\n" + "=" * 70)
print("NOVEMBER 25 PRICE ESTIMATION:")
print("=" * 70)

# From Nov 22 to Nov 25 is 3 days out of 13 days total to Dec 5
days_to_nov25 = 3
total_days = 13
proportion = days_to_nov25 / total_days

est_nov25_price = nov22_price + (dec5_price - nov22_price) * proportion
print(f"Nov 22: ${nov22_price:.2f}")
print(f"Dec 5:  ${dec5_price:.2f}")
print(f"Linear interpolation for Nov 25 (3 days into 13-day decline):")
print(f"  Estimated Nov 25 close: ${est_nov25_price:.2f}")

# December 6 estimate
print("\n" + "=" * 70)
print("DECEMBER 6 PRICE ESTIMATION:")
print("=" * 70)

print(f"Dec 5 closing price: ${dec5_price:.2f}")
print(f"Dec 7 closing price: ${58.64:.2f}")
print(f"\nDec 6 was likely between these values or very close to one of them")

dec6_estimates = {
    'Conservative (near Dec 5)': 58.85,
    'Midpoint': (58.85 + 58.64) / 2,
    'Pessimistic (near Dec 7)': 58.64,
}

print(f"\nPossible Dec 6 scenarios:")
for scenario, price in dec6_estimates.items():
    print(f"  {scenario}: ${price:.2f}")

# Analysis
print("\n" + "=" * 70)
print("COMPARISON: DEC 6 vs NOV 25")
print("=" * 70)

print(f"\nEstimated Nov 25 close: ${est_nov25_price:.2f}")
print(f"\nDec 6 likely range: ${58.64:.2f} - ${58.85:.2f}")
print(f"\nDifference (using Dec 5 price as proxy): ${dec5_price - est_nov25_price:.2f}")
print(f"Percentage difference: {((dec5_price - est_nov25_price)/est_nov25_price)*100:.2f}%")

# Probability assessment
print("\n" + "=" * 70)
print("PROBABILITY ASSESSMENT:")
print("=" * 70)

for scenario, dec6_price in dec6_estimates.items():
    is_higher = dec6_price > est_nov25_price
    diff = dec6_price - est_nov25_price
    print(f"\n{scenario} (${dec6_price:.2f}):")
    print(f"  Dec 6 > Nov 25? {is_higher}")
    print(f"  Difference: ${diff:.2f}")

# Final assessment
print("\n" + "=" * 70)
print("FINAL ASSESSMENT:")
print("=" * 70)

print(f"""
Key Observations:
1. Stock declined {price_change:.2f}% from Nov 22 to Dec 5
2. Estimated Nov 25 price: ${est_nov25_price:.2f}
3. Dec 6 was likely near ${dec5_price:.2f} (Dec 5) or ${58.64:.2f} (Dec 7)
4. Both estimates are LOWER than estimated Nov 25 price

Most Likely Scenario:
- Dec 6 close < Nov 25 close
- This represents a continuation of the downtrend

Probability Assessment:
- The stock showed a clear downtrend during this period
- Even the best-case scenario (Dec 6 = Dec 5 price) is below Nov 25
- There would need to be a significant bounce on Dec 6 specifically
- This is unlikely given the broader trend

CONCLUSION:
Probability that Dec 6 > Nov 25: 25-30%
Confidence: Medium-High (70%+)

The most likely outcome is that Dec 6 < Nov 25 (probability ~70-75%)
""")
