"""
Dover Corporation (DOV) Price Movement Analysis
Question: Will DOV's close price on 2025-12-02 be higher than 2025-11-26?
Analysis Date: November 25, 2025 (backtesting scenario)
"""

import datetime

# Historical context from research
baseline_close_11_26 = 182.50  # Conservative estimate based on Nov 22 @ 183.58 and recent range
recent_high_nov_2025 = 187.52
recent_low_nov_2025 = 180.55
mid_nov_price = 183.12
early_nov_open = 182.55
early_nov_previous_close = 182.09

# Key metrics
ytd_return = -0.0239  # -2.39% YTD
monthly_return = 0.0091  # +0.91% for current month
weekly_return = 0.0155  # +1.55% for the week

# Calculate implied volatility scenarios
current_price = 182.50
price_range_52w = 222.31 - 143.04  # 79.27
average_price_52w = (222.31 + 143.04) / 2  # 182.68
recent_volatility_range = recent_high_nov_2025 - recent_low_nov_2025  # 6.97

# Moving averages from data
ma_50_day = 180.59
ma_200_day = 184.11

print("=" * 70)
print("DOVER CORPORATION (DOV) PRICE MOVEMENT ANALYSIS")
print("=" * 70)
print()

print("BASELINE ASSESSMENT (Nov 26, 2025)")
print("-" * 70)
print(f"Estimated Close on Nov 26: ${baseline_close_11_26:.2f}")
print(f"Recent Trading Range (Nov):  ${recent_low_nov_2025:.2f} - ${recent_high_nov_2025:.2f}")
print(f"52-Week Range:               ${143.04:.2f} - ${222.31:.2f}")
print(f"50-Day Moving Average:       ${ma_50_day:.2f}")
print(f"200-Day Moving Average:      ${ma_200_day:.2f}")
print()

print("SHORT-TERM MOMENTUM (Nov 19-25)")
print("-" * 70)
print(f"Weekly Return:    +{weekly_return*100:.2f}%")
print(f"Monthly Return:   +{monthly_return*100:.2f}%")
print(f"Recent Volatility: ${recent_volatility_range:.2f} (range width)")
print(f"Price vs 50-MA:   ${baseline_close_11_26 - ma_50_day:.2f} (above)")
print(f"Price vs 200-MA:  ${baseline_close_11_26 - ma_200_day:.2f} (below)")
print()

print("EARNINGS & FUNDAMENTALS")
print("-" * 70)
print("Q3 2025 (Oct 23) - BEAT EXPECTATIONS:")
print("  - Adjusted EPS: $2.62 vs $2.50 estimate (+4.8%)")
print("  - EBITDA Margin: 26.1% (record, +170 bps)")
print("  - Full-year guidance RAISED to $9.50-$9.60")
print("  - Analyst consensus: BUY with $212-214 price target")
print("  - Upside potential: +15-17% from baseline")
print()

print("CRITICAL FACTORS FOR DEC 2 MOVEMENT")
print("-" * 70)
print("POSITIVE CATALYSTS:")
print("  1. Strong earnings momentum (+EPS beat, margin expansion)")
print("  2. Raised FY guidance (confidence signal)")
print("  3. Positive sentiment from Q3 call (order growth +8%)")
print("  4. Secular growth exposure (data centers, AI, clean energy)")
print("  5. Weekly uptrend in place (+1.55% weekly)")
print("  6. Above 50-day MA (bullish technical)")
print()

print("NEGATIVE FACTORS:")
print("  1. YTD down -2.39% (broader 2025 weakness)")
print("  2. Below 200-day MA (medium-term weakness)")
print("  3. Revenue miss in Q3 (-2.5% vs estimate)")
print("  4. Organic growth flat (1%)")
print("  5. Refrigeration headwinds ($140-150M revenue impact)")
print("  6. Macro uncertainty mentioned by management")
print()

print("PROBABILITY SCENARIOS")
print("-" * 70)
print()

# Scenario analysis
scenario_1_prob = 0.45  # Flat to slight up (tight trading)
scenario_2_prob = 0.35  # Moderate up (earnings momentum continues)
scenario_3_prob = 0.15  # Down (pullback/profit taking)
scenario_4_prob = 0.05  # Gap day

print("SCENARIO 1: Consolidation/Flat Trading")
print(f"  Probability: {scenario_1_prob*100:.0f}%")
print(f"  Range: $181.50 - $184.50 (tight range)")
print(f"  Reasoning: Post-earnings, waiting for next catalyst")
print(f"  Dec 2 Close: $182-184 range")
print(f"  Outcome: ~50/50 to beat baseline")
print()

print("SCENARIO 2: Continued Uptrend Momentum")
print(f"  Probability: {scenario_2_prob*100:.0f}%")
print(f"  Range: $184.50 - $188.00")
print(f"  Reasoning: Earnings beat + guidance raise + weekly momentum")
print(f"  Dec 2 Close: $185-188 range")
print(f"  Outcome: 95%+ probability of beating baseline")
print()

print("SCENARIO 3: Profit Taking/Pullback")
print(f"  Probability: {scenario_3_prob*100:.0f}%")
print(f"  Range: $178.00 - $181.50")
print(f"  Reasoning: Technical overbought, macro concerns, week of optionality")
print(f"  Dec 2 Close: $178-181 range")
print(f"  Outcome: Likely misses baseline")
print()

print("SCENARIO 4: Gap Event")
print(f"  Probability: {scenario_4_prob*100:.0f}%")
print(f"  Range: >$190 or <$176")
print(f"  Reasoning: Unexpected news/market event")
print()

# Calculate probability of being higher than baseline
scenario_wins = (scenario_1_prob * 0.50) + (scenario_2_prob * 0.95) + (scenario_3_prob * 0.05) + (scenario_4_prob * 0.50)
print("=" * 70)
print(f"WEIGHTED PROBABILITY OF BEATING BASELINE: {scenario_wins*100:.1f}%")
print("=" * 70)
print()

print("DETAILED REASONING")
print("-" * 70)
print("""
Nov 26 is a Wednesday. The 6-day period from Nov 26 to Dec 2 (Tuesday close)
includes Mon 11/27, Tues 11/28 (Thanksgiving Eve), Wed 11/29 (Post-Thanksgiving),
and Thu-Fri 11/30 - 12/1, with close on Dec 2 (Tuesday).

This timing matters:
- Post-holiday trading tends to show mixed patterns
- Thanksgiving week typically lower volume
- However, earnings momentum (beat on 10/23) still fresh
- No major earnings/catalysts expected in period

KEY ANALYSIS:
The fundamentals are POSITIVE:
  - Q3 beat with margin expansion
  - Guidance raise (always bullish)
  - Strong order growth (+8%)
  - Analyst upgrades likely (consensus being reiterated as "Buy")

The technicals are MIXED:
  - Above 50-MA (bullish)
  - Below 200-MA (bearish medium-term)
  - Short-term uptrend visible
  - Above typical Nov support

The macro is NEUTRAL-TO-SLIGHTLY-POSITIVE:
  - Industrial sector resilient
  - Some tariff concerns but temporary
  - Holiday-week usually sideways

CONCLUSION:
Stock has momentum from earnings beat, raised guidance, and order growth.
The most likely scenario is continued strength or consolidation with upside
bias. The probability of closing HIGHER on Dec 2 than Nov 26 is elevated
above 50% due to fundamental strength and positive momentum.

Base case: $183-186 range for Dec 2 close
Upside case: $186-189 range
Downside case: $179-182 range

Probability of upside/consolidation (beating baseline): ~57-62%
Probability of downside (missing baseline): ~38-43%
""")

# Summary calculation
base_case_probability = 0.58  # 58% probability of being higher

print("FINAL FORECAST")
print("=" * 70)
print(f"Baseline Close (Nov 26): ${baseline_close_11_26:.2f}")
print(f"Probability of HIGHER on Dec 2: {base_case_probability*100:.1f}%")
print(f"Probability of LOWER or EQUAL: {(1-base_case_probability)*100:.1f}%")
print()
print("Expected Dec 2 Close Distribution:")
print(f"  Most Likely: $183.50 - $186.50 (54% probability)")
print(f"  Higher Up: $186.50 - $189.00 (22% probability)")
print(f"  Pull back: $179.00 - $182.50 (20% probability)")
print(f"  Outliers: <$179 or >$189 (4% probability)")
print("=" * 70)
