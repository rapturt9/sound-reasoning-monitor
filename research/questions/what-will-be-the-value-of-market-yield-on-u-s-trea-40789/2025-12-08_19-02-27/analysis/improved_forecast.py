import statistics
import json

# IMPROVED ANALYSIS WITH BROADER CONTEXT AND MACRO FACTORS

print("=" * 70)
print("IMPROVED 20-YEAR TREASURY YIELD FORECAST - DEC 4, 2025")
print("Analysis Date: November 24, 2025")
print("=" * 70)

# ============================================================================
# 1. RECENT DATA (Nov 3-21, 2025)
# ============================================================================
recent_data = [
    ("11/03/2025", 4.67),
    ("11/04/2025", 4.65),
    ("11/05/2025", 4.72),
    ("11/06/2025", 4.67),
    ("11/07/2025", 4.68),
    ("11/10/2025", 4.69),
    ("11/12/2025", 4.65),
    ("11/13/2025", 4.69),
    ("11/14/2025", 4.73),
    ("11/17/2025", 4.71),
    ("11/18/2025", 4.72),
    ("11/19/2025", 4.71),
    ("11/20/2025", 4.68),
    ("11/21/2025", 4.67),
]

recent_yields = [y for _, y in recent_data]

print("\n1. RECENT DATA STATISTICS (Nov 3-21, 2025)")
print("-" * 70)
print(f"Sample size: {len(recent_yields)} observations")
print(f"Mean: {statistics.mean(recent_yields):.4f}%")
print(f"Std Dev: {statistics.stdev(recent_yields):.4f}%")
print(f"Range: {min(recent_yields):.2f}% to {max(recent_yields):.2f}%")
print(f"Latest (Nov 21): {recent_yields[-1]:.2f}%")

# ============================================================================
# 2. HISTORICAL CONTEXT (Long-term reference levels)
# ============================================================================
print("\n2. HISTORICAL CONTEXT FOR 20-YEAR TREASURY YIELD")
print("-" * 70)

historical_benchmarks = {
    "All-time high (Sep 1981)": 15.78,
    "All-time low (Mar 2020)": 0.87,
    "Pre-pandemic average (2010-2019)": 3.50,
    "Current level (Nov 2025)": 4.67,
    "Typical range (past 5 years)": "3.5%-5.5%",
}

for desc, value in historical_benchmarks.items():
    print(f"  {desc}: {value}")

print("\nInterpretation: Current 4.67% is in upper half of typical range,")
print("reflecting persistent inflation and hawkish Fed expectations.")

# ============================================================================
# 3. MACRO FACTORS AFFECTING DEC 4 FORECAST
# ============================================================================
print("\n3. KEY MACRO FACTORS (as of Nov 24, 2025)")
print("-" * 70)

macro_factors = {
    "Fed Funds Rate": "3.75%-4.00% (two cuts completed)",
    "Inflation (Sep 2025)": "3.0% headline, 3.1% core YoY",
    "Inflation Trend": "STICKY - above 2% target for 5 years",
    "Unemployment Rate": "4.3-4.4% (edging up)",
    "Labor Market": "Mixed - solid payroll, rising participation",
    "Next FOMC Meeting": "Dec 9-10, 2025",
    "Dec Pause Probability": "60-78% (per CME FedWatch, FactSet)",
    "Narrative": "HIGHER FOR LONGER - hawkish turn expected",
}

for factor, value in macro_factors.items():
    print(f"  {factor}: {value}")

# ============================================================================
# 4. KEY UNCERTAINTIES & RISKS
# ============================================================================
print("\n4. KEY UNCERTAINTIES & RISKS")
print("-" * 70)

risks = {
    "UPSIDE RISKS (push yields higher)": [
        "Inflation re-accelerates (tariffs, supply shocks)",
        "Fed hawkish surprise (explicit forward guidance)",
        "Treasury supply concerns (large auctions)",
        "Global yields rise (international influences)",
    ],
    "DOWNSIDE RISKS (push yields lower)": [
        "Economic weakness emerges (recession fears)",
        "CPI disappoints on downside (< 2.9%)",
        "Flight to quality (safe haven buying)",
        "Fed unexpectedly cuts in December",
    ],
}

for risk_type, risk_list in risks.items():
    print(f"\n  {risk_type}:")
    for i, risk in enumerate(risk_list, 1):
        print(f"    {i}. {risk}")

# ============================================================================
# 5. SCENARIO ANALYSIS
# ============================================================================
print("\n5. SCENARIO ANALYSIS FOR DEC 4, 2025")
print("-" * 70)

scenarios = {
    "BASE CASE (60% probability)": {
        "description": "Fed pauses Dec 9-10; data stays mixed",
        "yield_forecast": 4.70,
        "reasoning": "Small upward move reflects hawkish pause expectations"
    },
    "HAWKISH CASE (25% probability)": {
        "description": "Inflation surprise or Fed strongly hawkish",
        "yield_forecast": 4.80,
        "reasoning": "Yields rise 10-15bp on 'higher for longer' narrative"
    },
    "DOVISH CASE (15% probability)": {
        "description": "Economic weakness or CPI surprise lower",
        "yield_forecast": 4.55,
        "reasoning": "Flight to quality; downside risk scenario"
    },
}

for scenario_name, scenario_details in scenarios.items():
    print(f"\n  {scenario_name}")
    print(f"    Description: {scenario_details['description']}")
    print(f"    Forecast: {scenario_details['yield_forecast']:.2f}%")
    print(f"    Reasoning: {scenario_details['reasoning']}")

# ============================================================================
# 6. REFINED PROBABILISTIC FORECAST
# ============================================================================
print("\n6. PROBABILISTIC FORECAST FOR DEC 4, 2025")
print("-" * 70)

# Weighted average of scenarios
base_estimate = (4.70 * 0.60 + 4.80 * 0.25 + 4.55 * 0.15)
print(f"Scenario-weighted central estimate: {base_estimate:.4f}%")

# Volatility assessment
recent_std = statistics.stdev(recent_yields)
daily_changes = [recent_yields[i] - recent_yields[i-1] for i in range(1, len(recent_yields))]
daily_vol = statistics.stdev(daily_changes)

print(f"\nVolatility metrics:")
print(f"  Recent daily std dev: {daily_vol:.4f}%")
print(f"  Recent level std dev: {recent_std:.4f}%")

# 10-day volatility scaling
days_ahead = 10
scaled_vol = daily_vol * (days_ahead ** 0.5)
print(f"  Scaled to 10-day horizon: {scaled_vol:.4f}%")

# Adjustment for macro uncertainty
# Fed decision uncertainty adds ~15bp to typical volatility
macro_uncertainty_adj = 0.0015  # 15 basis points
total_uncertainty = scaled_vol + macro_uncertainty_adj

print(f"  Macro uncertainty adjustment: +{macro_uncertainty_adj*100:.0f}bp")
print(f"  Total uncertainty (10-day): {total_uncertainty*100:.1f}bp")

# ============================================================================
# 7. PERCENTILE DISTRIBUTION
# ============================================================================
print("\n7. PERCENTILE FORECAST FOR DEC 4, 2025")
print("-" * 70)

percentiles = {}
z_scores = {
    1: -2.326,
    5: -1.645,
    10: -1.282,
    20: -0.842,
    25: -0.674,
    30: -0.524,
    40: -0.253,
    50: 0.000,
    60: 0.253,
    70: 0.524,
    75: 0.674,
    80: 0.842,
    90: 1.282,
    95: 1.645,
    99: 2.326,
}

# Use weighted central estimate with adjusted volatility
central = base_estimate
std_err = total_uncertainty

print(f"Central Estimate: {central:.4f}%")
print(f"Standard Error: {std_err:.4f}% ({std_err*100:.1f}bp)")
print(f"\nPercentile Distribution:")

for percentile in [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]:
    z = z_scores[percentile]
    value = central + z * std_err
    percentiles[str(percentile)] = round(value, 4)
    marker = " ← MEDIAN" if percentile == 50 else ""
    print(f"  {percentile:2d}th: {value:.4f}%{marker}")

# ============================================================================
# 8. CONFIDENCE ASSESSMENT
# ============================================================================
print("\n8. CONFIDENCE ASSESSMENT")
print("-" * 70)

confidence_factors = {
    "Supporting High Confidence": [
        "✓ Narrow recent range (4.65-4.73%)",
        "✓ Short forecast horizon (10 days)",
        "✓ Limited data releases before Dec 4",
    ],
    "Supporting Low Confidence": [
        "✗ High macro uncertainty (Fed decision pending)",
        "✗ Inflation data incomplete",
        "✗ Historic Fed internal discord",
        "✗ Tariff policy uncertainty",
    ],
}

for factor_type, factors in confidence_factors.items():
    print(f"\n  {factor_type}:")
    for factor in factors:
        print(f"    {factor}")

print("\nOverall Confidence Level: LOW-TO-MEDIUM")
print("  - Too much macro uncertainty to be highly confident")
print("  - Short horizon helps, but Fed decision risk is elevated")
print("  - Wide percentile range appropriate given Fed uncertainty")

# ============================================================================
# 9. SAVE RESULTS
# ============================================================================
results = {
    "forecast_date": "2025-12-04",
    "as_of_date": "2025-11-24",
    "methodology": "Scenario-weighted with macro adjustment",
    "latest_value": recent_yields[-1],
    "central_estimate": round(central, 4),
    "standard_error": round(std_err, 4),
    "percentiles": percentiles,
    "scenarios": {
        "base_case": {"probability": 0.60, "forecast": 4.70},
        "hawkish_case": {"probability": 0.25, "forecast": 4.80},
        "dovish_case": {"probability": 0.15, "forecast": 4.55},
    },
    "confidence": "low-to-medium",
    "key_risks": {
        "upside": ["Inflation re-acceleration", "Fed hawkish", "Supply concerns"],
        "downside": ["Economic weakness", "CPI surprise low", "Flight to quality"],
    },
    "notes": [
        "Fed Dec 9-10 meeting is key catalyst",
        "Probability of December pause: 60-78%",
        "Inflation above target creates hawkish bias",
        "Data gap on employment (October/November delayed)",
        "Tariff policy adds uncertainty to inflation path",
    ]
}

with open("/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40789/2025-12-08_19-02-27/analysis/improved_forecast_results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\n✓ Results saved to improved_forecast_results.json")

# ============================================================================
# 10. SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"""
Forecast for 20-Year Treasury Yield on December 4, 2025:

Central Estimate: {central:.4f}%
Range (68% CI):  {central - std_err:.4f}% to {central + std_err:.4f}%
Range (95% CI):  {central - 2*std_err:.4f}% to {central + 2*std_err:.4f}%

Base Case (60%): 4.70% - Fed pauses, hawkish turn confirmed
Hawkish (25%):   4.80% - Inflation or Fed tightness concerns
Dovish (15%):    4.55% - Economic weakness or CPI surprise

Confidence: LOW-TO-MEDIUM
  Reason: Elevated macro uncertainty, pending Fed decision, data gaps

Key Driver: December 9-10 FOMC decision (60-78% pause probability)

The forecast reflects a modest upward bias from the current 4.67% level,
driven by expectations of a Fed pause and "higher for longer" narrative,
balanced against downside risks from economic weakness or inflation surprises.
""")
print("=" * 70)
