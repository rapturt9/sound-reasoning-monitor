"""
Analysis of Thailand-Cambodia conflict death rate trajectory
to assess probability of reaching 5,000 deaths threshold
"""

import datetime

# Key dates and data points
conflict_start = datetime.date(2025, 5, 1)  # Approximate start with tensions
july_conflict_start = datetime.date(2025, 7, 1)  # Approximate
july_conflict_end = datetime.date(2025, 7, 5)
july_deaths = 48

december_escalation_start = datetime.date(2025, 12, 7)
today = datetime.date(2025, 12, 9)
december_deaths_so_far = 6  # Conservative estimate

year_end = datetime.date(2025, 12, 31)
forecast_date = datetime.date(2025, 12, 17)

# Calculate death rates
july_days = (july_conflict_end - july_conflict_start).days + 1
july_death_rate = july_deaths / july_days

dec_days_so_far = (today - december_escalation_start).days + 1
dec_death_rate = december_deaths_so_far / dec_days_so_far

print("=" * 60)
print("THAILAND-CAMBODIA CONFLICT DEATH RATE ANALYSIS")
print("=" * 60)
print()

print("HISTORICAL DATA:")
print(f"July 2025 conflict: {july_deaths} deaths over {july_days} days")
print(f"Death rate: {july_death_rate:.2f} deaths/day")
print()

print("CURRENT SITUATION (Dec 7-9, 2025):")
print(f"December escalation: {december_deaths_so_far} deaths over {dec_days_so_far} days")
print(f"Death rate: {dec_death_rate:.2f} deaths/day")
print()

# Calculate what's needed to reach 5,000
total_deaths_2025 = july_deaths + december_deaths_so_far
deaths_needed = 5000 - total_deaths_2025
days_remaining = (year_end - today).days

print("THRESHOLD ANALYSIS:")
print(f"Total deaths in 2025 so far: {total_deaths_2025}")
print(f"Deaths needed to reach 5,000: {deaths_needed}")
print(f"Days remaining in 2025: {days_remaining}")
print(f"Required death rate: {deaths_needed / days_remaining:.2f} deaths/day")
print()

# Compare scenarios
print("SCENARIO ANALYSIS:")
print(f"1. If July death rate continues ({july_death_rate:.2f}/day):")
projected_july_rate = total_deaths_2025 + (july_death_rate * days_remaining)
print(f"   Projected total: {projected_july_rate:.0f} deaths")
print(f"   Shortfall: {5000 - projected_july_rate:.0f} deaths")
print()

print(f"2. If December death rate continues ({dec_death_rate:.2f}/day):")
projected_dec_rate = total_deaths_2025 + (dec_death_rate * days_remaining)
print(f"   Projected total: {projected_dec_rate:.0f} deaths")
print(f"   Shortfall: {5000 - projected_dec_rate:.0f} deaths")
print()

# Calculate multiplier needed
current_avg_rate = (july_death_rate + dec_death_rate) / 2
multiplier_needed = (deaths_needed / days_remaining) / current_avg_rate

print(f"3. Multiplier needed from current average rate ({current_avg_rate:.2f}/day):")
print(f"   Need to increase death rate by {multiplier_needed:.1f}x")
print()

# Historical comparisons
print("HISTORICAL CONTEXT FOR COMPARISON:")
print("- Ukraine (2022-2025): ~1,000+ deaths/day in intense periods")
print("- Gaza (2023-2024): ~100-200 deaths/day average")
print("- Syria civil war peak (2013-2014): ~100-200 deaths/day")
print(f"- Thailand-Cambodia would need: {deaths_needed / days_remaining:.0f} deaths/day")
print()

# Probability assessment
print("=" * 60)
print("PROBABILITY ASSESSMENT")
print("=" * 60)
print()
print("For Thailand-Cambodia to reach 5,000 deaths by Dec 31:")
print(f"- Current trajectory: ~{projected_dec_rate:.0f} total deaths")
print(f"- Would need ~{multiplier_needed:.0f}x escalation from current rate")
print(f"- This would require full-scale war with modern weapons")
print(f"- July conflict killed {july_deaths} in {july_days} days before ceasefire")
print(f"- International mediation efforts (Malaysia, U.S.) ongoing")
print()
print("Conclusion: Extremely unlikely (<1%) that conflict reaches 5,000 deaths")
print("=" * 60)
