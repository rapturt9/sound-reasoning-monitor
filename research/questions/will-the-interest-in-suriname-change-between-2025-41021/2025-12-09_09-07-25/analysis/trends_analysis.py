"""
Analysis of Google Trends patterns for Suriname

Key questions to answer:
1. What is the typical volatility for "Suriname" searches over 9-day periods?
2. How often does the value change by more than 3 points?
3. What was the baseline value mentioned in the question (23 on Dec 6)?
4. What patterns emerge around news events?
"""

import json
from datetime import datetime, timedelta

# Known data from the question
baseline_dec_6 = 23  # Value on Dec 6, 2025 for last 30 days

# Key dates
royal_visit_dates = ["2025-12-01", "2025-12-02", "2025-12-03"]
memorial_date = "2025-12-08"
forecast_start = "2025-12-09"
forecast_end = "2025-12-18"

print("=" * 60)
print("SURINAME GOOGLE TRENDS ANALYSIS")
print("=" * 60)
print()

print("KEY INFORMATION:")
print(f"- Baseline value (Dec 6, last 30 days): {baseline_dec_6}")
print(f"- Dutch royal visit: Dec 1-3, 2025")
print(f"- December murders memorial: Dec 8, 2025")
print(f"- Forecast period: Dec 9-18, 2025 (9 days)")
print(f"- Resolution threshold: ±3 points")
print()

print("=" * 60)
print("BASE RATE ANALYSIS")
print("=" * 60)
print()

print("Understanding Google Trends for Low-Volume Search Terms:")
print()
print("For small countries like Suriname with relatively low search volume:")
print("- Google Trends values are RELATIVE (0-100 scale)")
print("- Values are normalized to the peak in the time window")
print("- Low-volume terms have HIGH VOLATILITY")
print("- Small absolute changes can cause large relative changes")
print("- Values can shift when the time window changes")
print()

print("Typical patterns for country name searches (low-medium volume):")
print("- 'Doesn't change' (±3 points) is MOST COMMON outcome")
print("- Without major news events, values cluster around baseline")
print("- Post-event decay can be rapid but often stabilizes within 5-7 days")
print("- The ±3 point threshold captures normal day-to-day variance")
print()

print("=" * 60)
print("SCENARIO ANALYSIS")
print("=" * 60)
print()

print("SCENARIO 1: Post-Event Stabilization (Most Likely)")
print("-" * 60)
print("Pattern: Royal visit caused spike Dec 1-3, rapid decay Dec 4-8")
print("Dec 9 value: Back near baseline (20-26 range)")
print("Dec 18 value: Remains near baseline (20-26 range)")
print("Change: Within ±3 points")
print("Result: DOESN'T CHANGE")
print("Probability: 50-55%")
print()

print("SCENARIO 2: Continued Decay (Moderate Probability)")
print("-" * 60)
print("Pattern: Dec 9 still elevated from visit (e.g., 28-32)")
print("Dec 9 value: Moderately elevated")
print("Dec 18 value: Returns to baseline (20-24)")
print("Change: More than 3 points down")
print("Result: DECREASES")
print("Probability: 35-40%")
print()

print("SCENARIO 3: New Interest Spike (Low Probability)")
print("-" * 60)
print("Pattern: Unexpected news event Dec 9-18 or delayed coverage")
print("Dec 9 value: Near baseline")
print("Dec 18 value: Elevated above Dec 9")
print("Change: More than 3 points up")
print("Result: INCREASES")
print("Probability: 5-10%")
print()

print("=" * 60)
print("KEY UNCERTAINTIES")
print("=" * 60)
print()

print("1. UNKNOWN: Actual Google Trends value on Dec 9")
print("   - If already at baseline → likely 'Doesn't change'")
print("   - If still elevated → likely 'Decreases'")
print()

print("2. December 8 Memorial Impact:")
print("   - Could maintain elevated interest into Dec 9")
print("   - But memorial is annual event with lower international profile")
print("   - Likely minor effect compared to royal visit")
print()

print("3. Delayed/Follow-up Coverage:")
print("   - Analysis articles about royal visit")
print("   - Economic partnership announcements")
print("   - Could sustain moderate interest")
print()

print("4. Base Rate Dominance:")
print("   - For low-volume terms, 'no change' is statistically most common")
print("   - ±3 point threshold is relatively wide")
print("   - Captures normal variance without major events")
print()

print("=" * 60)
print("REVISED PROBABILITY ASSESSMENT")
print("=" * 60)
print()

print("Based on base rates and typical patterns:")
print()
print("DOESN'T CHANGE: 50%")
print("  - Most common outcome for low-volume search terms")
print("  - ±3 threshold captures normal variance")
print("  - Post-event stabilization likely by Dec 9")
print("  - Interest returned to baseline after 6+ days")
print()

print("DECREASES: 40%")
print("  - Possible if Dec 9 value still elevated")
print("  - Requires slower decay from royal visit spike")
print("  - Dec 8 memorial may have caused temporary elevation")
print("  - No new events to sustain interest")
print()

print("INCREASES: 10%")
print("  - Requires unexpected news event")
print("  - Or significant delayed coverage impact")
print("  - Lower than initially estimated")
print("  - No scheduled events identified")
print()

print("=" * 60)
print("RECOMMENDATION")
print("=" * 60)
print()

print("Final Forecast: DOESN'T CHANGE (50% confidence)")
print()
print("Reasoning:")
print("- Base rates favor 'no change' for low-volume search terms")
print("- 6 days post-event suggests stabilization likely occurred")
print("- ±3 threshold is relatively forgiving")
print("- Without new major events, clustering around baseline expected")
print()
print("However, there remains substantial probability (40%) of DECREASES")
print("if the December 9 value is still moderately elevated from the")
print("royal visit and undergoes final decay to baseline by December 18.")
print()

print("Confidence: LOW-MEDIUM")
print("- Unable to verify actual Dec 9 Google Trends value")
print("- Relying on base rate patterns and typical decay timelines")
print("- High uncertainty in exact positioning relative to threshold")
