"""
Analysis of CVX price movement patterns and factors
"""

import datetime

# Current situation (Dec 8, 2025)
current_price = 150.00
current_date = "2025-12-08"
target_date = "2025-12-18"
days_ahead = 10  # trading days

# Technical levels
resistance_low = 153.0
resistance_high = 157.0
resistance_key = 155.5

support_low = 148.0
support_high = 151.0
support_key = 150.0

# Calculate percentage moves needed
def calculate_move_percentage(start, end):
    return ((end - start) / start) * 100

print("=" * 60)
print("CVX PRICE MOVEMENT ANALYSIS")
print("=" * 60)
print(f"\nCurrent Price (Dec 8): ${current_price:.2f}")
print(f"Target Date: {target_date} ({days_ahead} trading days ahead)")
print()

# Scenario analysis
print("SCENARIO ANALYSIS")
print("-" * 60)

scenarios = [
    ("Downside to support low", support_low),
    ("Downside to support key", support_key),
    ("Neutral (no change)", current_price),
    ("Upside to resistance low", resistance_low),
    ("Upside to resistance key", resistance_key),
    ("Upside to resistance high", resistance_high),
]

print(f"{'Scenario':<30} {'Price':<10} {'% Change':<12} {'Result'}")
print("-" * 60)

for scenario_name, price in scenarios:
    pct_change = calculate_move_percentage(current_price, price)
    result = "HIGHER" if price > current_price else ("SAME" if price == current_price else "LOWER")
    print(f"{scenario_name:<30} ${price:<9.2f} {pct_change:>6.2f}%      {result}")

print()

# Key factors analysis
print("KEY FACTORS AFFECTING CVX (Dec 8-18)")
print("-" * 60)

factors = {
    "Bullish": [
        ("Fed rate cut expected (87-90% prob)", "Strong positive"),
        ("Santa Claus rally period", "Moderate positive"),
        ("Strong dividend story (4.5% yield)", "Moderate positive"),
        ("Near 200-day SMA support", "Moderate positive"),
        ("Geopolitical oil risks", "Mild positive"),
    ],
    "Bearish": [
        ("JPMorgan cut estimates (Dec 8)", "Strong negative"),
        ("Oil prices trending down", "Strong negative"),
        ("Weak technical momentum", "Moderate negative"),
        ("Already declined 1.48% on Dec 8", "Moderate negative"),
        ("Global oil oversupply", "Strong negative"),
        ("Weak demand outlook", "Moderate negative"),
        ("Price at resistance zone", "Moderate negative"),
    ],
    "Neutral/Mixed": [
        ("Earnings report ~Dec 11", "Could go either way"),
        ("S&P 500 near record highs", "Limited room for broad rally"),
    ]
}

for category, items in factors.items():
    print(f"\n{category.upper()}:")
    for factor, impact in items:
        print(f"  • {factor:<45} [{impact}]")

print("\n" + "=" * 60)

# Calculate probability weights
print("\nPROBABILITY ASSESSMENT")
print("-" * 60)

print("\nFactors pointing to LOWER price:")
print("  1. Analyst downgrade on Dec 8 (-0.43% immediate reaction)")
print("  2. Already down 1.48% on Dec 8")
print("  3. Oil fundamentals weak (oversupply, demand concerns)")
print("  4. Technical momentum bearish (RSI low-40s, downward Aroon)")
print("  5. Price near resistance, likely faces selling pressure")
print("  6. Goldman Sachs: oil prices under pressure through 2026")

print("\nFactors pointing to HIGHER price:")
print("  1. Fed rate cut highly likely (positive for equities)")
print("  2. Santa Claus rally seasonality")
print("  3. Near major 200-day SMA support (bounce potential)")
print("  4. Geopolitical risks could spike oil prices")

print("\nNeutral factors:")
print("  1. Earnings report could surprise either way")
print("  2. 10 days is short timeframe (high volatility possible)")

print("\n" + "=" * 60)
print("CONCLUSION")
print("-" * 60)
print("\nThe weight of evidence suggests:")
print("  • Strong negative momentum from analyst downgrade")
print("  • Weak oil market fundamentals")
print("  • Poor technical setup with bearish indicators")
print("  • Fed rate cut is positive but may be already priced in")
print("  • Stock closed DOWN on Dec 8 despite rate cut expectations")
print()
print("Base case: Slight LOWER or FLAT probability")
print("Best case: Fed boost pushes to low-$150s (minimal gain)")
print("Worst case: Breaks support, tests high-$140s")
print()
print("Risk: 10 days is short, high volatility possible")
print("=" * 60)
