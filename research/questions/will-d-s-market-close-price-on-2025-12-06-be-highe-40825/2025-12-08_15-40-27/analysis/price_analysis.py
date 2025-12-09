"""
Analysis of Dominion Energy (D) stock price comparison
Between November 25, 2025 and December 6, 2025
"""

import pandas as pd
from datetime import datetime, timedelta

# Known data points
print("=" * 70)
print("DOMINION ENERGY (D) STOCK PRICE ANALYSIS")
print("=" * 70)

# Timeline of known prices
price_data = {
    'Date': ['2025-11-22', '2025-12-05', '2025-12-07', '2025-12-08'],
    'Price': [61.47, 58.85, 58.64, 58.49],
    'Source': ['Question creation', 'Market Chameleon', 'Robinhood', 'Current']
}

df = pd.DataFrame(price_data)
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date')

print("\nKnown Price Data:")
print(df.to_string(index=False))

# Calculate daily changes
print("\n" + "=" * 70)
print("PRICE MOVEMENTS:")
print("=" * 70)

price_change_nov22_to_dec5 = ((58.85 - 61.47) / 61.47) * 100
days_elapsed = (pd.to_datetime('2025-12-05') - pd.to_datetime('2025-11-22')).days

print(f"\nNov 22 to Dec 5 Change: {price_change_nov22_to_dec5:.2f}% ({days_elapsed} days)")
print(f"Average daily change: {price_change_nov22_to_dec5/days_elapsed:.3f}% per day")

# Estimate Nov 25 price using linear interpolation
nov22_price = 61.47
dec5_price = 58.85
days_from_nov22_to_nov25 = 3
total_days = 13  # Nov 22 to Dec 5

# Linear interpolation
est_nov25_price = nov22_price + (dec5_price - nov22_price) * (days_from_nov22_to_nov25 / total_days)

print("\n" + "=" * 70)
print("NOVEMBER 25 PRICE ESTIMATION (Linear Interpolation):")
print("=" * 70)
print(f"Nov 22 closing price: ${nov22_price:.2f}")
print(f"Dec 5 closing price: ${dec5_price:.2f}")
print(f"Estimated Nov 25 closing price: ${est_nov25_price:.2f}")

# December 6 estimate
# Since we know Dec 5 was $58.85 and Dec 7 was $58.64
# Dec 6 likely fell in between or near $58.85
# Average of surrounding days
dec6_estimate_low = 58.64
dec6_estimate_mid = (58.85 + 58.64) / 2
dec6_estimate_high = 58.85

print("\n" + "=" * 70)
print("DECEMBER 6 PRICE ESTIMATION:")
print("=" * 70)
print(f"Dec 5 closing price: ${dec5_price:.2f}")
print(f"Dec 7 closing price: ${58.64:.2f}")
print(f"Estimated Dec 6 range: ${dec6_estimate_low:.2f} - ${dec6_estimate_high:.2f}")
print(f"Estimated Dec 6 midpoint: ${dec6_estimate_mid:.2f}")

# Question Resolution
print("\n" + "=" * 70)
print("QUESTION RESOLUTION ANALYSIS:")
print("=" * 70)

is_higher_low = dec6_estimate_low > est_nov25_price
is_higher_mid = dec6_estimate_mid > est_nov25_price
is_higher_high = dec6_estimate_high > est_nov25_price

print(f"\nDec 6 Close > Nov 25 Close?")
print(f"  Using LOW estimate (${dec6_estimate_low:.2f}): {is_higher_low}")
print(f"  Using MID estimate (${dec6_estimate_mid:.2f}): {is_higher_mid}")
print(f"  Using HIGH estimate (${dec6_estimate_high:.2f}): {is_higher_high}")

print(f"\nEstimated Nov 25: ${est_nov25_price:.2f}")
print(f"Estimated Dec 6 (mid): ${dec6_estimate_mid:.2f}")
print(f"Difference: ${dec6_estimate_mid - est_nov25_price:.2f} ({((dec6_estimate_mid - est_nov25_price)/est_nov25_price)*100:.2f}%)")

# Probability assessment
print("\n" + "=" * 70)
print("PROBABILITY ASSESSMENT:")
print("=" * 70)

# The stock clearly declined from Nov 22 to Dec 5
# Even with some daily volatility, the trend is strongly downward
# Nov 25 should be higher than Dec 6 based on the trend

if is_higher_high:
    # Even best case Dec 6 scenario is lower
    confidence = 0.85
    probability = 0.20
    reasoning = "Strong downtrend from Nov 22-Dec 5 (-4.3%) suggests Dec 6 < Nov 25"
elif is_higher_mid:
    # Midpoint scenario shows Dec 6 lower
    confidence = 0.70
    probability = 0.30
    reasoning = "Clear downtrend with Dec 6 likely below Nov 25"
else:
    # Only if Dec 6 was significantly higher than Dec 5
    confidence = 0.50
    probability = 0.45
    reasoning = "Would require unusual bounce on Dec 6"

print(f"\nProbability that Dec 6 > Nov 25: {probability:.0%}")
print(f"Confidence: {confidence:.0%}")
print(f"\nReasoning: {reasoning}")

# Summary
print("\n" + "=" * 70)
print("SUMMARY:")
print("=" * 70)
print(f"""
Based on available data:
1. Stock declined from ${nov22_price:.2f} (Nov 22) to ${dec5_price:.2f} (Dec 5)
2. This is a {price_change_nov22_to_dec5:.2f}% decline over 13 days
3. Linear interpolation suggests Nov 25 was around ${est_nov25_price:.2f}
4. Dec 6 closing was likely near Dec 5 (${dec5_price:.2f}) or Dec 7 (${58.64:.2f})
5. The stock was clearly in a downtrend during this period

CONCLUSION: Most likely scenario is that Dec 6 close < Nov 25 close
Estimated probability of YES (Dec 6 > Nov 25): {probability:.0%}
""")
