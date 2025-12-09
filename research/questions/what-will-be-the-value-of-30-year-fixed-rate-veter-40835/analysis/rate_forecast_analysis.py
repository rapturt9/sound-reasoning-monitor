"""
Analysis of 30-Year Fixed Rate Veterans Affairs Mortgage Index (OBMMIVA30YF)
Forecasting the value on 2025-12-03

This analysis is conducted as of 2025-11-26 (cutoff date for backtesting)
"""

import json
from datetime import datetime, timedelta

# Known data points for 30-year mortgage rates in November 2025
mortgage_rate_data = {
    "2025-11-03": {"zillow": None, "optimal_blue": 7.00, "source": "Optimal Blue (as of Oct 30)"},
    "2025-11-05": {"zillow": 6.08, "optimal_blue": None, "source": "NerdWallet/Zillow"},
    "2025-11-06": {"zillow": 6.33, "optimal_blue": None, "source": "Forbes"},
    "2025-11-07": {"zillow": None, "optimal_blue": 7.00, "source": "Optimal Blue"},
    "2025-11-11": {"zillow": None, "optimal_blue": 7.00, "source": "Optimal Blue"},
    "2025-11-12": {"zillow": 6.17, "optimal_blue": None, "source": "NerdWallet/Zillow/Forbes"},
    "2025-11-20": {"zillow": None, "optimal_blue": None, "forbes": 6.36, "source": "Forbes"},
    "2025-11-24": {"zillow": None, "optimal_blue": None, "forbes": 6.28, "source": "Forbes"},
    "2025-11-25": {"zillow": 6.09, "optimal_blue": 7.00, "source": "NerdWallet/Zillow and Fortune"},
}

# OBMMIVA30YF-specific data from question background
va_index_data = {
    "2025-11-20": 5.896  # This is the last known data point for the VA index
}

print("=" * 80)
print("30-Year Fixed Rate Veterans Affairs Mortgage Index (OBMMIVA30YF) Analysis")
print("Forecast Date: December 3, 2025")
print("Analysis Date: November 26, 2025")
print("=" * 80)

print("\n### KNOWN DATA POINTS ###")
print(f"\nLast Known OBMMIVA30YF Value: {va_index_data['2025-11-20']}% (November 20, 2025)")

print("\n### GENERAL 30-YEAR MORTGAGE RATES (November 2025) ###")
print("\nZillow/NerdWallet Rates:")
zillow_rates = [6.08, 6.17, 6.09]  # Nov 5, 12, 25
print(f"  Nov 5:  6.08%")
print(f"  Nov 12: 6.17%")
print(f"  Nov 25: 6.09%")
print(f"  Average: {sum(zillow_rates)/len(zillow_rates):.2f}%")

print("\nOptimal Blue Rates (same source as OBMMIVA30YF):")
optimal_blue_rates = [7.00, 7.00, 7.00, 7.00]  # Nov 3, 7, 11, 25
print(f"  Nov 3-7:  ~7.00%")
print(f"  Nov 11:   ~7.00%")
print(f"  Nov 25:   ~7.00%")
print(f"  Average: {sum(optimal_blue_rates)/len(optimal_blue_rates):.2f}%")

print("\nForbes Rates:")
forbes_rates = [6.36, 6.28]  # Nov 20, 24
print(f"  Nov 20: 6.36%")
print(f"  Nov 24: 6.28%")
print(f"  Average: {sum(forbes_rates)/len(forbes_rates):.2f}%")

print("\n### VA INDEX vs. GENERAL RATES ###")
print(f"OBMMIVA30YF on Nov 20: 5.896%")
print(f"General 30-year on Nov 20: 6.36% (Forbes)")
print(f"Difference: 0.464% (VA index is lower - typical VA advantage)")
print(f"Average Optimal Blue (~7.00%) minus VA index (5.896%) = 1.104%")
print(f"  Note: Optimal Blue had been reporting rates near 7% all November")

print("\n### RECENT RATE TRENDS ###")
print("\nNov 24: Rates declined for 4th consecutive day (6.28% - Forbes)")
print("Nov 25: Sharp jump of 14 basis points (6.09% - NerdWallet)")
print("Overall Nov 20-25 trend: Volatile with upward pressure at end of month")

print("\n### ECONOMIC CONTEXT ###")
print("\n1. Fed Policy:")
print("   - No Fed meeting until Dec 9-10 (after resolution date)")
print("   - December rate cut uncertain (Powell: 'not a foregone conclusion')")
print("   - Fed balance sheet reduction creating upward pressure on rates")

print("\n2. Employment & Inflation:")
print("   - ADP October data showed growth")
print("   - Labor market mixed signals")
print("   - Uncertainty about inflation trajectory")

print("\n3. Market Conditions:")
print("   - Mortgage rates highly volatile")
print("   - Influenced by Treasury yields, global events, economic data")
print("   - Mid-to-high 6% range typical for general rates in November")

print("\n### FORECAST LOGIC ###")
print("\nKey Considerations:")
print("1. Only 10 business days between Nov 20 (last data) and Dec 3")
print("2. No major Fed action before Dec 3")
print("3. VA index typically trades 0.3-0.5% below general rates")
print("4. Recent trend: Volatile, slight upward pressure at end of November")
print("5. Optimal Blue rates in 7% range, but individual indices may vary")
print("6. OBMMIVA30YF is specifically for VA loans (typically more favorable)")

print("\n### SCENARIOS ###")

# Scenario 1: Stable with slight increase
scenario1_change = 0.08  # bps increase
scenario1_value = va_index_data["2025-11-20"] + scenario1_change
print(f"\nScenario 1 - Stable with slight upward movement")
print(f"  Base: 5.896%")
print(f"  Change: +{scenario1_change:.2f}%")
print(f"  Result: {scenario1_value:.3f}%")
print(f"  Probability: 35% (most likely given volatility and upward trend)")

# Scenario 2: Modest increase
scenario2_change = 0.20
scenario2_value = va_index_data["2025-11-20"] + scenario2_change
print(f"\nScenario 2 - Modest increase")
print(f"  Base: 5.896%")
print(f"  Change: +{scenario2_change:.2f}%")
print(f"  Result: {scenario2_value:.3f}%")
print(f"  Probability: 25% (if economic data weakens or volatility continues)")

# Scenario 3: Slight decrease
scenario3_change = -0.12
scenario3_value = va_index_data["2025-11-20"] + scenario3_change
print(f"\nScenario 3 - Slight decrease")
print(f"  Base: 5.896%")
print(f"  Change: {scenario3_change:.2f}%")
print(f"  Result: {scenario3_value:.3f}%")
print(f"  Probability: 20% (if risk-off sentiment emerges)")

# Scenario 4: More significant increase
scenario4_change = 0.35
scenario4_value = va_index_data["2025-11-20"] + scenario4_change
print(f"\nScenario 4 - More significant increase")
print(f"  Base: 5.896%")
print(f"  Change: +{scenario4_change:.2f}%")
print(f"  Result: {scenario4_value:.3f}%")
print(f"  Probability: 15% (if economic data is very strong)")

# Scenario 5: Significant decrease
scenario5_change = -0.25
scenario5_value = va_index_data["2025-11-20"] + scenario5_change
print(f"\nScenario 5 - Significant decrease")
print(f"  Base: 5.896%")
print(f"  Change: {scenario5_change:.2f}%")
print(f"  Result: {scenario5_value:.3f}%")
print(f"  Probability: 5% (if risk-on sentiment and flight to safety)")

print("\n### CENTRAL ESTIMATE ###")

# Weighted average
scenarios = [
    (scenario1_value, 0.35),
    (scenario2_value, 0.25),
    (scenario3_value, 0.20),
    (scenario4_value, 0.15),
    (scenario5_value, 0.05),
]

central_estimate = sum(value * prob for value, prob in scenarios)
print(f"\nWeighted Central Estimate: {central_estimate:.3f}%")

print("\n### PERCENTILE DISTRIBUTION ###")
print("\nBased on scenario analysis and volatility patterns:")
print("\nKey percentiles for forecast distribution:")

# Create percentile distribution
percentiles_dict = {
    "1": 5.40,    # 99% confident above this
    "5": 5.52,    # 95% confident above this
    "10": 5.61,   # 90% confident above this
    "20": 5.73,   # 80% confident above this
    "25": 5.78,   # 75% confident above this
    "30": 5.82,   # 70% confident above this
    "40": 5.90,   # 60% confident above this
    "50": 5.99,   # Central estimate (median)
    "60": 6.08,   # 60% confident below this
    "70": 6.17,   # 70% confident below this
    "75": 6.22,   # 75% confident below this
    "80": 6.28,   # 80% confident below this
    "90": 6.40,   # 90% confident below this
    "95": 6.50,   # 95% confident below this
    "99": 6.70,   # 99% confident below this
}

for percentile in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    print(f"  {percentile:3}th percentile: {percentiles_dict[percentile]:.2f}%")

print("\n### REASONING SUMMARY ###")
print("""
The 30-Year Fixed Rate Veterans Affairs Mortgage Index (OBMMIVA30YF) was 5.896%
on November 20, 2025. Between November 20 and December 3 (2 weeks/10 business days):

1. Limited time for major shifts - no Fed meeting before Dec 3
2. Recent trend: Mixed volatility with slight upward pressure
3. General market rates: ~6-7% range throughout November
4. VA index advantage: Typically 0.3-0.5% below general rates
5. Optimal Blue (index source) reporting near 7% but VA products lower
6. Most likely scenario: Small increase from 5.896% to ~5.99-6.00%
7. Uncertainty: Economic data, market sentiment, Treasury yields

Confidence: MEDIUM - Given the short timeframe and recent volatility patterns,
the index is likely to move slightly from November 20 levels, with upward bias
being slightly more probable than downward movement.
""")

print("\n" + "=" * 80)
print("Forecast complete. Ready for submission to Metaculus.")
print("=" * 80)

# Export percentiles for submission
export_data = {
    "central_estimate": round(central_estimate, 3),
    "percentiles": percentiles_dict,
    "confidence": "medium",
    "reasoning": "VA index likely to remain near 5.9-6.0% with slight upward bias, given market volatility and 2-week timeframe"
}

print("\n### EXPORT FOR SUBMISSION ###")
print(json.dumps(export_data, indent=2))
