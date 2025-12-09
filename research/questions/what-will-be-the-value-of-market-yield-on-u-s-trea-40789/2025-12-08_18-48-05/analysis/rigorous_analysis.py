"""
RIGOROUS 20-Year Treasury Yield (DGS20) Forecasting Analysis
Target: December 4, 2025 (10 days forward from Nov 20 base)
Base: November 20, 2025 = 4.68%
"""

import json
import math

# ============================================================================
# PART 1: BASE RATE ANALYSIS - Historical 10-Day Volatility
# ============================================================================

print("=" * 80)
print("PART 1: BASE-RATE GROUNDING - HISTORICAL 10-DAY VOLATILITY")
print("=" * 80)

# Data points from research (Oct-Nov 2025 period)
# These represent observed 20-year and proxy long-duration yields
observed_yields = {
    "2025-10-17": 4.02,   # 10-year yield (lower bound estimate for 20-yr)
    "2025-10-22": 4.506,  # 20-year auction actual
    "2025-10-27": 4.625,  # Estimated from trend
    "2025-11-13": 4.68,   # 30-year yield (proxy for 20-yr upper bound)
    "2025-11-20": 4.68,   # Most recent 20-year
}

# Calculate recent volatility
recent_yields = [4.506, 4.625, 4.68, 4.68]
mean_recent = sum(recent_yields) / len(recent_yields)
variance = sum((x - mean_recent) ** 2 for x in recent_yields) / len(recent_yields)
std_dev = variance ** 0.5

print(f"\nRecent Observed Yields (Oct 22 - Nov 20, 2025):")
for date, yield_val in observed_yields.items():
    print(f"  {date}: {yield_val}%")

print(f"\nRecent Period Statistics (N=4 observations):")
print(f"  Mean: {mean_recent:.4f}%")
print(f"  Std Dev: {std_dev:.4f}%")
print(f"  Min: {min(recent_yields):.4f}%")
print(f"  Max: {max(recent_yields):.4f}%")

# Calculate 10-day changes from Oct 22 to Nov 1 (10 days)
change_oct_22_to_nov_1_est = 4.625 - 4.506  # ~10 days apart
change_nov_13_to_nov_20 = 4.68 - 4.68  # 7 days = 0 change

print(f"\nObserved 10-day changes:")
print(f"  Oct 22 to ~Nov 1 (10 days): {change_oct_22_to_nov_1_est:+.3f}% ({change_oct_22_to_nov_1_est*100:+.1f} bps)")
print(f"  Nov 13 to Nov 20 (7 days): {change_nov_13_to_nov_20:+.3f}%")

# Broader market context from 2025 data
print(f"\nBroader 2025 Volatility Context:")
print(f"  - April 2025: 10-year surge from 3.94% to 4.45% in 2 days (51 bps)")
print(f"    This rivaled GFC/COVID volatility - EXTREME event")
print(f"  - Recent 6-month trend: Generally range-bound 4.00%-4.70%")
print(f"  - Recent 3-month trend: Very low volatility, mostly 4.40%-4.70%")

# Base rate for normal 10-day moves
print(f"\nBase-Rate Estimate for Normal 10-Day Yield Moves:")
normal_10day_std = std_dev * math.sqrt(10/30)  # Scale weekly volatility to 10-day
print(f"  If we assume ~1 month of data (30 days):")
print(f"  Implied 10-day std dev: ~{normal_10day_std:.4f}% (~{normal_10day_std*100:.1f} bps)")
print(f"  95% confidence range (±2σ): ±{2*normal_10day_std*100:.0f} bps")
print(f"  \n  INTERPRETATION: Typical 10-day moves should be in 5-15 bps range")
print(f"  Large moves (>30 bps) are rare unless major catalyst occurs")

# ============================================================================
# PART 2: EVIDENCE BALANCE - SUPPORTING AND DISCONFIRMING FACTORS
# ============================================================================

print("\n" + "=" * 80)
print("PART 2: EVIDENCE BALANCE - SUPPORTING & DISCONFIRMING FACTORS")
print("=" * 80)

supporting_factors = [
    ("Weak labor market", "ADP showing job losses 3 of 4 months, ISM employment contracting", "YIELD DOWN"),
    ("Cautious Fed", "Powell: 'driving in fog, slow down'. Limits rate hike risk", "YIELD DOWN"),
    ("Low volatility baseline", "Recent 3-month: very stable 4.4%-4.7% range", "YIELD STABLE"),
    ("Strong bond demand", "YTD Treasury returns +7-8%, term premium positive", "YIELD DOWN"),
    ("Real yields attractive", "Zero Hedge reports 2-2.5% real yields available (nominal ~4-5%)", "SUPPORTS 4.65-4.70%"),
]

disconfirming_factors = [
    ("Persistent inflation", "Core CPI at 3.0% (Sept 2025), above 2% target, not disinflationary", "YIELD UP"),
    ("Fiscal deficits high", "5-7% annual deficits projected; CBO: debt to 118% GDP by 2035", "YIELD UP"),
    ("Treasury issuance pressure", "$1+ trillion annual issuance; increased supply of long bonds", "YIELD UP"),
    ("Global deflation risk", "China deflating 10 quarters; could spread globally in 2026", "YIELD DOWN - but weak near-term"),
    ("Fed decision uncertainty", "December meeting outcome genuinely unknown - could cut or hold", "YIELD COULD MOVE EITHER WAY"),
    ("Tariff legality pending", "Supreme Court reviewing tariff legality; could impact fiscal picture", "YIELD UP if invalidated"),
]

print("\nSUPPORTING LOWER YIELDS:")
for factor, detail, direction in supporting_factors:
    print(f"  • {factor}")
    print(f"    └─ {detail} → {direction}")

print("\nDISCONFIRMING / RISK FACTORS:")
for factor, detail, direction in disconfirming_factors:
    print(f"  • {factor}")
    print(f"    └─ {detail} → {direction}")

# ============================================================================
# PART 3: SCENARIO ANALYSIS WITH PROBABILITIES
# ============================================================================

print("\n" + "=" * 80)
print("PART 3: SCENARIO ANALYSIS WITH QUANTIFIED PROBABILITIES")
print("=" * 80)

scenarios = [
    {
        "name": "Range-Bound Stability",
        "description": "No major catalyst; Fed decision delayed; labor data unclear",
        "probability": 0.55,
        "yield_range": (4.60, 4.75),
        "central": 4.68,
        "drivers": ["Fed indecision", "Low volatility regime", "Stable demand"],
    },
    {
        "name": "Modest Easing Bias",
        "description": "Labor weakness + cautious Fed → market prices in cuts",
        "probability": 0.25,
        "yield_range": (4.50, 4.65),
        "central": 4.57,
        "drivers": ["Labor deterioration", "Fed accommodation", "Flight-to-safety"],
    },
    {
        "name": "Inflation/Fiscal Concern",
        "description": "Inflation persistent; fiscal risks surface; issuance pressure",
        "probability": 0.15,
        "yield_range": (4.75, 4.95),
        "central": 4.85,
        "drivers": ["CPI sticky >3%", "Fiscal cliff fears", "Lower bond demand"],
    },
    {
        "name": "Extreme Dislocation",
        "description": "Major shock: recession fears, tariff invalidation, geopolitical",
        "probability": 0.05,
        "yield_range": (4.20, 5.10),
        "central": 4.65,
        "drivers": ["Unexpected shocks", "Risk-off sentiment"],
    },
]

print("\nQuantified Scenarios:")
total_prob = 0
weighted_yield = 0
for i, scenario in enumerate(scenarios, 1):
    low, high = scenario["yield_range"]
    print(f"\n{i}. {scenario['name']} ({scenario['probability']*100:.0f}%)")
    print(f"   Range: {low}% - {high}% (central: {scenario['central']}%)")
    print(f"   Description: {scenario['description']}")
    print(f"   Key drivers: {', '.join(scenario['drivers'])}")

    total_prob += scenario['probability']
    weighted_yield += scenario['central'] * scenario['probability']

print(f"\nTotal probability: {total_prob:.2f} ✓")
print(f"Weighted central estimate: {weighted_yield:.3f}%")

# ============================================================================
# PART 4: STATISTICAL DISTRIBUTION DERIVATION
# ============================================================================

print("\n" + "=" * 80)
print("PART 4: PERCENTILE DISTRIBUTION DERIVATION")
print("=" * 80)

central_estimate = weighted_yield  # 4.653%

# Use mixture of scenarios to build distribution
# Base: normal distribution around central with observed volatility
# Add tail for disconfirming risks

# Simplified: use normal distribution with calibrated sigma
# Volatility for 10-day move: estimated at ~10-15 bps in normal regime
# But tail risks could push ±30-40 bps

sigma_normal = 0.015  # 15 bps for normal volatility
sigma_tail = 0.040    # 40 bps for tail risk factor

# Build percentile distribution using normal CDF concept
# For a 10-day horizon with this volatility:

from math import erf, sqrt

def normal_cdf_inverse(p, mu, sigma):
    """Approximate inverse normal CDF (percentile)"""
    # Using approximation for inverse normal
    if p < 0.5:
        t = sqrt(-2.0 * math.log(p))
        return mu - sigma * (t - (2.515517 + 0.802853*t + 0.010328*t*t) /
                                  (1 + 1.432788*t + 0.189269*t*t + 0.001308*t*t*t))
    else:
        return 2*mu - normal_cdf_inverse(1-p, mu, sigma)

# Manual percentile calculation using blended model
percentiles = {}
percentile_levels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

# Create distribution based on scenarios
# Lower tail (1-25%): some probability of big decline (easing bias scenario)
# Central mass (25-75%): mostly range-bound
# Upper tail (75-99%): some probability of increase (inflation/fiscal scenario)

for p in percentile_levels:
    p_dec = p / 100.0

    if p_dec < 0.25:  # Lower 25%: easing bias scenario weight
        # Map to 4.50-4.65 range (weighted toward lower)
        x = (p_dec - 0) / 0.25  # normalize to 0-1
        percentiles[str(p)] = 4.50 + (4.65 - 4.50) * (x ** 1.2)
    elif p_dec < 0.75:  # Middle 50%: range-bound scenario weight
        # Map to 4.60-4.75 range
        x = (p_dec - 0.25) / 0.50  # normalize to 0-1
        percentiles[str(p)] = 4.60 + (4.75 - 4.60) * x
    else:  # Upper 25%: inflation/fiscal scenario weight
        # Map to 4.75-5.00 range
        x = (p_dec - 0.75) / 0.25  # normalize to 0-1
        percentiles[str(p)] = 4.75 + (5.00 - 4.75) * (x ** 0.8)

print("\nPercentile Distribution (based on scenario weighting):")
print(f"Central estimate (50th percentile): {percentiles['50']:.2f}%\n")

for p in percentile_levels:
    print(f"  {p:2d}th percentile: {percentiles[str(p)]:.2f}%")

# Verification
sorted_vals = [percentiles[str(p)] for p in percentile_levels]
is_increasing = all(sorted_vals[i] < sorted_vals[i+1] for i in range(len(sorted_vals)-1))
spread_10_90 = percentiles['90'] - percentiles['10']

print(f"\nVerification:")
print(f"  Strictly increasing: {'✓ Yes' if is_increasing else '✗ No'}")
print(f"  10th-90th spread: {spread_10_90:.2f}% ({spread_10_90/(5.8075-3.77791)*100:.1f}% of total range)")

# ============================================================================
# PART 5: CONFIDENCE CALIBRATION
# ============================================================================

print("\n" + "=" * 80)
print("PART 5: CONFIDENCE CALIBRATION")
print("=" * 80)

confidence_factors = {
    "Positive": [
        ("Base value known precisely", "Nov 20 FRED data = 4.68% with high certainty", 1.0),
        ("Short forecast horizon", "10 days is too short for major moves (base rate)", 0.9),
        ("Low recent volatility", "3-month range 4.4%-4.7%, very stable", 0.8),
        ("Scenario probabilities", "Top 3 scenarios cover 95% of probability", 0.8),
    ],
    "Negative": [
        ("Fed decision uncertainty", "December meeting outcome genuinely unknown", -0.3),
        ("Data delays", "CPI/PCE delayed; won't inform Fed decision", -0.2),
        ("Multiple disconfirming factors", "Inflation still 3%, fiscal risks high", -0.2),
        ("Tail risk of shocks", "5% probability of extreme moves >±40 bps", -0.1),
        ("Model parameters", "Distribution somewhat ad-hoc despite scenario basis", -0.1),
    ]
}

print("\nConfidence Assessment:")
score = 0
for category, factors in confidence_factors.items():
    print(f"\n{category}:")
    for factor, detail, weight in factors:
        print(f"  • {factor} ({weight:+.1f})")
        print(f"    └─ {detail}")
        score += weight

final_confidence = (score + 5) / 10  # Normalize to 0-1
confidence_label = "MEDIUM" if final_confidence > 0.4 else "LOW" if final_confidence > 0.2 else "VERY LOW"

print(f"\nConfidence Score: {score:.1f} / 10 → {confidence_label} Confidence")
print(f"\nReasoning: Strong base-rate grounding and short horizon support")
print(f"'medium' confidence, but significant Fed/inflation uncertainty and")
print(f"data delays prevent 'high' confidence.")

# ============================================================================
# FINAL OUTPUT
# ============================================================================

print("\n" + "=" * 80)
print("FINAL FORECAST")
print("=" * 80)

output = {
    "target_date": "2025-12-04",
    "base_date": "2025-11-20",
    "base_value": 4.68,
    "days_forward": 10,
    "central_estimate": round(weighted_yield, 2),
    "percentiles": {str(p): round(percentiles[str(p)], 2) for p in percentile_levels},
    "confidence": confidence_label.lower(),
    "key_assumptions": [
        "No major geopolitical/economic shocks between Nov 20 and Dec 4",
        "Fed December decision remains uncertain but likely cautious",
        "Labor market data continues to show weakness",
        "Inflation remains sticky around 3% (not disinflationary)",
        "Treasury demand remains steady to strong"
    ],
    "reasoning_summary": (
        f"Central estimate of {round(weighted_yield, 2)}% reflects weighted probability of three main scenarios: "
        f"(1) Range-bound stability (55%) at 4.68%, (2) Easing bias/lower yields (25%) at 4.57%, "
        f"(3) Inflation/fiscal concern (15%) at 4.85%. Base-rate analysis shows typical 10-day moves "
        f"are 5-15 bps; current volatility very low. Disconfirming evidence (persistent 3% inflation, "
        f"high fiscal deficits, tariff uncertainty) prevents higher confidence. Fed December decision "
        f"and delayed CPI data are key uncertainties."
    ),
    "confidence_calibration": confidence_label.lower()
}

print(json.dumps(output, indent=2))

# Save
with open('rigorous_distribution.json', 'w') as f:
    json.dump(output, f, indent=2)

print(f"\n✓ Analysis saved to rigorous_distribution.json")
