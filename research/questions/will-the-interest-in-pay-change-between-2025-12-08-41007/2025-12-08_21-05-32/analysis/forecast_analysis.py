"""
Analysis of Google Trends "pay" search interest patterns
December 8-19, 2025 forecast period
"""

import datetime

# Key information from question
baseline_date = datetime.date(2025, 12, 8)  # Today - baseline measurement
forecast_end = datetime.date(2025, 12, 19)
baseline_value = 79  # Given in question (as of Dec 6, comparing to last 30 days)
change_threshold = 3  # Values within ±3 are "no change"

# Resolution criteria
# "Increases" if Dec 19 > Dec 8 + 3
# "Doesn't change" if Dec 19 is within ±3 of Dec 8
# "Decreases" if Dec 19 < Dec 8 - 3

print("=" * 60)
print("FORECAST ANALYSIS: Google Trends 'pay' interest")
print("=" * 60)
print(f"Baseline date: {baseline_date} (TODAY)")
print(f"Forecast date: {forecast_end}")
print(f"Forecast period: {(forecast_end - baseline_date).days} days")
print(f"Baseline value (Dec 6): {baseline_value}")
print(f"Change threshold: ±{change_threshold}")
print()

# Key events during forecast period
print("KEY EVENTS DURING FORECAST PERIOD (Dec 8-19):")
print("-" * 60)
print("Dec 8 (TODAY):  Baseline measurement")
print("Dec 10:         US federal pay date")
print("Dec 13:         US Pay Period 26 ends (Q4 end)")
print("Dec 15:         Peru gratification deadline")
print("Dec 18:         Argentina aguinaldo deadline")
print("Dec 19:         US W-2 cutoff date (END OF FORECAST)")
print()

# US-specific factors (geo=US in question)
print("US-SPECIFIC FACTORS (geo=US):")
print("-" * 60)
print("✓ Regular payroll cycle dates: Dec 10, Dec 19")
print("✓ W-2 cutoff on Dec 19 (year-end processing)")
print("✓ No mandatory year-end bonus (unlike Latin America/Europe)")
print("✓ Holiday shopping payment activity")
print("✓ Pre-Christmas bill payment period")
print()

# Directional factors
print("DIRECTIONAL FACTORS:")
print("-" * 60)

factors_increase = [
    "Dec 10 is federal pay date (2 days after baseline)",
    "Dec 19 is W-2 cutoff AND pay date (critical date)",
    "Mid-December is typical for year-end payroll activity",
    "Holiday shopping drives payment/bill payment searches",
    "Pre-Christmas period = financial activity peak",
    "Dec 19 marks end of forecast = likely higher than Dec 8"
]

factors_decrease = [
    "Baseline (Dec 8) may capture weekend effect (Sunday)",
    "If Dec 8 is artificially high, regression to mean likely",
    "Post-holiday period (after Dec 25) would see decline",
    "But forecast ends Dec 19, before major holiday"
]

factors_stable = [
    "US doesn't have dramatic bonus deadlines like other countries",
    "Regular bi-weekly payroll may smooth out variation",
    "'Pay' is very common search term with stable baseline",
    "±3 threshold is relatively narrow (3.8% of baseline value)"
]

print("\nFACTORS FOR INCREASE:")
for i, factor in enumerate(factors_increase, 1):
    print(f"  {i}. {factor}")

print("\nFACTORS FOR DECREASE:")
for i, factor in enumerate(factors_decrease, 1):
    print(f"  {i}. {factor}")

print("\nFACTORS FOR STABILITY:")
for i, factor in enumerate(factors_stable, 1):
    print(f"  {i}. {factor}")

print()
print("=" * 60)
print("FORECAST LOGIC:")
print("=" * 60)
print("""
1. December 8 (baseline) is early in the monthly pay cycle
2. December 19 (forecast target) coincides with:
   - Federal EFT pay date
   - W-2 cutoff (major year-end processing event)
   - End of work week before Christmas week

3. The period Dec 8→19 captures:
   - One federal pay date (Dec 10)
   - Increasing pre-Christmas financial activity
   - Year-end payroll processing peak

4. US context (geo=US) means:
   - No dramatic Latin American aguinaldo spike
   - Steady, work-cycle driven pattern
   - But Dec 19 is objectively more significant than Dec 8

5. The ±3 threshold is narrow (3.8% change)
   - Small movements can trigger "increase" or "decrease"
   - Dec 19 being a major payroll date makes increase likely

CONCLUSION:
December 19 is objectively a more significant pay-related date than
December 8, due to coincidence of federal pay date + W-2 cutoff.
The forecast period captures increasing pre-holiday financial activity.

Most likely: INCREASE (Dec 19 > Dec 8 + 3)
Secondary: DOESN'T CHANGE (within ±3)
Unlikely: DECREASE (Dec 19 < Dec 8 - 3)
""")

# Probability estimation
print("=" * 60)
print("PROBABILITY ASSESSMENT:")
print("=" * 60)
print("""
Base rates and reasoning:

INCREASE probability: 55-65%
- Dec 19 is major payroll date (W-2 cutoff + pay date)
- Period captures pre-Christmas financial activity peak
- Movement from early-month to mid-month typically positive
- But: ±3 threshold is tight, requires >3.8% increase

DOESN'T CHANGE probability: 25-35%
- US patterns are relatively stable (no bonus shock)
- ±3 is narrow window but still 3.8% range
- 'Pay' is common evergreen term
- Regular payroll cycles may dampen variation

DECREASE probability: 5-15%
- Would require Dec 8 to be anomalously high
- Unlikely given Dec 8 is early in cycle
- Or Dec 19 to be anomalously low (contradicts W-2 cutoff)
- Less plausible given calendar positioning

Recommended forecast:
- Increase: 0.60 (60%)
- Doesn't change: 0.32 (32%)
- Decrease: 0.08 (8%)
""")
