"""
Analysis of Metaculus Community Prediction Movement

Question: Will the community prediction be higher than 80.00% on 2025-12-21
for Q31336 (Democrats favored on Kalshi in last week of 2025)?
"""

from datetime import datetime, timedelta

# Known data points
current_date = datetime(2025, 12, 8)
target_date = datetime(2025, 12, 21)
days_until_target = (target_date - current_date).days

print(f"Current Date: {current_date.strftime('%Y-%m-%d')}")
print(f"Target Date: {target_date.strftime('%Y-%m-%d')}")
print(f"Days Until Target: {days_until_target}")
print()

# Two possible scenarios for current prediction
scenario_1_current = 0.80  # Background says 80% as of Dec 6
scenario_2_current = 0.72  # Perplexity says ~72% currently

threshold = 0.80

print("=== SCENARIO ANALYSIS ===\n")

print("Scenario 1: Current prediction is still ~80%")
print(f"  Current: {scenario_1_current*100:.1f}%")
print(f"  Threshold: {threshold*100:.1f}%")
print(f"  Distance to threshold: {(threshold - scenario_1_current)*100:.1f} percentage points")
print(f"  Status: Already at threshold, needs to stay above or rise")
print()

print("Scenario 2: Current prediction dropped to ~72%")
print(f"  Current: {scenario_2_current*100:.1f}%")
print(f"  Threshold: {threshold*100:.1f}%")
print(f"  Distance to threshold: {(threshold - scenario_2_current)*100:.1f} percentage points")
print(f"  Status: Needs to rise by 8 percentage points")
print()

# Historical context: Related Metaculus predictions
print("=== RELATED METACULUS PREDICTIONS ===\n")
related_questions = {
    "Q31336 (target question)": {"current": 0.72, "note": "Democrats favored on Kalshi last week of 2025"},
    "Q39354 (archived version)": {"current": 0.551, "note": "Closed version of same question"},
    "Q11045": {"current": 0.55, "note": "Will Democrat win 2028 election?"},
    "Q40567": {"current": 0.525, "note": "Which party wins 2028? (Dem vs Rep)"},
}

for q, data in related_questions.items():
    print(f"{q}: {data['current']*100:.1f}%")
    print(f"  {data['note']}")
    print()

# Analysis: What needs to happen for prediction to exceed 80%?
print("=== WHAT NEEDS TO HAPPEN FOR >80% PREDICTION? ===\n")

print("For prediction to rise from 72% to >80%:")
print("  1. Forecasters need NEW INFORMATION suggesting Democrats will be favored")
print("  2. Information must be significant enough to shift 8+ percentage points")
print("  3. Must happen within 13 days")
print()

# Potential catalysts
print("Potential Catalysts (next 13 days):")
catalysts = [
    ("Kalshi market shifts toward Democrats", "High impact - direct measure"),
    ("New polling showing Democratic strength", "Medium impact - indirect signal"),
    ("Major Republican controversy/scandal", "Medium-High impact"),
    ("Trump administration negative developments", "Medium impact"),
    ("Major Democratic candidate announcement", "Medium impact"),
    ("Economic data favoring Democrats", "Low-Medium impact"),
]

for catalyst, impact in catalysts:
    print(f"  • {catalyst}")
    print(f"    Impact: {impact}")
print()

# Counter-factors
print("Factors Working Against Rise to >80%:")
counter_factors = [
    ("Recent trend appears downward (80% → 72%)", "Suggests momentum against rise"),
    ("Yale poll showed Vance very strong (51%)", "Recent negative signal"),
    ("Kalshi currently favors Republicans slightly", "Current state doesn't support high Dem probability"),
    ("Holiday season approaching", "Less political news, less forecaster activity"),
    ("Short time horizon", "Less time for major shifts"),
]

for factor, explanation in counter_factors:
    print(f"  • {factor}")
    print(f"    {explanation}")
print()

# Statistical considerations
print("=== STATISTICAL CONSIDERATIONS ===\n")

# If current is 72%, what's the probability it rises to >80%?
current_prob = 0.72
needed_rise = threshold - current_prob

print(f"Current prediction: {current_prob*100:.1f}%")
print(f"Needed rise: {needed_rise*100:.1f} percentage points")
print(f"Percentage increase needed: {(needed_rise/current_prob)*100:.1f}%")
print()

# Historical volatility considerations
print("Metaculus Prediction Volatility Considerations:")
print("  • Predictions weighted by recency → new forecasts have high impact")
print("  • Active questions can move 5-10 points on major news")
print("  • Close to resolution, predictions often converge to market reality")
print("  • Holiday period may reduce forecaster activity")
print()

# Base rates
print("=== BASE RATE ANALYSIS ===\n")
print("How often do Metaculus predictions rise 8+ points in 13 days?")
print("  • Common when: Major news, forecast error becomes clear, new data")
print("  • Uncommon when: Question well-calibrated, resolution near, low activity")
print()
print("This question:")
print("  • Resolution is near (17-23 days from now)")
print("  • Based on objective Kalshi market data (not subjective)")
print("  • Forecasters likely tracking Kalshi market closely")
print("  • Recent trend appears downward, not upward")
print()

# Conclusion setup
print("=== KEY INSIGHTS FOR FORECAST ===\n")
print("1. CRITICAL UNCERTAINTY: Is current prediction 80% or 72%?")
print("   → This fundamentally changes the forecast")
print()
print("2. If current = 72%:")
print("   → Needs significant positive movement (8 points)")
print("   → Recent trend appears negative (down from 80%)")
print("   → Would require new pro-Democrat information")
print("   → Probability: LOW (20-35%)")
print()
print("3. If current = 80%:")
print("   → Already at threshold")
print("   → Question becomes: will it stay above 80%?")
print("   → Recent news (Yale poll) slightly negative")
print("   → Probability: MODERATE (45-60%)")
print()
print("4. MOST LIKELY SCENARIO:")
print("   → Current prediction is likely 72-75% (not 80%)")
print("   → Recent negative signals (Yale poll, Kalshi market state)")
print("   → Short time frame limits major shifts")
print("   → Holiday period reduces activity")
print("   → Prediction likely stays in 70-78% range")
print()
print("PRELIMINARY FORECAST: 25-35% chance prediction exceeds 80% on Dec 21")
