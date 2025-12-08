"""
Forecast Analysis: New AI Labs Reaching Leading Status Before 2030
Question: How many new AI labs will become leading labs (top 5) within 2 years of founding before 2030?
"""

import json
from datetime import datetime, timedelta

# Question Timeline
QUESTION_LAUNCH = datetime(2024, 5, 17)
FORECAST_END = datetime(2030, 1, 1)
TODAY = datetime(2025, 12, 7)

# For a lab to count, it must:
# 1. Be founded after May 17, 2024
# 2. Reach top 5 by Chatbot Arena ELO before 2030
# 3. Reach top 5 within 2 years of its founding

print("="*70)
print("FORECAST ANALYSIS: NEW AI LABS REACHING LEADING STATUS")
print("="*70)
print(f"\nQuestion Launch Date: {QUESTION_LAUNCH.strftime('%B %d, %Y')}")
print(f"Forecast End Date: {FORECAST_END.strftime('%B %d, %Y')}")
print(f"Analysis Date: {TODAY.strftime('%B %d, %Y')}")
print(f"Years Remaining: {(FORECAST_END - TODAY).days / 365.25:.1f} years")
print()

# Time for labs to achieve leading status
print("TIMELINE CONSTRAINTS:")
print("-" * 70)
print("For a lab founded NOW (Dec 2025) to qualify:")
print("  - Must be founded before: December 7, 2025")
print("  - Must reach top 5 before: December 7, 2027 (within 2 years)")
print("  - Have until: January 1, 2030 (to reach top 5)")
print()
print("For a lab founded on LAST DAY (Dec 31, 2029) to qualify:")
print("  - Must reach top 5 by: December 31, 2031")
print("  - But forecast ends Jan 1, 2030 - labs need 2 years after founding")
print("  - IMPOSSIBLE - no labs founded after Jan 1, 2028 can qualify")
print()

latest_founding = FORECAST_END - timedelta(days=365*2)
print(f"Latest a lab can be founded to reach top 5 before 2030: {latest_founding.strftime('%B %d, %Y')}")
print()

# Historical context
print("HISTORICAL CONTEXT:")
print("-" * 70)
print("\nLabs that became top 5 quickly (pre-May 2024):")
print("  1. Mistral AI (Founded May 2023, top 5 by April 2024) - 11 months")
print("  2. Anthropic (Founded 2021, top 5 by April 2024) - 3 years")
print()
print("Note: Mistral AI was founded ONE MONTH before question launch,")
print("so technically might not count as 'new' by strict interpretation.")
print()

# Analysis Framework
print("FACTORS INFLUENCING FORECAST:")
print("-" * 70)
print("\nFACTORS FAVORING MORE NEW LABS (2-3+):")
print("  ✓ High funding landscape for AI startups")
print("  ✓ Lab spinoffs from major companies (OpenAI, Google, Anthropic)")
print("  ✓ Mistral AI showed it's possible in ~1 year")
print("  ✓ 5.5 years remaining (May 2024 to 2030) for labs to emerge")
print("  ✓ International competition (Europe, Asia)")
print("  ✓ AI boom creating talent exodus from large companies")
print()

print("FACTORS FAVORING FEWER NEW LABS (0-1):")
print("  ✗ Very difficult to reach top 5 quickly")
print("  ✗ Top 5 already has entrenched players (OpenAI, Google, Anthropic)")
print("  ✗ Requires massive compute resources")
print("  ✗ Requires cutting-edge research talent")
print("  ✗ Competition intensifying from existing labs")
print("  ✗ Only Mistral AI clearly achieved this in recent history")
print("  ✗ Labs need 2 years from founding = founding deadline is Jan 2028")
print()

# Probability Analysis
print("PROBABILITY ESTIMATION:")
print("-" * 70)
print()

scenarios = {
    "0 or 1": {
        "probability": 0.35,
        "reasoning": [
            "Mistral was exceptional case, hard to replicate",
            "Very tight 2-year window for top 5 achievement",
            "Competition from 4 established leading labs",
            "May see some new labs but few reach top 5",
        ]
    },
    "2 or 3": {
        "probability": 0.40,
        "reasoning": [
            "Realistic scenario with 1-2 successful spinoffs/new labs",
            "Mistral-like success could repeat 1-2 more times",
            "5.5 year window allows multiple attempts",
            "High funding and talent availability supports new labs",
        ]
    },
    "4 or 5": {
        "probability": 0.18,
        "reasoning": [
            "Requires sustained wave of successful new labs",
            "Would mean 4-5 labs achieving Mistral-like performance",
            "Possible but optimistic scenario",
        ]
    },
    "6 or 7": {
        "probability": 0.05,
        "reasoning": [
            "Very optimistic scenario",
            "Would require major shift in AI landscape",
            "Top 5 would need to be replaced multiple times",
        ]
    },
    "8 or 9": {
        "probability": 0.01,
        "reasoning": [
            "Extremely unlikely",
            "Would require wholesale replacement of top 5",
        ]
    },
    "10 or more": {
        "probability": 0.01,
        "reasoning": [
            "Essentially impossible",
            "Top 5 cap means many labs would need to replace incumbents",
        ]
    }
}

# Display scenarios
for bucket, data in scenarios.items():
    print(f"{bucket}: {data['probability']:.0%}")
    for reason in data['reasoning']:
        print(f"  - {reason}")
    print()

# Calculate weighted average
print("\nPROBABILITY SUMMARY:")
print("-" * 70)
total_prob = sum(data['probability'] for data in scenarios.values())
print(f"Total probability: {total_prob:.0%}")
print()

# Map to numerical values for expected value
bucket_midpoints = {
    "0 or 1": 0.5,
    "2 or 3": 2.5,
    "4 or 5": 4.5,
    "6 or 7": 6.5,
    "8 or 9": 8.5,
    "10 or more": 10.0
}

expected_value = sum(
    scenarios[bucket]['probability'] * bucket_midpoints[bucket]
    for bucket in scenarios
)
print(f"Expected value: {expected_value:.2f} new leading labs")
print()

# Convert to single probability for submission
# Most likely outcome is "2 or 3" (40%)
# Neutral estimate would be around 30-35% for "0 or 1" or "2 or 3"
submission_prob = scenarios["2 or 3"]['probability'] + \
                  scenarios["0 or 1"]['probability'] / 2
print(f"Recommended submission probability: {submission_prob:.2f}")
print()

print("="*70)
print("FINAL REASONING:")
print("="*70)
print("""
The question asks how many NEW AI labs will reach leading (top 5) status
before 2030, where the lab must achieve this within 2 years of founding.

As of May 2024, only Mistral AI clearly achieved top 5 status in ~11 months,
though it was founded just before the question launch date.

Key insights:
1. Mistral AI proved it's possible but difficult (11 months to top 5)
2. Labs founded after May 17, 2024 must reach top 5 by May 17, 2026 at earliest
3. Latest founding for qualification: January 1, 2028
4. 5.5 years allows multiple attempts
5. High capital availability and talent acceleration support new labs
6. But top 5 incumbents are very strong (OpenAI, Google, Anthropic, Cohere, Mistral)

Most likely: 2-3 new labs will achieve leading status
- One from major lab spinoff (Anthropic or Google DeepMind employees)
- One from international competition (similar to Mistral)
- Possibly a third if market conditions favor it

Probability distribution:
- 0 or 1: 35% (too pessimistic, market very active)
- 2 or 3: 40% (most realistic, matches historical spinoff pattern)
- 4 or 5: 18% (optimistic but possible)
- 6+: 7% (very optimistic)
""")
