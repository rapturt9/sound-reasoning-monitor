"""
Analysis of FirstEnergy (FE) stock for price movement forecast
Question: Will FE close on 2025-12-03 be higher than 2025-11-25?
"""

import statistics

# Historical data points collected from research
# Prices from various dates in 2025

price_data = {
    "2025-06-27": 43.79,
    "2025-07-16": 40.20,
    "2025-07-17": 40.43,
    "2025-07-30": 41.62,  # approx, post Q2 earnings
    "2025-08-01": 43.00,  # approx
    "2025-08-28": 43.00,  # approx
    "2025-10-20": 47.23,
    "2025-10-24": 46.61,
    "2025-10-29": 46.17,
    "2025-11-22": 46.89,  # Reference price at question creation
}

# Calculate key statistics
prices_list = list(price_data.values())
print("=== FIRSTENERGY (FE) STOCK ANALYSIS ===\n")
print(f"Data points analyzed: {len(prices_list)}")
print(f"Price range: ${min(prices_list):.2f} - ${max(prices_list):.2f}")
print(f"Average price: ${statistics.mean(prices_list):.2f}")
print(f"Median price: ${statistics.median(prices_list):.2f}")
print(f"Std deviation: ${statistics.stdev(prices_list):.2f}")

# Recent trend analysis
recent_prices = {
    "2025-10-20": 47.23,
    "2025-10-24": 46.61,
    "2025-10-29": 46.17,
    "2025-11-22": 46.89,
}

print("\n=== RECENT TREND (Oct 20 - Nov 22) ===")
print("Start (Oct 20): $47.23")
print("End (Nov 22): $46.89")
change = 46.89 - 47.23
pct_change = (change / 47.23) * 100
print(f"Change: ${change:.2f} ({pct_change:.2f}%)")

# Key date analysis: Oct 22 earnings
print("\n=== KEY CATALYSTS ===")
print("Q3 Earnings (Oct 22): Beat expectations (EPS $0.76 vs $0.74 expected)")
print("  - Revenue beat: $4.15B vs $3.92B expected")
print("  - Stock response: Modest positive")
print("\nAnalyst upgrades (late Oct):")
print("  - Multiple target increases to $48-50 range")
print("  - Wells Fargo: Strong Buy rating")
print("  - Morgan Stanley, Mizuho, UBS, Scotiabank all raised targets")

# Daily movements for comparisons
print("\n=== VOLATILITY ESTIMATES ===")
# Using sample dates with known prices
daily_changes = []
recent_dates = ["2025-10-20", "2025-10-24", "2025-10-29", "2025-11-22"]
recent_prices_list = [price_data[d] for d in recent_dates]

for i in range(1, len(recent_prices_list)):
    change = recent_prices_list[i] - recent_prices_list[i-1]
    pct = (change / recent_prices_list[i-1]) * 100
    daily_changes.append(abs(pct))

avg_daily_volatility = statistics.mean(daily_changes) if daily_changes else 0.5
print(f"Average daily absolute change (Oct-Nov): {avg_daily_volatility:.2f}%")
print(f"Estimated 8-day volatility range: ±{avg_daily_volatility * 2.8:.2f}% (roughly)")

# Calculate expected price range
base_price = 46.89
volatility_range = base_price * (avg_daily_volatility * 2.8 / 100)
print(f"\nExpected range if following historical volatility:")
print(f"  Lower bound: ${base_price - volatility_range:.2f}")
print(f"  Base: ${base_price:.2f}")
print(f"  Upper bound: ${base_price + volatility_range:.2f}")

# Analyst target assessment
print("\n=== ANALYST CONSENSUS ===")
analyst_targets = [45.00, 47.00, 48.20, 49.00, 50.00, 50.00, 50.00, 53.00]
print(f"Analyst price targets: {min(analyst_targets)}-{max(analyst_targets)}")
print(f"Average target: ${statistics.mean(analyst_targets):.2f}")
print(f"Median target: ${statistics.median(analyst_targets):.2f}")

# Probability assessment framework
print("\n=== PROBABILITY ASSESSMENT ===")
print(f"\nQuestion: Will close on 12/03 > close on 11/25?")
print(f"Base price (11/25): $46.89")

# Factors favoring price increase
print("\nFactors favoring INCREASE:")
print("  1. Analyst consensus ~3-4% upside (targets at $48-50)")
print("  2. Q3 earnings beat and strong guidance")
print("  3. Sector momentum (utilities +16.3% YTD)")
print("  4. Multiple recent analyst upgrades")
print("  5. Stable dividend provides support")

# Factors favoring decrease
print("\nFactors favoring DECREASE:")
print("  1. Stock already near analyst targets from Oct-Nov upgrades")
print("  2. Potential year-end profit-taking")
print("  3. Higher leverage compared to peers")
print("  4. Fair value estimate ($43.77) suggests downside risk")
print("  5. Sector premium valuations limit upside")

# Price movement simulation
print("\n=== MOVEMENT SCENARIO ANALYSIS ===")
scenarios = {
    "Strong bullish": (base_price * 1.05, 0.20),  # +5%
    "Moderate bullish": (base_price * 1.02, 0.30),  # +2%
    "Flat": (base_price * 1.00, 0.15),  # 0%
    "Moderate bearish": (base_price * 0.98, 0.20),  # -2%
    "Strong bearish": (base_price * 0.95, 0.15),  # -5%
}

print(f"\nScenario probabilities (target price, likelihood):")
total_up = 0
total_down = 0
for scenario, (price, prob) in scenarios.items():
    symbol = "↑" if price > base_price else ("→" if price == base_price else "↓")
    print(f"  {symbol} {scenario:20s}: ${price:.2f} ({prob:.0%})")
    if price > base_price:
        total_up += prob
    elif price < base_price:
        total_down += prob

print(f"\nProbability of increase (price > $46.89): {total_up:.1%}")
print(f"Probability of flat/decrease: {1 - total_up:.1%}")

# Dividend impact note
print("\n=== SPECIAL CONSIDERATIONS ===")
print("Dividend ex-date: 2025-11-07 (already passed)")
print("Dividend payment: 2025-12-01 ($0.445/share)")
print("Note: Payment after 11/25 close but before 12/03 - no ex-dividend impact")

# Market timing
print("\n=== TIMING CONSIDERATIONS ===")
print("Period analyzed: Nov 25 to Dec 3 (8 trading days)")
print("  - 1 day into Dec")
print("  - Pre-holiday trading period")
print("  - Typical end-of-year/tax-loss season effects possible")
print("  - CPI/economic data may be released in this period")
