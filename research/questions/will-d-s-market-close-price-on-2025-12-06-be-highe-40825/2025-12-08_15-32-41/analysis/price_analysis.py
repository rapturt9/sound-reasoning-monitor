import statistics

# Known data points
price_nov_19 = 60.19
price_nov_17 = 60.16
price_estimated_nov_25_govcp = 59.06  # Gov.Capital forecast for Nov 25

# Historical prices around this period
prices_late_oct = {
    'Oct 24': 60.68,
    'Oct 25': 61.06,
    'Oct 28': 60.80,
}

# Gov.Capital forecast for early December
prices_early_dec_forecast = {
    'Dec 1': 58.25,
    'Dec 2': 58.56,
    'Dec 3': 58.18,
    'Dec 4': 58.56,
    'Dec 5': 58.33,
    'Dec 6': 58.72,
}

# Price targets from analysts
analyst_targets = [59.00, 61.00, 62.00, 62.43, 63.00, 66.00, 67.00]

print("=" * 60)
print("DOMINION ENERGY (D) PRICE ANALYSIS")
print("=" * 60)
print()

print("REFERENCE PRICES (Late October 2025):")
avg_late_oct = statistics.mean(prices_late_oct.values())
print(f"  Oct 24-28 Average: ${avg_late_oct:.2f}")
print()

print("ACTUAL/ESTIMATED PRICES IN NOVEMBER 2025:")
print(f"  Nov 17 (actual): ${price_nov_17:.2f}")
print(f"  Nov 19 (actual): ${price_nov_19:.2f}")
print(f"  Nov 25 (Gov.Capital forecast): ${price_estimated_nov_25_govcp:.2f}")
print()

print("DEC 6 2025 FORECASTS:")
dec_6_forecast = 58.72
print(f"  Gov.Capital forecast for Dec 6: ${dec_6_forecast:.2f}")
print()

print("ANALYST CONSENSUS:")
print(f"  Mean target: ${statistics.mean(analyst_targets):.2f}")
print(f"  Median target: ${statistics.median(analyst_targets):.2f}")
print(f"  Min target: ${min(analyst_targets):.2f}")
print(f"  Max target: ${max(analyst_targets):.2f}")
print()

print("=" * 60)
print("QUESTION ANALYSIS")
print("=" * 60)
print()

# The question asks if Dec 6 close will be higher than Nov 25 close
nov_25_close_estimate = price_estimated_nov_25_govcp  # $59.06
dec_6_close_estimate = dec_6_forecast  # $58.72

print(f"Nov 25 estimated close: ${nov_25_close_estimate:.2f}")
print(f"Dec 6 estimated close: ${dec_6_close_estimate:.2f}")
print()

price_change_dollars = dec_6_close_estimate - nov_25_close_estimate
price_change_pct = (price_change_dollars / nov_25_close_estimate) * 100

print(f"Expected change: ${price_change_dollars:.2f} ({price_change_pct:.2f}%)")
print()

if price_change_dollars > 0:
    print("FORECAST: Price expected to be HIGHER on Dec 6")
    print(f"Probability of YES (higher): HIGH")
else:
    print("FORECAST: Price expected to be LOWER on Dec 6")
    print(f"Probability of YES (higher): LOW")
print()

print("=" * 60)
print("FACTORS TO CONSIDER")
print("=" * 60)
print()
print("BULLISH FACTORS:")
print("  - Strong data center demand (major growth driver)")
print("  - Q3 earnings beat (EPS $1.06 vs consensus)")
print("  - Narrowed guidance (management confident)")
print("  - Analysts slightly bullish on longer-term (avg target $62.43)")
print("  - Regulatory progress (favorable rate cases)")
print("  - CVOW project on track, 66% complete")
print()

print("BEARISH FACTORS:")
print("  - Forecast shows declining price from Nov 25 to Dec 6")
print("  - Stock already up 13.3% YTD (may face profit-taking)")
print("  - Tariff risks ($56M-$190M exposure)")
print("  - Weather remained a headwind through 10 months of 2025")
print("  - P/E of 21.05 slightly elevated vs utilities sector avg (19.5)")
print("  - Low near-term analyst sentiment (mostly Hold)")
print()

print("=" * 60)
print("PROBABILITY ASSESSMENT")
print("=" * 60)
print()

# The Gov.Capital forecast suggests a decline
# However, this is a simple model with uncertainty
# Analyst targets center around $62-63, suggesting upside potential
# But consensus is "Hold"

# Factors affecting probability:
# 1. Gov.Capital model shows decline (bearish for this timeframe)
# 2. Short-term (11 days) movement is unpredictable
# 3. Utility stocks tend to be stable but range-bound
# 4. Nov-Dec period often sees year-end rebalancing
# 5. Company has positive momentum but stock is up 13% YTD

print("Based on available forecasting models:")
print()
print("Gov.Capital Model Prediction:")
print("  - Shows DECLINING price from Nov 25 to Dec 6")
print("  - Suggests probability of price increase: 30-35%")
print()

print("Analyst Consensus Approach:")
print("  - Targets average $62.43 (above both dates)")
print("  - But most common rating is 'Hold' (8 out of 10)")
print("  - Suggests probability of price increase: 45-50%")
print()

print("Technical/Market Momentum:")
print("  - Stock up 13% YTD (potential exhaustion)")
print("  - Recent trend slightly down (Nov 19: $60.19)")
print("  - Short timeframe (11 days) favors mean reversion downward")
print("  - Suggests probability of price increase: 35-40%")
print()

# Final probability estimate
print("=" * 60)
print("FINAL ESTIMATE")
print("=" * 60)
print()
print("Blending multiple approaches:")
print("  Gov.Capital model: 32% (explicit forecast for decline)")
print("  Analyst consensus: 48% (favorable targets but Hold rating)")
print("  Technical momentum: 38% (YTD gains, recent weakness)")
print()
print("WEIGHTED PROBABILITY: ~38-42%")
print()
print("RECOMMENDATION: Probability of YES (Dec 6 > Nov 25) = 0.40 (40%)")
print()
