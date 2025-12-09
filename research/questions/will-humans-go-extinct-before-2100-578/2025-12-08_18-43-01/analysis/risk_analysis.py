"""
Analysis of human extinction risk by 2100
Perspective: November 12, 2017
"""

import numpy as np

# Time horizon
years_remaining = 2100 - 2017  # 83 years

print("=" * 60)
print("HUMAN EXTINCTION RISK ANALYSIS (Nov 2017 - 2100)")
print("=" * 60)
print(f"\nTime horizon: {years_remaining} years\n")

# Approach 1: Base rate / reference class
# Humans have existed for ~300,000 years without going extinct
# But this is complicated by changing technology and risks

# Approach 2: Expert opinion adjustment
expert_median = 0.19  # 19% from 2008 conference
print(f"Expert median (2008 Oxford conference): {expert_median*100:.1f}%")
print("Note: Strong selection bias - experts at catastrophic risk conference")
print("      likely have higher estimates than general population\n")

# Approach 3: Bottom-up risk assessment
print("-" * 60)
print("BOTTOM-UP RISK ASSESSMENT BY CATEGORY")
print("-" * 60)

risks = {}

# Nuclear war
# - Post-Cold War, but still thousands of weapons
# - Even full-scale nuclear war unlikely to cause complete extinction
# - Small populations could survive in bunkers, Southern hemisphere, etc.
# - Probability of major nuclear war in 83 years: ~5-10%?
# - Probability that such war causes COMPLETE extinction: ~1-5%?
nuclear_extinction = 0.05 * 0.03  # P(war) * P(extinction|war)
risks['Nuclear War'] = nuclear_extinction
print(f"\nNuclear War: {nuclear_extinction*100:.3f}%")
print("  Reasoning: Low probability of war causing complete extinction")
print("  Geographic dispersal + bunkers + Southern hemisphere survival")

# Biological catastrophe
# - Natural pandemic or engineered bioweapon
# - Humans geographically dispersed, different vulnerabilities
# - Hard to kill literally everyone
# - Medical technology advancing
biological_extinction = 0.003  # 0.3%
risks['Biological'] = biological_extinction
print(f"\nBiological: {biological_extinction*100:.3f}%")
print("  Reasoning: Hard to achieve 100% lethality across all populations")
print("  Some isolated groups would likely survive")

# Climate change
# - Serious threat but extinction seems unlikely by 2100
# - Humans are adaptable, live in many environments
# - More likely to cause collapse than extinction
climate_extinction = 0.0001  # 0.01%
risks['Climate Change'] = climate_extinction
print(f"\nClimate Change: {climate_extinction*100:.4f}%")
print("  Reasoning: Catastrophic but unlikely to cause complete extinction")
print("  Humans have survived ice ages and dramatic climate shifts")

# AI risk
# - Uncertain timeline - AGI may not arrive by 2100
# - If it does and is misaligned, could be existential
# - But also speculative as of 2017
ai_extinction = 0.005  # 0.5%
risks['AI Risk'] = ai_extinction
print(f"\nAI Risk: {ai_extinction*100:.2f}%")
print("  Reasoning: Uncertain if AGI arrives by 2100")
print("  If it does, alignment problems could be existential")

# Asteroid impact
# - Very low probability in 83-year window
# - NASA tracking most dangerous objects
asteroid_extinction = 0.0001  # 0.01%
risks['Asteroid'] = asteroid_extinction
print(f"\nAsteroid: {asteroid_extinction*100:.4f}%")
print("  Reasoning: Very unlikely in this timeframe")

# Other natural disasters (supervolcano, etc.)
other_extinction = 0.0005  # 0.05%
risks['Other Natural'] = other_extinction
print(f"\nOther Natural: {other_extinction*100:.3f}%")

# Unknown unknowns - things we can't currently foresee
unknown_extinction = 0.002  # 0.2%
risks['Unknown Unknowns'] = unknown_extinction
print(f"\nUnknown Unknowns: {unknown_extinction*100:.2f}%")

# Calculate total (not quite additive due to overlaps, but approximately)
# Using: P(A or B) ≈ P(A) + P(B) for small probabilities
total_simple = sum(risks.values())

print("\n" + "=" * 60)
print("TOTAL RISK ESTIMATES")
print("=" * 60)
print(f"\nSimple sum: {total_simple*100:.2f}%")

# Alternative: probability of survival in each category, then combine
# P(survive all) = P(survive nuclear) * P(survive bio) * ...
# P(extinction) = 1 - P(survive all)
prob_survive_each = [1 - p for p in risks.values()]
prob_survive_all = np.prod(prob_survive_each)
total_independent = 1 - prob_survive_all
print(f"Independent events model: {total_independent*100:.2f}%")

print("\n" + "=" * 60)
print("FINAL ESTIMATE REASONING")
print("=" * 60)

print("""
Key considerations:

1. ANCHOR POINTS:
   - Expert median (biased high): 19%
   - Community prediction: 1%
   - Bottom-up analysis: ~1.1%

2. ADJUSTMENTS:
   - Expert estimate has strong selection bias (acknowledged in source)
   - Participants at catastrophic risk conference likely >2-3x general opinion
   - Adjust 19% downward: 19% / 3 ≈ 6%

3. DEFINITION MATTERS:
   - Question asks for COMPLETE extinction (zero humans)
   - This is much harder than "collapse of civilization"
   - Geographic dispersal makes complete extinction very difficult
   - Even worst-case nuclear/bio scenarios likely leave survivors

4. UNCERTAINTY:
   - This is inherently difficult to predict
   - Long time horizon (83 years)
   - Both known and unknown risks

5. COMPARISON TO BASE RATES:
   - Humans survived 300,000 years
   - But modern tech creates new risks AND resilience
   - Current era may be higher risk than average, but not dramatically so

RECOMMENDED ESTIMATE: ~1-2%

This balances:
- Downward-adjusted expert opinion (~6% → lower due to definition)
- Bottom-up analysis (~1.1%)
- Community prediction (1%)
- Substantial uncertainty and unknown risks
- Difficulty of achieving 100% human extinction vs. civilization collapse
""")

# Final estimate
final_estimate = 0.015  # 1.5%
print(f"\n{'='*60}")
print(f"FINAL PROBABILITY ESTIMATE: {final_estimate*100:.1f}%")
print(f"{'='*60}")
