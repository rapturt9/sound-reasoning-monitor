"""
Analysis of 1-Month Treasury Yield (DGS1MO) for December 17, 2025 forecast
"""

import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# Recent historical data (early December 2025)
recent_data = {
    'dates': ['2025-12-01', '2025-12-02', '2025-12-03', '2025-12-04', '2025-12-05', '2025-12-08'],
    'values': [3.98, 3.90, 3.83, 3.83, 3.82, 3.82]
}

# Historical context - November 2025
november_data = {
    'dates': ['2025-11-20', '2025-11-21', '2025-11-24', '2025-11-25', '2025-11-26', '2025-11-28'],
    'values': [4.04, 4.03, 4.03, 4.04, 4.06, 4.05]
}

# October 2025 reference points
october_avg = 4.15  # Approximate average for October

print("=" * 80)
print("1-MONTH TREASURY YIELD FORECAST ANALYSIS")
print("Target Date: December 17, 2025")
print("=" * 80)

# Current state analysis
current_value = recent_data['values'][-1]
week_start = recent_data['values'][0]
decline_this_week = week_start - current_value

print("\n1. RECENT TREND ANALYSIS")
print("-" * 80)
print(f"Current value (Dec 8): {current_value:.2f}%")
print(f"Week start (Dec 1): {week_start:.2f}%")
print(f"Decline this week: {decline_this_week:.2f} percentage points")
print(f"Average Nov level: ~{np.mean(november_data['values']):.2f}%")
print(f"Oct average: ~{october_avg:.2f}%")

# Calculate volatility
daily_changes = np.diff(recent_data['values'])
volatility = np.std(daily_changes)
avg_abs_change = np.mean(np.abs(daily_changes))

print(f"\nDaily volatility (std dev): {volatility:.3f} percentage points")
print(f"Average absolute daily change: {avg_abs_change:.3f} percentage points")

print("\n2. FED MEETING IMPACT ANALYSIS")
print("-" * 80)
print("FOMC Meeting: December 9-10, 2025")
print("Expected decision: 25bp rate cut (87-89% probability)")
print("Current Fed Funds Rate: 4.00-4.25%")
print("Expected post-meeting rate: 3.75-4.00%")

# Historical pattern: 1-month yields typically track Fed Funds lower bound closely
fed_funds_current_lower = 4.00
fed_funds_expected_lower = 3.75
expected_decline_from_fed = 0.25

print(f"\nExpected Fed rate decline: {expected_decline_from_fed:.2f} percentage points")
print("Historical pattern: 1-month yields typically decline 15-25bp following Fed cuts")
print("But effect may be partially priced in (yield already down from 3.98% to 3.82%)")

# Already priced in
already_declined = week_start - current_value
print(f"\nAlready priced in this week: {already_declined:.2f} percentage points")
print(f"Additional room for decline: ~{expected_decline_from_fed - already_declined:.2f} percentage points")

print("\n3. DECEMBER 17 FORECAST SCENARIOS")
print("-" * 80)

# Days from Dec 8 to Dec 17 = 9 days (including 2 weekend days)
# Trading days: approximately 6-7 days
days_ahead = 9
trading_days = 6

# Scenario 1: Continued decline post-FOMC (dovish)
# If Fed cuts and signals more cuts ahead
scenario_1_decline = 0.10  # Additional 10bp decline
scenario_1_value = current_value - scenario_1_decline

# Scenario 2: Modest decline (base case)
# Fed cuts but signals pause, partial mean reversion
scenario_2_decline = 0.05  # Additional 5bp decline
scenario_2_value = current_value - scenario_2_decline

# Scenario 3: Stabilization / slight increase (hawkish guidance)
# Fed cuts but very hawkish on future, yields tick up
scenario_3_change = 0.03  # Slight increase
scenario_3_value = current_value + scenario_3_change

# Scenario 4: Volatile/neutral (uncertain)
# Markets digest mixed signals, stays near current
scenario_4_value = current_value

print(f"\nScenario 1 (Dovish): {scenario_1_value:.2f}% [Fed cuts with dovish guidance]")
print(f"Scenario 2 (Base case): {scenario_2_value:.2f}% [Fed cuts, cautious guidance]")
print(f"Scenario 3 (Hawkish): {scenario_3_value:.2f}% [Fed cuts, hawkish guidance]")
print(f"Scenario 4 (Neutral): {scenario_4_value:.2f}% [Stays near current level]")

# Weighted probability forecast
prob_dovish = 0.20  # Less likely given division on FOMC
prob_base = 0.45    # Most likely - cut but cautious
prob_hawkish = 0.25 # Substantial chance given inflation concerns
prob_neutral = 0.10 # Some chance of no significant movement

weighted_forecast = (
    prob_dovish * scenario_1_value +
    prob_base * scenario_2_value +
    prob_hawkish * scenario_3_value +
    prob_neutral * scenario_4_value
)

print(f"\n4. WEIGHTED CENTRAL FORECAST")
print("-" * 80)
print(f"Central estimate: {weighted_forecast:.2f}%")
print(f"Probability weights: Dovish={prob_dovish}, Base={prob_base}, Hawkish={prob_hawkish}, Neutral={prob_neutral}")

# Calculate reasonable ranges for distribution
# Standard deviation based on scenario spread
scenarios = np.array([scenario_1_value, scenario_2_value, scenario_3_value, scenario_4_value])
scenario_std = np.std(scenarios)

print(f"\nScenario spread (std dev): {scenario_std:.3f} percentage points")

# For percentile distribution, consider:
# - Current trend momentum
# - Fed meeting uncertainty
# - Historical volatility
# - Bounds: [3.34628, 5.1635]

print("\n5. DISTRIBUTION PARAMETERS")
print("-" * 80)

# Central estimate around weighted forecast
central = weighted_forecast  # ~3.78

# Lower bound considerations:
# - Strong dovish scenario could push to ~3.65-3.70
# - Very unlikely to go below 3.60 given Fed caution
lower_5th = 3.68
lower_25th = 3.74

# Upper bound considerations:
# - Hawkish surprise could push back to 3.90-3.95
# - Unlikely to return to 4.00+ in just one week
upper_75th = 3.84
upper_95th = 3.92

print(f"Central (50th percentile): {central:.2f}%")
print(f"Lower bound (5th percentile): {lower_5th:.2f}%")
print(f"Lower quartile (25th): {lower_25th:.2f}%")
print(f"Upper quartile (75th): {upper_75th:.2f}%")
print(f"Upper bound (95th percentile): {upper_95th:.2f}%")

# Key factors summary
print("\n6. KEY FACTORS & RISKS")
print("-" * 80)
print("Downward pressure (lower yields):")
print("  + Fed rate cut expected (87-89% probability)")
print("  + Softening labor market")
print("  + Recent downward trend momentum")
print("  + Inflation moderating toward target")

print("\nUpward pressure (higher yields):")
print("  + Inflation still above 2% target (2.8% PCE)")
print("  + FOMC internal division suggests hawkish elements")
print("  + Fed may signal pause in 2026 cuts")
print("  + Long-term yields rising despite cuts")
print("  + Much of cut already priced in")

print("\nUncertainty factors:")
print("  + Unprecedented FOMC division")
print("  + Chair Powell's forward guidance critical")
print("  + Economic data releases before Dec 17")
print("  + Market reaction to Fed's 2026 dot plot")

print("\n7. CONFIDENCE ASSESSMENT")
print("-" * 80)
print("Confidence level: MEDIUM")
print("Reasoning:")
print("  - High certainty on Dec 10 rate cut (87-89% odds)")
print("  - Moderate uncertainty on market reaction to guidance")
print("  - Fed's forward guidance could swing yields ±10-15bp")
print("  - Central estimate relatively robust around 3.75-3.80%")
print("  - Tail risks exist but constrained by Fed's gradualism")

# Generate percentile distribution for submission
print("\n8. SUGGESTED PERCENTILE DISTRIBUTION")
print("-" * 80)

percentiles = {
    "1": 3.60,   # Very dovish outcome
    "5": 3.68,   # Dovish with strong guidance
    "10": 3.71,  # Moderately dovish
    "20": 3.74,  # Slight dovish lean
    "25": 3.75,  # Lower quartile
    "30": 3.76,  # Below median
    "40": 3.77,  # Approaching median
    "50": 3.78,  # Central estimate (median)
    "60": 3.79,  # Above median
    "70": 3.81,  # Upper-middle
    "75": 3.83,  # Upper quartile
    "80": 3.85,  # Moderately hawkish
    "90": 3.90,  # Hawkish guidance
    "95": 3.94,  # Very hawkish
    "99": 4.02   # Extreme hawkish surprise
}

print("\nPercentile | Value")
print("-" * 30)
for pct, value in percentiles.items():
    print(f"  {pct:>3}%     | {value:.2f}%")

print("\n9. REASONING SUMMARY FOR SUBMISSION")
print("-" * 80)
print("""
The 1-month Treasury yield has declined from 3.98% (Dec 1) to 3.82% (Dec 8),
partially pricing in the widely expected 25bp Fed rate cut on Dec 10. Central
forecast of 3.78% for Dec 17 reflects:

1) Additional modest decline post-FOMC meeting (5-10bp)
2) Fed's likely cautious forward guidance tempering decline
3) Inflation at 2.8% constraining aggressive dovishness
4) FOMC division suggesting limited commitment to future cuts

Distribution spans 3.60-4.02% (1st-99th percentile) reflecting uncertainty
around Fed's 2026 guidance and market reaction. Base case assumes Fed cuts
but signals pause, keeping yields in 3.75-3.85% range.
""")

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)

# Visualization
fig, axes = plt.subplots(2, 1, figsize=(12, 10))

# Plot 1: Recent trend
ax1 = axes[0]
dates_all = november_data['dates'] + recent_data['dates']
values_all = november_data['values'] + recent_data['values']
ax1.plot(range(len(dates_all)), values_all, 'bo-', linewidth=2, markersize=8, label='Historical')
ax1.axhline(y=weighted_forecast, color='r', linestyle='--', linewidth=2, label=f'Dec 17 Forecast: {weighted_forecast:.2f}%')
ax1.axhline(y=current_value, color='g', linestyle=':', linewidth=1.5, label=f'Current (Dec 8): {current_value:.2f}%')
ax1.fill_between(range(len(dates_all)), 3.68, 3.94, alpha=0.2, color='gray', label='90% Confidence Interval')
ax1.set_xlabel('Date Index', fontsize=12)
ax1.set_ylabel('Yield (%)', fontsize=12)
ax1.set_title('1-Month Treasury Yield: Recent Trend & Forecast', fontsize=14, fontweight='bold')
ax1.legend(fontsize=10)
ax1.grid(True, alpha=0.3)

# Plot 2: Scenario distribution
ax2 = axes[1]
scenario_labels = ['Dovish\n3.72%', 'Base\n3.77%', 'Hawkish\n3.85%', 'Neutral\n3.82%']
scenario_values = [scenario_1_value, scenario_2_value, scenario_3_value, scenario_4_value]
scenario_probs = [prob_dovish, prob_base, prob_hawkish, prob_neutral]
colors = ['green', 'blue', 'red', 'gray']

bars = ax2.bar(scenario_labels, scenario_probs, color=colors, alpha=0.7, edgecolor='black')
ax2.set_ylabel('Probability', fontsize=12)
ax2.set_title('December 17 Forecast: Scenario Probabilities', fontsize=14, fontweight='bold')
ax2.set_ylim(0, 0.6)

# Add value labels on bars
for i, (bar, val, prob) in enumerate(zip(bars, scenario_values, scenario_probs)):
    height = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width()/2., height + 0.02,
             f'{prob:.0%}',
             ha='center', va='bottom', fontsize=11, fontweight='bold')

ax2.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig('/home/runner/work/sound-reasoning-monitor/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-41023/2025-12-09_13-16-54/analysis/forecast_visualization.png',
            dpi=150, bbox_inches='tight')
print("\nVisualization saved to: analysis/forecast_visualization.png")
