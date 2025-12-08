"""
Forecast Analysis: Google Trends Interest in "Travel" Dec 8-20, 2025

Question: Will interest increase, stay the same, or decrease?
- Increases: value on Dec 20 is >3 points higher than Dec 8
- Doesn't change: value on Dec 20 is within ±3 of Dec 8
- Decreases: value on Dec 20 is >3 points lower than Dec 8

Baseline: Dec 6 value = 68 (relative to previous 30 days)
"""

# Key factors to consider
factors = {
    "increasing": [
        {
            "factor": "Google confirms searches spike during Christmas/NY period",
            "strength": "very_strong",
            "weight": 0.30,
            "notes": "Direct evidence from Google's own data that this period sees spikes"
        },
        {
            "factor": "Moving closer to Christmas (Dec 25) increases urgency",
            "strength": "strong",
            "weight": 0.20,
            "notes": "Dec 20 is 5 days before Christmas - last-minute booking window"
        },
        {
            "factor": "Dec 12 shopping events with travel deals",
            "strength": "moderate",
            "weight": 0.10,
            "notes": "Double 12 shopping festival drives travel searches"
        },
        {
            "factor": "TSA projecting busiest holiday season on record",
            "strength": "moderate",
            "weight": 0.10,
            "notes": "More people traveling = more searches"
        },
        {
            "factor": "Last-minute bookers still active in this window",
            "strength": "moderate",
            "weight": 0.10,
            "notes": "Not everyone books early - some wait until 2 weeks before"
        }
    ],
    "stable": [
        {
            "factor": "76% already booking earlier than last year",
            "strength": "strong",
            "weight": 0.20,
            "notes": "Many searches may have already occurred"
        },
        {
            "factor": "Dec 6 baseline (68) already elevated",
            "strength": "moderate",
            "weight": 0.15,
            "notes": "We're starting from an already high level"
        },
        {
            "factor": "Google Trends scales relatively",
            "strength": "moderate",
            "weight": 0.10,
            "notes": "Small movements possible even with increased absolute searches"
        }
    ],
    "decreasing": [
        {
            "factor": "Early bookers (42% book 1-3 months ago) already done",
            "strength": "weak",
            "weight": 0.05,
            "notes": "But last-minute bookers counterbalance this"
        },
        {
            "factor": "After Dec 20, too late for some Christmas travel",
            "strength": "weak",
            "weight": 0.05,
            "notes": "But Dec 20 itself is still in booking window"
        }
    ]
}

# Calculate weighted scores
increasing_score = sum(f["weight"] for f in factors["increasing"])
stable_score = sum(f["weight"] for f in factors["stable"])
decreasing_score = sum(f["weight"] for f in factors["decreasing"])

print("=== Weighted Factor Analysis ===")
print(f"\nFactors favoring INCREASE: {increasing_score:.2f}")
for f in factors["increasing"]:
    print(f"  - {f['factor']} ({f['strength']}): {f['weight']:.2f}")

print(f"\nFactors favoring STABLE: {stable_score:.2f}")
for f in factors["stable"]:
    print(f"  - {f['factor']} ({f['strength']}): {f['weight']:.2f}")

print(f"\nFactors favoring DECREASE: {decreasing_score:.2f}")
for f in factors["decreasing"]:
    print(f"  - {f['factor']} ({f['strength']}): {f['weight']:.2f}")

# Key considerations for Google Trends behavior
print("\n=== Google Trends Specific Considerations ===")
print("""
1. RELATIVE SCALING: Google Trends shows relative interest, not absolute
   - The 30-day window (Nov 20 - Dec 20) will be the scale
   - Peak value in that window = 100
   - If Dec 20 becomes the new peak, earlier values rescale DOWN
   - If an earlier date was peak, Dec 20 shows relative to that

2. THRESHOLD: Need >3 point movement for resolution
   - This is meaningful given typical day-to-day variation
   - Requires sustained change, not just noise

3. HISTORICAL PATTERN: Google confirms "spikes" during holiday period
   - We're moving INTO the spike period (toward Christmas)
   - Dec 8-20 represents the crescendo of holiday travel searches

4. CURRENT BASELINE: 68 on Dec 6
   - Already elevated but not peak (peak = 100)
   - Room for further increase as Christmas approaches
   - The question: will it cross 71 (increase) or drop below 65 (decrease)?
""")

# Probability reasoning
print("\n=== Probability Assessment ===")

# Key insight: Google's own data says searches SPIKE during Christmas period
# Dec 8-20 moves CLOSER to Christmas, so we expect continued elevation or increase

reasoning = """
STRONGEST EVIDENCE:
- Google's explicit statement that searches "spike" during Christmas/NY period
- We're moving FROM Dec 8 (17 days before Christmas) TO Dec 20 (5 days before)
- This is the PRIME last-minute booking window

AGAINST LARGE INCREASE:
- Starting point (68) already elevated
- Many early bookers already searched
- Relative scaling could dampen apparent movement

AGAINST DECREASE:
- Direct contradiction to Google's stated pattern
- Would require search interest to DROP as we approach Christmas
- Highly unlikely given all travel data showing peak season

MOST LIKELY: Either "Increases" or "Doesn't change"
- Increase if last-minute surge pushes Dec 20 above Dec 8 + 3
- Stable if both dates reflect similar high-level interest (±3 range)
- Decrease is least likely given patterns

Base probability estimate:
- Increases: 45% (strong evidence for continued rise toward Christmas)
- Doesn't change: 45% (already elevated, could plateau in high range)
- Decreases: 10% (contradicts stated patterns, least likely)
"""

print(reasoning)

# Calculate normalized probabilities ensuring they sum to 1.0 and meet constraints
print("\n=== Final Probability Calculation ===")

# Starting estimates based on analysis
base_increase = 0.45
base_stable = 0.45
base_decrease = 0.10

# Adjust for evidence strength
# Google's direct statement about spikes is VERY strong evidence
# The temporal direction (moving toward Christmas) is also strong
# But the elevated baseline suggests some stabilization possible

# Final probabilities
prob_increase = 0.50
prob_stable = 0.40
prob_decrease = 0.10

# Ensure valid range (0.001 to 0.999) and sum to 1.0
assert 0.001 <= prob_increase <= 0.999
assert 0.001 <= prob_stable <= 0.999
assert 0.001 <= prob_decrease <= 0.999
assert abs(prob_increase + prob_stable + prob_decrease - 1.0) < 0.001

print(f"Increases: {prob_increase:.3f} (50.0%)")
print(f"Doesn't change: {prob_stable:.3f} (40.0%)")
print(f"Decreases: {prob_decrease:.3f} (10.0%)")

print("\n=== Confidence Assessment ===")
print("""
CONFIDENCE: MEDIUM

Reasons for medium (not high) confidence:
1. Google Trends relative scaling can be unpredictable
2. We don't have historical Dec 8 value to compare
3. The ±3 threshold is somewhat arbitrary - close calls possible
4. Mix of early bookers (done) and late bookers (active) creates uncertainty

Reasons for medium (not low) confidence:
1. Strong direct evidence from Google about holiday search spikes
2. Clear temporal pattern (approaching Christmas = higher urgency)
3. Consistent data across multiple sources about peak travel season
4. Low probability of decrease given all evidence
""")
