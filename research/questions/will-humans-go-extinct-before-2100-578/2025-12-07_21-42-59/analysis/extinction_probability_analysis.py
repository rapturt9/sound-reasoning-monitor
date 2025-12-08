"""
Analysis of human extinction probability by 2100

This script analyzes factors relevant to estimating extinction risk.
Key reference: 2008 expert survey suggesting ~19% probability
"""

# Expert baseline assessment
EXPERT_PROBABILITY_2008 = 0.19  # ~19% from Sandberg & Bostrom survey
COMMUNITY_PREDICTION_METACULUS = 0.01  # 1% from Metaculus

print("=" * 70)
print("HUMAN EXTINCTION PROBABILITY ANALYSIS (Pre-Nov 12, 2017 baseline)")
print("=" * 70)

print(f"\nKey Baseline Estimates:")
print(f"  - 2008 Expert Survey (Sandberg & Bostrom):  {EXPERT_PROBABILITY_2008*100:.1f}%")
print(f"  - Metaculus Community Prediction:           {COMMUNITY_PREDICTION_METACULUS*100:.1f}%")
print(f"  - Ratio (Expert/Community):                 {EXPERT_PROBABILITY_2008/COMMUNITY_PREDICTION_METACULUS:.1f}x")

print("\n" + "=" * 70)
print("FACTORS SUPPORTING LOWER PROBABILITY (<1%)")
print("=" * 70)

factors_lower = {
    "Human resilience & adaptation": {
        "description": "Humans highly adaptable, geographically distributed, culturally diverse",
        "note": "Extreme scenarios required for total extinction"
    },
    "Nuclear war likelihood": {
        "description": "Cold War mostly over; nuclear arsenals less than peak; deterrence stable",
        "note": "Actual risk of nuclear exchange relatively low, though consequences severe if occurs"
    },
    "Scenario probability compounding": {
        "description": "Multiple cascading failures required for extinction (e.g., nuclear war → winter → collapse → no recovery)",
        "note": "Each link in chain has failure probability"
    },
    "Pre-impact human civilization": {
        "description": "Modern civilization has technologies, medicines, food storage, infrastructure for survival",
        "note": "Even post-catastrophe, recovery possible unless ALL humans killed"
    },
    "Selection bias recognition": {
        "description": "The 19% itself flagged by researchers as affected by selection bias",
        "note": "Conference attendees self-selected for high extinction risk beliefs"
    }
}

for factor, details in factors_lower.items():
    print(f"\n• {factor}")
    print(f"  - {details['description']}")
    print(f"  - {details['note']}")

print("\n" + "=" * 70)
print("FACTORS SUPPORTING HIGHER PROBABILITY (>1%)")
print("=" * 70)

factors_higher = {
    "Expert consensus": {
        "description": "Multiple expert groups (FHI, GCRI, 80k Hours) converge on 1-19% range",
        "note": "Experts with specialized knowledge systematically assign non-trivial risk"
    },
    "Nuclear winter feasibility": {
        "description": "Physical mechanism well-understood; soot injection could devastate agriculture",
        "note": "Even 'limited' nuclear war could trigger subsistence-threatening cooling"
    },
    "Biotechnology trajectory": {
        "description": "Dual-use biotech advancing; engineered pathogens theoretically feasible by 2100",
        "note": "Risk increases with technology advancement and geopolitical instability"
    },
    "AI trajectory uncertainty": {
        "description": "Advanced AI could emerge mid-century; control/alignment still unsolved",
        "note": "Probability and timeline highly uncertain, but non-negligible long-run risk"
    },
    "Scenario interdependence": {
        "description": "Climate stress could increase conflict risk; conflict could trigger nuclear/bio escalation",
        "note": "Risks compound rather than remain independent"
    },
    "Moral necessity argument": {
        "description": "If even 0.1% risk is real, with 73-year timeframe, taking seriously is justified",
        "note": "Expected utility of risk mitigation investment remains positive at low probabilities"
    }
}

for factor, details in factors_higher.items():
    print(f"\n• {factor}")
    print(f"  - {details['description']}")
    print(f"  - {details['note']}")

print("\n" + "=" * 70)
print("PROBABILITY RECONCILIATION ANALYSIS")
print("=" * 70)

print("\nWhy might experts say 19% while general population says ~1%?")
print()

reasons = [
    ("Scope consideration",
     "Experts include tail risks (novel tech, cascading failures); public doesn't"),
    ("Time horizon compression",
     "83-year window provides multiple risk accumulation windows"),
    ("Worst-case thinking",
     "Expert elicitations may weight worst plausible scenarios"),
    ("Information asymmetry",
     "Experts more aware of nuclear winter, biotech, AI risks"),
    ("Base rate neglect",
     "Public anchors on 'extinction seems unlikely from experience'"),
    ("Selection bias in expert survey",
     "Conference attendees pre-selected for high-risk beliefs")
]

for i, (reason, explanation) in enumerate(reasons, 1):
    print(f"{i}. {reason}")
    print(f"   → {explanation}\n")

print("=" * 70)
print("CONDITIONAL PROBABILITY FRAMEWORK")
print("=" * 70)

print("\nBreaking down extinction probability:")
print()
print("P(extinction by 2100) = Σ P(catastrophe_i) × P(extinction | catastrophe_i)")
print()

# Rough estimates based on pre-2017 literature
scenarios = {
    "Nuclear war (any occurrence)": {
        "probability": 0.02,  # ~2% chance of nuclear exchange before 2100
        "extinction_if_occurs": 0.30,  # ~30% chance leads to extinction if occurs
    },
    "Engineered pandemic": {
        "probability": 0.05,  # ~5% chance of extinction-level engineered pandemic
        "extinction_if_occurs": 0.50,  # ~50% if occurs
    },
    "Advanced AI misalignment": {
        "probability": 0.10,  # ~10% chance of uncontrolled advanced AI
        "extinction_if_occurs": 0.30,  # ~30% if occurs
    },
    "Extreme climate + collapse": {
        "probability": 0.05,  # ~5% chance of extinction-level scenario
        "extinction_if_occurs": 0.10,  # ~10% if occurs (unlikely direct cause)
    },
    "Other (asteroid, supervolcano, etc.)": {
        "probability": 0.001,  # Very low
        "extinction_if_occurs": 0.80,
    }
}

total_contribution = 0
print(f"{'Scenario':<35} {'P(occurs)':<12} {'P(extinction|occurs)':<20} {'Contribution':<15}")
print("-" * 82)

for scenario, data in scenarios.items():
    prob_occurs = data["probability"]
    prob_ext_given = data["extinction_if_occurs"]
    contribution = prob_occurs * prob_ext_given
    total_contribution += contribution
    print(f"{scenario:<35} {prob_occurs:<12.3f} {prob_ext_given:<20.2f} {contribution:<15.4f}")

print("-" * 82)
print(f"{'ESTIMATED TOTAL':<35} {'':<12} {'':<20} {total_contribution:<15.4f}")
print(f"{'(as percentage)':<35} {'':<12} {'':<20} {total_contribution*100:<14.2f}%")

print("\nNote: This is a rough decomposition to illustrate how 1-19% range emerges.")
print("Actual numbers are highly uncertain and represent order-of-magnitude estimates.")

print("\n" + "=" * 70)
print("SYNTHESIS")
print("=" * 70)

print(f"""
Based on pre-November 2017 information:

1. EXPERT CONSENSUS: ~19% from 2008 survey (with acknowledged caveats)
   - Driven by nuclear, biotech, and AI risks
   - Selection bias in survey noted
   - Should be interpreted as upper-bound estimate

2. COMMUNITY/PUBLIC: ~1% from Metaculus and other sources
   - Reflects general intuition of human resilience
   - Likely underestimates tail risks
   - May not account for cascading failure modes

3. REASONABLE RANGE: 0.5% - 5%
   - 0.5%: Accounts for human resilience, error bounds in expert estimates
   - 5%:   Takes expert risks seriously but below the 19% survey (due to selection bias)
   - Midpoint: ~2%

4. KEY UNCERTAINTIES:
   - Nuclear war probability and consequences unclear
   - AI timeline and control problem unsolved
   - Biotech risk evolving with capability advancement
   - Climate tipping points not well understood
   - Cascading failure modes hard to model

FORECAST REASONING:
Given that experts specifically identified at an extinction risk conference
agree on ~19%, but with recognized selection bias, and given that this is
an extreme tail event requiring multiple failure modes, a probability
around 2% seems appropriate:
- Higher than general public intuition (accounts for real risks)
- Lower than 19% survey (accounts for selection bias, human adaptability)
- Within the 0.5-5% reasonable range
""")
