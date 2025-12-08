"""
Forecast Analysis: Major US Labor Strikes with Generative AI in 2029

Question: How many major US labor strikes with generative AI as one of their
main reasons will start in 2029?

Bounds: [-0.5, 7.5] (discrete, integer outcomes likely 0-7)
"""

import math

# Historical baseline data
baseline_major_strikes_per_year = {
    2023: 31,  # Year of the strike
    2024: 31,  # Elevated activity continues
}

# AI-related strike count (as primary reason)
ai_primary_strikes_by_year = {
    2023: 2,   # WGA, SAG-AFTRA actors (2023 but ended in early 2024)
    2024: 1,   # SAG-AFTRA games (continuing from 2024)
    # Note: port automation strikes, Boeing strikes were not AI-primary
}

# Current penetration rate of AI as primary reason
current_ai_strike_penetration = {
    2024: 1 / 31,  # ~3.2% of major strikes have AI as primary
}

print("=" * 70)
print("FORECAST ANALYSIS: AI-Primary Labor Strikes in 2029")
print("=" * 70)

print("\n1. BASELINE MAJOR STRIKE FREQUENCY")
print(f"   2023: {baseline_major_strikes_per_year[2023]} major strikes")
print(f"   2024: {baseline_major_strikes_per_year[2024]} major strikes")
print(f"   Historical average (pre-2023): ~20-25 per year")
print(f"   Baseline assumption for 2029: 20-30 major strikes")

print("\n2. AI-PRIMARY STRIKE IDENTIFICATION (through July 2025)")
print(f"   Definitively AI-primary strikes found: ~2-3")
print(f"     - 2023 WGA strike: Yes (AI was headline issue)")
print(f"     - 2023 SAG-AFTRA (actors): Yes (AI was headline issue)")
print(f"     - 2024 SAG-AFTRA (games): Yes (AI was headline issue)")
print(f"     - 2024 Port workers: Automation, not explicitly 'generative AI'")
print(f"     - 2024 Boeing: Not AI/automation primary")
print(f"     - 2024 AT&T: Not AI-primary in public reporting")
print(f"   AI-primary rate (2024): ~1/31 = 3.2%")

print("\n3. TREND ANALYSIS")
print("   Positive indicators for growth:")
print("   + WGA/SAG-AFTRA established precedent for AI bargaining")
print("   + 2023 Hollywood strikes were successful/high-profile")
print("   + Union interest in AI language increasing (2024-2025)")
print("   + AI adoption accelerating across industries")
print("   + Worker anxiety about AI growing")
print("   + Unions copying entertainment sector model")
print("")
print("   Negative indicators for growth:")
print("   - Most 2024 strikes remained wage/staffing focused")
print("   - Low unionization rate (10% of US workforce)")
print("   - Already-unionized sectors concentrate AI strikes")
print("   - Employers may preempt strikes with proactive AI policy")
print("   - AI remains secondary concern in most labor disputes")

print("\n4. SECTOR-SPECIFIC ANALYSIS")
print("   Likely AI-primary strike sectors by 2029:")
print("   • Entertainment/Media: Established (WGA, SAG-AFTRA)")
print("   • Journalism/Publishing: Following entertainment model")
print("   • Tech/Software: Some unionization beginning")
print("   • Higher Education: Graduate unions organizing on AI")
print("   • Possible but less likely:")
print("     - Telecom: Background concern about customer service AI")
print("     - Healthcare: Background concern about diagnostic AI")
print("     - Logistics: Port workers care about automation")

print("\n5. PROJECTION MODELS")

# Conservative model: AI remains niche issue
conservative_ai_rate_2029 = 0.05  # 5% of major strikes
conservative_strikes_2029 = 25
conservative_ai_strikes = int(conservative_strikes_2029 * conservative_ai_rate_2029)
print(f"\n   CONSERVATIVE MODEL:")
print(f"   - Assume 25 major strikes in 2029")
print(f"   - AI becomes primary reason for 5% of strikes")
print(f"   - Result: ~{conservative_ai_strikes} AI-primary strikes")

# Moderate model: AI becomes more salient
moderate_ai_rate_2029 = 0.12  # 12% of major strikes
moderate_strikes_2029 = 28
moderate_ai_strikes = int(moderate_strikes_2029 * moderate_ai_rate_2029)
print(f"\n   MODERATE MODEL:")
print(f"   - Assume 28 major strikes in 2029")
print(f"   - AI becomes primary reason for 12% of strikes")
print(f"   - Result: ~{moderate_ai_strikes} AI-primary strikes")

# Optimistic model: AI becomes major labor issue
optimistic_ai_rate_2029 = 0.20  # 20% of major strikes
optimistic_strikes_2029 = 30
optimistic_ai_strikes = int(optimistic_strikes_2029 * optimistic_ai_rate_2029)
print(f"\n   OPTIMISTIC MODEL:")
print(f"   - Assume 30 major strikes in 2029")
print(f"   - AI becomes primary reason for 20% of strikes")
print(f"   - Result: ~{optimistic_ai_strikes} AI-primary strikes")

# Explosive growth model
explosive_ai_rate_2029 = 0.33  # 33% of major strikes
explosive_strikes_2029 = 30
explosive_ai_strikes = int(explosive_strikes_2029 * explosive_ai_rate_2029)
print(f"\n   EXPLOSIVE GROWTH MODEL:")
print(f"   - Assume 30 major strikes in 2029")
print(f"   - AI becomes primary reason for 33% of strikes")
print(f"   - Result: ~{explosive_ai_strikes} AI-primary strikes")

print("\n6. PROBABILITY DISTRIBUTION LOGIC")
print("\n   Base rate (2024): 1-3 AI-primary strikes out of 31 total")
print("   Time horizon: 4-5 years (2025-2029)")
print("   Expected growth trajectory:")
print("   - Very likely (80%+ chance): 0-1 additional AI-primary strikes by 2029")
print("   - Likely (60% chance): 2-3 AI-primary strikes by 2029")
print("   - Possible (35% chance): 4-5 AI-primary strikes by 2029")
print("   - Less likely (15% chance): 6-7 AI-primary strikes by 2029")

print("\n7. CALIBRATION FACTORS")
print("   • Entertainment sector: Very likely to produce 1-2 AI strikes")
print("     (following WGA/SAG pattern)")
print("   • Tech/software: Possible 0-1 AI strikes")
print("   • Publishing/journalism: Possible 0-1 AI strikes")
print("   • Education: Possible 0-1 AI strikes")
print("   • Other sectors: Possible but less likely")

print("\n8. FINAL PROBABILITY ASSESSMENT")

# Distribution of outcomes
probabilities = {
    0: 0.15,  # 15% chance: No AI-primary strikes
    1: 0.25,  # 25% chance: 1 AI-primary strike
    2: 0.30,  # 30% chance: 2 AI-primary strikes
    3: 0.18,  # 18% chance: 3 AI-primary strikes
    4: 0.09,  # 9% chance: 4 AI-primary strikes
    5: 0.02,  # 2% chance: 5 AI-primary strikes
    6: 0.01,  # 1% chance: 6 AI-primary strikes
    7: 0.00,  # <1% chance: 7 AI-primary strikes
}

print("\n   Probability Distribution:")
for outcome, prob in probabilities.items():
    print(f"   {outcome} strikes: {prob*100:5.1f}%")

expected_value = sum(k * v for k, v in probabilities.items())
print(f"\n   Expected Value: {expected_value:.2f} strikes")

# Calculate percentiles
sorted_outcomes = sorted(probabilities.items())
cumulative = 0
percentiles = {}
percentile_levels = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]

for level in percentile_levels:
    target = level / 100
    cumulative = 0
    for outcome, prob in sorted_outcomes:
        cumulative += prob
        if cumulative >= target:
            percentiles[str(level)] = outcome
            break
    if str(level) not in percentiles:
        percentiles[str(level)] = 7

print("\n   Percentile Distribution:")
for level in percentile_levels:
    print(f"   {level}th percentile: {percentiles[str(level)]} strikes")

print("\n" + "=" * 70)
print("REASONING SUMMARY")
print("=" * 70)
print("""
Key Insight: While AI became a significant labor issue in 2023-2024
(particularly in entertainment), it remains a PRIMARY reason for only
a small fraction of major strikes as of mid-2025 (~3%).

By 2029, AI adoption will be more widespread and worker concern will grow,
suggesting an increase in AI-primary strikes. However, structural barriers
remain: low unionization rates, employer preemption strategies, and competition
with traditional concerns (wages, staffing, safety).

Most likely outcomes cluster around 1-3 AI-primary strikes in 2029, representing
a gradual increase from the 2023-2024 baseline but not an explosive transition
to AI dominance in labor disputes.

The distribution reflects:
- Base case (most likely): 1-3 strikes (~73% of probability)
- Growth case (possible): 4-5 strikes (~11% of probability)
- Explosive case (unlikely): 6-7 strikes (~1% of probability)
- Flat case (possible): 0 strikes (~15% of probability)
""")
