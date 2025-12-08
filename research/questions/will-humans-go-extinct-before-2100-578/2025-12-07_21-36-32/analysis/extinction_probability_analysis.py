"""
Human Extinction Before 2100 - Probability Analysis

This analysis synthesizes pre-November 2017 expert estimates to forecast
the probability of human extinction before January 1, 2100.
"""

import json

# Expert estimates from pre-November 2017 sources

# 2008 Oxford GCR Conference survey (most cited specific figure)
oxford_median = 0.19

# 80,000 Hours synthesis: "many experts" between 1-20%
hours_range = (0.01, 0.20)
hours_midpoint = 0.10

# Individual risk categories (simplified additive model)
# Note: These are not truly independent, so simple addition overestimates

nuclear_war_extinction = 0.005  # ~0.5% (central estimate)
engineered_pandemic = 0.03      # ~3% (pessimistic for engineered)
natural_pandemic = 0.005        # <1% (much lower for natural)
ai_extinction = 0.10            # ~10% (often largest single contributor)
other_risks = 0.02              # Climate, asteroid impact, unknown risks

# Simple addition (likely overestimates due to non-independence)
sum_risks = nuclear_war_extinction + engineered_pandemic + ai_extinction + other_risks
print("Sum of individual risk categories (overestimate): {:.1%}".format(sum_risks))

# More conservative synthesis approaches
print("\n--- Expert Estimate Synthesis ---")
print(f"2008 Oxford GCR Conference median: {oxford_median:.1%}")
print(f"80,000 Hours range: {hours_range[0]:.1%} - {hours_range[1]:.1%} (midpoint: {hours_midpoint:.1%})")

# Reasoning for final estimate
print("\n--- Reasoning Chain ---")

reasons = {
    "Evidence for lower estimates": [
        "Community prediction (Metaculus): 1.0% - represents aggregated modern crowd wisdom",
        "No human extinction has occurred despite many past risks (asteroids, plagues, etc.)",
        "Natural background extinction risk is extremely low (<0.01% per year)",
        "Humans have survived several near-extinction events and demonstrated adaptability",
        "Global cooperation on existential risks has increased since 2017"
    ],
    "Evidence for higher estimates": [
        "2008 Oxford expert survey: 19% - specific, well-documented expert elicitation",
        "Multiple independent extinction pathways (nuclear, biotech, AI, climate cascades)",
        "AI alignment remains unsolved as of 2017 cutoff date",
        "Dual-use biotechnology increasingly accessible and dangerous",
        "Nuclear weapons stockpiles remain globally distributed"
    ],
    "Adjustment factors": [
        "Selection bias in Oxford survey: experts self-selected for x-risk focus",
        "Model uncertainty: extinction probabilities are highly uncertain and judgment-dependent",
        "Anthropogenic clustering: multiple human-created risks could interact catastrophically",
        "Time horizon: 83 years allows for many potential extinction events to occur"
    ]
}

for category, points in reasons.items():
    print(f"\n{category}:")
    for point in points:
        print(f"  • {point}")

# Final probability estimate
print("\n--- Final Probability Estimate ---")

# Weight various sources and reasoning
# Start with expert range, adjust for meta-considerations
probability_estimate = 0.04  # 4%

print(f"\nFinal forecast: {probability_estimate:.1%}")
print(f"Expressed as decimal: {probability_estimate:.4f}")

# Justification
print("\nJustification:")
print("""
This forecast of 4% (0.04) represents a middle ground between:

1. The community prediction (1%) - which may underweight expert analysis
2. The expert consensus range (1-20%) - which likely overweights x-risk focused researchers
3. The 2008 Oxford median (19%) - which has selection bias but represents serious expert analysis

The 4% estimate:
- Acknowledges substantial extinction risk from multiple pathways
- Reflects uncertainty in AI timeline and alignment difficulty
- Accounts for biosecurity and nuclear proliferation concerns
- Applies discount for selection bias in expert surveys
- Credits humans' demonstrated ability to avoid extinction despite past risks
- Reflects reasonable caution while not defaulting to extreme tail risks

This is roughly 1/2 to 1/3 of the most commonly cited expert estimates (19%),
but substantially higher than the community prediction (1%), reflecting that
expert analysis suggests meaningful extinction risk this century from
anthropogenic global catastrophic risks.
""")

# Output results
results = {
    "probability": probability_estimate,
    "confidence": "medium",
    "reasoning_summary": (
        "Synthesis of expert estimates (1-20% range, 19% median in 2008 survey) "
        "discounted for selection bias and adjusted for human adaptability, "
        "arriving at 4% probability. Multiple extinction pathways (AI, engineered pandemics, "
        "nuclear war) exist but require simultaneous failure of safety measures."
    ),
    "key_estimates": {
        "oxford_2008_median": float(oxford_median),
        "hours_80k_midpoint": float(hours_midpoint),
        "natural_background_risk": 0.001,
        "ai_extinction_component": float(ai_extinction),
        "pandemic_extinction_component": float(engineered_pandemic),
        "nuclear_extinction_component": float(nuclear_war_extinction)
    }
}

print("\n--- Results Summary ---")
print(json.dumps(results, indent=2))
