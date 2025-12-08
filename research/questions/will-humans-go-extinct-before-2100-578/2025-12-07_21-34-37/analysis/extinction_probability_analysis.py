"""
Analysis of human extinction risk probability before 2100

Based on pre-November 12, 2017 research and expert assessments.
"""

import json

# Key data points from pre-2017 research
estimates = {
    "sandberg_bostrom_2008": {
        "source": "GCR Conference Survey at Oxford",
        "median": 0.19,
        "note": "Selection bias - only high-risk experts"
    },
    "leslie_1996": {
        "source": "Leslie (1996)",
        "per_century": 0.06,
        "note": "Over 5 centuries"
    },
    "fhi_ai_risk_2008": {
        "source": "FHI Survey on superintelligence",
        "probability": 0.05,
        "note": "Superintelligence leads to extinction by 2100"
    },
    "natural_background": {
        "source": "Inference from historical survival",
        "max_probability": 0.01,
        "note": "Much less than 1% from purely natural causes"
    }
}

print("=" * 70)
print("HUMAN EXTINCTION RISK ANALYSIS (Pre-November 2017)")
print("=" * 70)

print("\n## Key Expert Estimates:\n")
for key, data in estimates.items():
    print(f"**{key}**")
    print(f"  Source: {data['source']}")
    if 'median' in data:
        print(f"  Median: {data['median']:.1%}")
    elif 'probability' in data:
        print(f"  Probability: {data['probability']:.1%}")
    elif 'per_century' in data:
        print(f"  Per century: {data['per_century']:.1%}")
    elif 'max_probability' in data:
        print(f"  Max probability: {data['max_probability']:.1%}")
    if 'note' in data:
        print(f"  Note: {data['note']}")
    print()

# Analysis of selection bias in Sandberg & Bostrom
print("=" * 70)
print("SELECTION BIAS ADJUSTMENT")
print("=" * 70)

sb_raw = 0.19  # 19% from survey
print(f"\nRaw Sandberg & Bostrom estimate: {sb_raw:.1%}")
print("\nSelection bias considerations:")
print("- Survey sampled ONLY experts attending GCR conferences")
print("- These experts self-select for believing high extinction risk")
print("- True population mean is likely LOWER than 19%")
print("\nAdjustment reasoning:")
print("- If surveyed experts represent 75th-90th percentile of belief distribution")
print("- General expert/academic consensus more like 30-50% of that value")
print("- Rough adjustment: multiply by 0.4-0.6 factor")

# Conservative adjustments
conservative_low = sb_raw * 0.4
conservative_mid = sb_raw * 0.5
conservative_high = sb_raw * 0.6

print(f"\nAdjusted estimates:")
print(f"  Conservative (40% of raw): {conservative_low:.1%}")
print(f"  Mid-range (50% of raw):    {conservative_mid:.1%}")
print(f"  High-end (60% of raw):     {conservative_high:.1%}")

# Risk aggregation
print("\n" + "=" * 70)
print("RISK AGGREGATION BY CATEGORY")
print("=" * 70)

risks = {
    "AI/AGI": {
        "low": 0.02,
        "mid": 0.05,
        "high": 0.10,
        "reasoning": "Superintelligence risk, 5% in FHI survey"
    },
    "Engineered Pandemics": {
        "low": 0.01,
        "mid": 0.03,
        "high": 0.07,
        "reasoning": "Increasing biotech capabilities, potentially higher than natural pandemics"
    },
    "Nuclear War": {
        "low": 0.01,
        "mid": 0.02,
        "high": 0.05,
        "reasoning": "Low frequency but non-negligible per century"
    },
    "Climate Change": {
        "low": 0.00,
        "mid": 0.01,
        "high": 0.03,
        "reasoning": "Major catastrophic risk, but extinction generally considered unlikely"
    },
    "Other Technological": {
        "low": 0.00,
        "mid": 0.01,
        "high": 0.03,
        "reasoning": "Nanotechnology, geoengineering, unforeseen risks"
    },
    "Natural/Astrophysical": {
        "low": 0.00,
        "mid": 0.00,
        "high": 0.01,
        "reasoning": "Asteroids, supervolcanoes - very low on century timescale"
    }
}

print("\nIndividual risk ranges (non-overlapping estimates):\n")
total_low = 0
total_mid = 0
total_high = 0

for risk_type, estimates_dict in risks.items():
    low = estimates_dict["low"]
    mid = estimates_dict["mid"]
    high = estimates_dict["high"]
    total_low += low
    total_mid += mid
    total_high += high
    print(f"{risk_type:20} {low:5.1%} - {mid:5.1%} - {high:5.1%}   ({estimates_dict['reasoning']})")

print(f"\n{'TOTAL (linear sum)':20} {total_low:5.1%} - {total_mid:5.1%} - {total_high:5.1%}")

# More realistic estimate accounting for correlation
print("\n" + "=" * 70)
print("FINAL PROBABILITY ESTIMATE")
print("=" * 70)

print("\nConsiderations:")
print("1. Sandberg & Bostrom 19% (unadjusted) represents biased sample")
print("2. Selection bias suggests true expert view is 40-60% of that")
print("3. Adjusted range: 7.6% - 11.4% (using 40-60% adjustment)")
print("4. Broader expert consensus suggests 1-10% range")
print("5. Public/community forecast (1.0%) likely too low")
print("6. Community forecasts often underweight tail risks")

print("\nWeighted synthesis:")
print("- Adjusted expert view: 7-11%")
print("- Published academic work: 5-10%")
print("- Conservative estimate: 2-5%")
print("- Historical precedent (no extinction yet): suggests <10%")

# Final estimate
final_low = 0.05
final_mid = 0.08
final_high = 0.12

print(f"\nFinal probability estimate range: {final_low:.1%} to {final_high:.1%}")
print(f"Best point estimate: {final_mid:.1%}")

print("\nReasoning for {:.1%} estimate:".format(final_mid))
print("- Takes selection bias seriously (halves 19% to ~9-10%)")
print("- Acknowledges significant anthropogenic risks (AI, biotech, nuclear)")
print("- Conservative compared to biased expert survey")
print("- Higher than uninformed public opinion (1%)")
print("- Recognizes deep uncertainty about rapid tech development")
print("- Accounts for resilience of human civilization")

print("\n" + "=" * 70)
