"""
Analysis of community prediction trajectory for meta-forecasting question.

Question: Will the community prediction on Dec 1, 2025 be >10%?

Known data points:
- Nov 22, 2025: 10.00%
- Dec 1, 2025: Unknown (target)
- Dec 7, 2025: 28.0%
"""

from datetime import datetime, timedelta

# Data points
dates = [
    datetime(2025, 11, 22),
    datetime(2025, 12, 1),
    datetime(2025, 12, 7)
]

predictions = [10.0, None, 28.0]  # Dec 1 is unknown

# Calculate days from start
days_from_start = [(d - dates[0]).days for d in dates]
print("Timeline:")
print(f"Nov 22 (Day 0): 10.0%")
print(f"Dec 1 (Day {days_from_start[1]}): Unknown")
print(f"Dec 7 (Day {days_from_start[2]}): 28.0%")
print()

# Scenario 1: Linear interpolation
days_to_dec1 = days_from_start[1]
total_days = days_from_start[2]
fraction = days_to_dec1 / total_days

linear_prediction = 10.0 + (28.0 - 10.0) * fraction
print(f"Scenario 1 (Linear): {linear_prediction:.1f}%")
print(f"  - Assumption: Gradual, steady increase")
print(f"  - Dec 1 is {fraction:.1%} of the way from Nov 22 to Dec 7")
print()

# Scenario 2: Event-driven models
print("Scenario 2 (Event-driven):")

# 2a: Event occurred just before Dec 1 (Nov 28-30)
print(f"  2a. Event on Nov 28-30: Dec 1 prediction ≈ 25-28%")
print(f"      (Prediction already mostly updated)")

# 2b: Event occurred just after Dec 1 (Dec 2-3)
print(f"  2b. Event on Dec 2-3: Dec 1 prediction ≈ 10-12%")
print(f"      (Prediction not yet updated)")

# 2c: Event occurred right on Dec 1
print(f"  2c. Event on Dec 1: Dec 1 prediction ≈ 15-20%")
print(f"      (Partial update during the day)")
print()

# Scenario 3: Multiple smaller updates
print("Scenario 3 (Multiple updates):")
print(f"  - Several news items or forecaster updates")
print(f"  - More likely to follow linear or exponential trend")
print()

# Statistical reasoning
print("Statistical Analysis:")
print(f"  - Total increase: {28.0 - 10.0} percentage points")
print(f"  - Relative increase: {(28.0/10.0 - 1)*100:.0f}% (2.8x)")
print(f"  - Days from Nov 22 to Dec 1: {days_to_dec1}")
print(f"  - Days from Dec 1 to Dec 7: {days_from_start[2] - days_to_dec1}")
print()

# Probability assessment
print("=" * 60)
print("PROBABILITY ASSESSMENT")
print("=" * 60)
print()
print("Question: Will Dec 1 prediction be > 10.00%?")
print()
print("Scenarios favoring YES (>10%):")
print("  - Linear interpolation: 20.8% ✓")
print("  - Event before Dec 1: 25-28% ✓")
print("  - Event on Dec 1: 15-20% ✓")
print("  - Multiple updates: likely >10% ✓")
print()
print("Scenarios favoring NO (≤10%):")
print("  - Event after Dec 1: 10-12%")
print("  - No update until Dec 2+")
print()

# Bayesian reasoning
print("Bayesian Analysis:")
print()
print("Prior: What's the base rate for such jumps?")
print("  - Large jumps (10% → 28%) are usually event-driven")
print("  - Event timing is crucial")
print()
print("Evidence weighting:")
print("  1. The jump is large (18 pp), suggesting a discrete event")
print("  2. Dec 1 is 60% through the time period")
print("  3. Metaculus users are active and update quickly")
print("  4. The question concerns Trump admin and media (volatile topic)")
print()

# Consider the timing distribution
print("Timing distribution of information:")
print("  - If information arrival is uniform: 60% chance it occurred by Dec 1")
print("  - If information tends to cluster: Could be concentrated in any period")
print("  - News cycles: More likely on weekdays")
print()

# Check what day of week Dec 1 was
dec1 = datetime(2025, 12, 1)
day_name = dec1.strftime("%A")
print(f"Dec 1, 2025 was a {day_name}")
print()

# Final probability estimate
print("=" * 60)
print("FINAL ESTIMATE")
print("=" * 60)
print()
print("Factors supporting high probability (>70%):")
print("  ✓ Dec 1 is 60% through the timeline")
print("  ✓ Large jumps usually spread over multiple days")
print("  ✓ Metaculus forecasters are active and responsive")
print("  ✓ Linear interpolation gives 20.8% (well above 10%)")
print()
print("Factors supporting lower probability (30-50%):")
print("  ✗ Could have been a single event after Dec 1")
print("  ✗ Weekend vs weekday timing matters")
print()
print("RECOMMENDED PROBABILITY: 70-80%")
print()
print("Reasoning: It's more likely than not that some information")
print("emerged between Nov 22 and Dec 1 that pushed the prediction")
print("above 10%. The large jump to 28% by Dec 7 suggests either:")
print("  (a) Gradual accumulation of information, or")
print("  (b) A major event that likely had precursor signals")
print()
print("Even if the main event was after Dec 1, there may have been")
print("enough activity or preliminary information to push above 10%.")
