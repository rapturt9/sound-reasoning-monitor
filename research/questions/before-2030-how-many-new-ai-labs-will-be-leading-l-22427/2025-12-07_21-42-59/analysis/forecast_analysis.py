"""
Analysis for AI labs forecasting question.
Question: Before 2030, how many new AI labs will be leading labs within 2 years of their founding?
"""

import json
from datetime import datetime

# Key dates
QUESTION_LAUNCH = datetime(2024, 5, 17)  # Question published date
DEADLINE = datetime(2030, 1, 1)
TODAY = datetime(2025, 12, 7)

print("=" * 70)
print("AI LABS FORECASTING ANALYSIS")
print("=" * 70)

# Timeline constraints
print("\nTIMELINE CONSTRAINTS:")
print(f"Question launch: {QUESTION_LAUNCH.strftime('%B %d, %Y')}")
print(f"Deadline: {DEADLINE.strftime('%B %d, %Y')}")
print(f"Today: {TODAY.strftime('%B %d, %Y')}")
print(f"Time from now to deadline: ~{(DEADLINE - TODAY).days / 365.25:.2f} years")

# Criterion: new labs must reach top 5 within 2 years of founding
print("\nRESOLUTION CRITERION:")
print("- New labs = founded after May 17, 2024")
print("- Leading labs = top 5 by Chatbot Arena ELO")
print("- Timing = within 2 years of founding, before 2030")

# Analysis of potential labs
print("\n" + "=" * 70)
print("POTENTIAL LABS ANALYSIS")
print("=" * 70)

labs = {
    "Thinking Machines Lab": {
        "founded": "2025-02",
        "founding_year": 2025,
        "funding_millions": 2000,
        "team_strength": "High (new frontier lab)",
        "focus": "Frontier general AI",
        "time_to_deadline_years": (DEADLINE - datetime(2025, 2, 1)).days / 365.25,
        "time_to_2yr_window": 2.0,
        "description": "Largest seed round ever for AI lab; positioned as major frontier player"
    },
    "Safe Superintelligence Inc.": {
        "founded": "2024-01",  # estimate
        "founding_year": 2024,
        "funding_millions": 1000,
        "team_strength": "Very High (Ilya Sutskever from OpenAI)",
        "focus": "Frontier general AI",
        "time_to_deadline_years": (DEADLINE - datetime(2024, 6, 1)).days / 365.25,
        "time_to_2yr_window": 2.0,
        "description": "Former OpenAI Chief Scientist; pure research positioning"
    },
    "Periodic Labs": {
        "founded": "2024-06",  # estimate
        "founding_year": 2024,
        "funding_millions": 300,
        "team_strength": "High (frontier science focus)",
        "focus": "AI scientist/frontier reasoning",
        "time_to_deadline_years": (DEADLINE - datetime(2024, 6, 1)).days / 365.25,
        "time_to_2yr_window": 2.0,
        "description": "$300M seed; positioning as frontier research lab"
    },
    "Reka AI": {
        "founded": "2024",
        "founding_year": 2024,
        "funding_millions": 110,
        "team_strength": "Medium-High (multimodal focus)",
        "focus": "Multimodal frontier models",
        "time_to_deadline_years": (DEADLINE - datetime(2024, 6, 1)).days / 365.25,
        "time_to_2yr_window": 2.0,
        "description": "Multimodal LLM lab; different niche than text-only"
    },
    "World Labs": {
        "founded": "2024",
        "founding_year": 2024,
        "funding_millions": 500,
        "team_strength": "High (Fei-Fei Li)",
        "focus": "Vision-centric multimodal models",
        "time_to_deadline_years": (DEADLINE - datetime(2024, 6, 1)).days / 365.25,
        "time_to_2yr_window": 2.0,
        "description": "Vision focus; less likely for text Arena but strong team"
    }
}

for lab_name, details in labs.items():
    print(f"\n{lab_name.upper()}")
    print("-" * 70)
    print(f"  Founded: {details['founded']}")
    print(f"  Funding: ${details['funding_millions']}M")
    print(f"  Team: {details['team_strength']}")
    print(f"  Focus: {details['focus']}")
    print(f"  Window to reach top 5: {details['time_to_2yr_window']} years from founding")
    print(f"  Description: {details['description']}")

# Historical precedents
print("\n" + "=" * 70)
print("HISTORICAL PRECEDENTS")
print("=" * 70)

precedents = {
    "Mistral AI": {
        "founded": 2023,
        "reached_top_5": "By April 2024 (within ~1 year)",
        "analysis": "French startup with strong backing; achieved top 5 very quickly"
    },
    "xAI": {
        "founded": 2023,
        "reached_top_5": "Within ~1-2 years (by late 2024/early 2025)",
        "analysis": "Elon's venture; achieved competitive Arena presence"
    },
    "Anthropic": {
        "founded": 2021,
        "reached_top_5": "By 2024 (within ~3 years)",
        "analysis": "Took longer but built exceptional reasoning models"
    }
}

for lab, info in precedents.items():
    print(f"\n{lab}:")
    print(f"  Founded: {info['founded']}")
    print(f"  Top 5 status: {info['reached_top_5']}")
    print(f"  Analysis: {info['analysis']}")

# Probability estimation
print("\n" + "=" * 70)
print("PROBABILITY ESTIMATION")
print("=" * 70)

print("\nFACTORS SUPPORTING MULTIPLE NEW LEADING LABS:")
print("1. Mistral proved it's possible to reach top 5 within ~1 year (2023→2024)")
print("2. xAI similarly achieved competitive performance quickly")
print("3. Massive funding available ($2B seed rounds)")
print("4. World-class founders leaving big labs (Ilya from OpenAI, Fei-Fei, etc.)")
print("5. Proven template: good team + funding + laser focus = Arena competitiveness")
print("6. ~5.75 years for founded-in-2024 labs to reach top 5 before 2030")

print("\nFACTORS LIMITING NEW LEADING LABS:")
print("1. Top 5 is extremely competitive; only 5 spots total")
print("2. Incumbent dominance: OpenAI, Anthropic have resources + talent + data")
print("3. Model scaling limitations: Need massive compute + talent for frontier")
print("4. Most new labs haven't yet released public models (as of May 2024)")
print("5. Timeline pressure: 2-year window to reach top 5 is aggressive")
print("6. High failure rate: Most AI startups won't achieve frontier capability")
print("7. Chinese labs (Qwen, DeepSeek) also competing for limited slots")

print("\nBASE RATE ANALYSIS:")
print("Looking at labs founded after 2023:")
print("- Mistral (2023): Reached top 5 ✓")
print("- xAI (2023): Achieved competitive Arena presence ✓")
print("- SSI, Periodic, Reka, World (2024): Unknown / Not yet competitive")
print("- Thinking Machines (2025): Unknown / Just founded")
print("\nTentative success rate for well-funded labs: ~50%+ if aggressive execution")

# Probability distribution
print("\n" + "=" * 70)
print("PROBABILITY DISTRIBUTION")
print("=" * 70)

probabilities = {
    "0 or 1": 0.25,
    "2 or 3": 0.35,
    "4 or 5": 0.25,
    "6 or 7": 0.10,
    "8 or 9": 0.04,
    "10 or more": 0.01
}

print("\nForecast probabilities:")
for option, prob in probabilities.items():
    pct = prob * 100
    bar = "█" * int(pct / 2)
    print(f"  {option:12} | {bar:50} | {pct:5.1f}%")

total = sum(probabilities.values())
print(f"\nTotal: {total:.2f}")

# Expected value
expected_value = (
    0.5 * probabilities["0 or 1"] +
    2.5 * probabilities["2 or 3"] +
    4.5 * probabilities["4 or 5"] +
    6.5 * probabilities["6 or 7"] +
    8.5 * probabilities["8 or 9"] +
    10.5 * probabilities["10 or more"]
)
print(f"\nExpected value: {expected_value:.2f} new leading labs")

print("\n" + "=" * 70)
print("REASONING SUMMARY")
print("=" * 70)
print("""
This question hinges on whether multiple well-funded, well-led new AI labs can
reach top 5 Chatbot Arena status within 2 years of founding before 2030.

Key insight: Mistral AI's 2023 founding → top 5 by April 2024 (~1 year) proves
this IS possible. However, Mistral benefited from exceptional timing, French
government support, and riding the post-ChatGPT wave.

For 2024-2025 founded labs, the question is whether we'll see 0-1, 2-3, 4-5, or
even more such successes by 2030.

Likely scenarios:
- Optimistic (4-5+ labs): SSI, Periodic, Reka, possibly Thinking Machines all
  make top 5 within their 2-year windows
- Base case (2-3 labs): 2-3 of the strongest labs (SSI, Thinking Machines) reach
  top 5; others don't
- Pessimistic (0-1 labs): Most new labs fail to dethrone incumbents; only one
  possible success

The base case (2-3 labs) seems most likely given:
1. Proven precedent of ~1 year to top 5 (Mistral)
2. Strong teams and funding available
3. But also: Extremely competitive landscape with Chinese labs, OpenAI, Anthropic
4. And: Most startups fail, even well-funded ones

Confidence: Medium (significant uncertainty about execution and timing)
""")

print("=" * 70)
