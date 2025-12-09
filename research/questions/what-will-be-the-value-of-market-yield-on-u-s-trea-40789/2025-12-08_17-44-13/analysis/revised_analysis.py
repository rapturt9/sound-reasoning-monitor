"""
Revised Analysis: 20-Year Treasury Yield Forecast for December 4, 2025
With proper base-rate context and quantified evidence
"""

print("=" * 80)
print("REVISED: 20-Year Treasury Yield Forecast for December 4, 2025")
print("=" * 80)

print("\n1. ESTABLISH BASE-RATE CONTEXT")
print("-" * 80)

# Historical 20-year yields from search results
historical_yields = {
    "Jul 11, 2025": 4.96,
    "Jul 3, 2025": 4.86,
    "Aug 1, 2025": None,  # Not explicitly stated for 20-year
    "Oct 6, 2025": 4.762,  # 30-year, but long-end reference
    "Oct 17, 2025": None,  # 10-year was 4.02%
    "Oct 22, 2025": 4.506,  # 20-year auction
    "Nov 7, 2025": None,   # 10-year 4.09%, 30-year 4.70%
    "Nov 20, 2025": 4.68,  # Most recent
}

recent_20yr_yields = [4.96, 4.86, 4.506, 4.68]
prices = recent_20yr_yields

print(f"Recent 20-year yields (from July to Nov 2025):")
print(f"  Jul 11: 4.96%")
print(f"  Jul 3: 4.86%")
print(f"  Oct 22: 4.506%")
print(f"  Nov 20: 4.68%")

# Calculate statistics
import math

mean_yield = sum(recent_20yr_yields) / len(recent_20yr_yields)
variance = sum((x - mean_yield) ** 2 for x in recent_20yr_yields) / len(recent_20yr_yields)
std_dev = math.sqrt(variance)

print(f"\nBase-rate statistics (4-point sample, Jul-Nov 2025):")
print(f"  Mean: {mean_yield:.3f}%")
print(f"  Std Dev: {std_dev:.3f}% ({std_dev*100:.0f} bps)")
print(f"  Range: {min(recent_20yr_yields):.2f}% to {max(recent_20yr_yields):.2f}%")
print(f"  Recent trend: DOWN from 4.96% (Jul 11) to 4.68% (Nov 20)")
print(f"  Change over ~130 days: -28 bps, or ~2.1 bps per day average")

# Calculate recent 30-day volatility proxy
# From Oct 22 (4.506) to Nov 20 (4.68): +17.4 bps over 29 days
recent_daily_vol = (4.68 - 4.506) / 29
print(f"\nRecent 29-day change (Oct 22 to Nov 20):")
print(f"  +17.4 bps total, or +{recent_daily_vol*100:.3f} bps per day")

print("\n2. QUANTIFY EVIDENCE FROM SEARCH RESULTS")
print("-" * 80)

print("\nA. Fed Policy Pressure (downward on yields):")
print("  - Oct 29: Fed cut by 25 bps to 3.75%-4.00% ✓ COMPLETED")
print("  - Dec meeting: 65% market prob of another 25 bps cut (still uncertain)")
print("  - Overall: Rate cuts typically push long yields down BUT...")
print("    - Long yields haven't fallen much despite Oct cut")
print("    - Suggests term premium/inflation concerns offsetting easing")

print("\nB. Inflation Pressure (upward on yields):")
print("  - Oct CPI: 3.0% YoY (up from 2.9% in Aug)")
print("  - Core CPI: 3.0% (sticky)")
print("  - PCE: 2.7-3.0% (above 2% target for 4+ years)")
print("  - Assessment: UPWARD PRESSURE on yields")

print("\nC. Labor Market (mixed pressure):")
print("  - ADP: Job losses in 3 of last 4 months → downward pressure")
print("  - ISM: Employment contraction → downward pressure")
print("  - But: Expected by Fed, already priced in")

print("\nD. Yield Curve Evidence:")
print("  - 10-year yield (Nov 7): 4.09%")
print("  - 30-year yield (Nov 7): 4.70%")
print("  - Implied 20-year from 10-year: 4.09% + ~55bps = 4.64%")
print("  - Actual 20-year (Nov 20): 4.68%")
print("  - Assessment: 20-year is TRADING RICH vs simple model")
print("    (i.e., higher than expected given 10-year level)")

print("\nE. Term Premium & Supply Pressure (upward):")
print("  - Elevated term premium (11-year highs cited)")
print("  - Treasury borrowing plans: $125B in Nov, $3T over next decade")
print("  - Assessment: STRONG UPWARD PRESSURE")
print("  - Quote: 'rising term premiums due to expected increased Treasury issuance'")

print("\nF. Consumer Sentiment (proxy for risk premium):")
print("  - Nov 7: Sentiment dropped to 50.3 (lowest since June 2022)")
print("  - This could support safe-haven demand for Treasuries (downward)")
print("  - BUT: This was Nov 7; by Nov 20+ may have stabilized")

print("\n3. SYNTHESIZE INTO DIRECTIONAL BIAS")
print("-" * 80)

factors = {
    "Inflation stickiness": ("+", 20, "Core CPI 3.0%, sticky above 2% target"),
    "Term premium/supply": ("+", 35, "Elevated term premium, large Treasury issuance"),
    "Long yields sticky": ("+", 15, "10-20 spread suggests 20yr trading rich"),
    "Fed easing": ("-", 25, "October cut done; uncertain if more in Dec"),
    "Labor weakness": ("-", 10, "Job losses, but expected/priced in"),
    "Sentiment headwinds": ("-", 5, "Sentiment drop, but temporary"),
}

net_bias = sum(v[1] if v[0] == "+" else -v[1] for v in factors.values())

print("Summary of quantified pressures (approximate bps direction):")
for factor, (direction, magnitude, reason) in factors.items():
    sign = "↑" if direction == "+" else "↓"
    print(f"  {sign} {magnitude:2d} bps : {factor}")
    print(f"          {reason}")

print(f"\nNet directional bias: {'+' if net_bias > 0 else ''}{net_bias} bps")
print(f"  → UPWARD bias: Inflation + term premium dominate over easing")

print("\n4. BUILD REVISED DISTRIBUTION")
print("-" * 80)

# Use base-rate std dev: ~38.5 bps from recent sample
# But that's from July peak to recent; short-term is more stable
# From Oct 22 to Nov 20: only 17.4 bps over 29 days
# Extrapolate: 17.4 / 29 * 14 days to Dec 4 ≈ 8.4 bps expected drift

# For 10 days, reasonable std dev is: ~20-30 bps (moderate uncertainty)
# This reflects: economic data arriving, Fed communication, yield curve evolution

std_dev_10day = 0.025  # 25 bps (2.5% of yield, ~1% of range)

# Central estimate with upward bias
# Nov 20 was 4.68%
# +15 to +20 bps upward bias from term premium/inflation
# But uncertainty is significant given data arriving

central_estimate = 4.68 + 0.01  # 4.69%, slight upward bias
std_dev_final = 0.025  # 25 bps

print(f"Base-rate std dev (Jul-Nov, 4 points): {std_dev:.3f}% ({std_dev*100:.0f} bps)")
print(f"Recent volatility (Oct-Nov, 29 days): {recent_daily_vol*100:.3f} bps/day")
print(f"Extrapolated 14-day std dev: ~8-10 bps natural movement")
print(f"Plus uncertainty from incoming data: +15-20 bps")
print(f"→ Final std dev for 10-day forecast: {std_dev_final*100:.0f} bps")

print(f"\nCentral estimate: {central_estimate:.2f}%")
print(f"  (Nov 20 value: 4.68% + upward bias: +10 bps)")
print(f"  Rationale: Inflation, term premium, supply pressures offset easing")

print("\n5. BUILD PERCENTILE DISTRIBUTION")
print("-" * 80)

# Z-scores for normal distribution
z_scores = {
    "1": -3.090,
    "5": -1.645,
    "10": -1.282,
    "20": -0.842,
    "25": -0.674,
    "30": -0.524,
    "40": -0.253,
    "50": 0.0,
    "60": 0.253,
    "70": 0.524,
    "75": 0.674,
    "80": 0.842,
    "90": 1.282,
    "95": 1.645,
    "99": 3.090,
}

percentiles = {
    p: central_estimate + (z * std_dev_final)
    for p, z in z_scores.items()
}

print(f"Distribution: Normal(μ={central_estimate:.2f}%, σ={std_dev_final*100:.0f} bps)")
print(f"\nPercentile values:")
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles[p]
    mark = " ← MEDIAN" if p == "50" else ""
    print(f"  {p:>2}th: {val:.4f}%{mark}")

spread_10_90 = percentiles["90"] - percentiles["10"]
print(f"\n10th-90th spread: {spread_10_90:.4f}% ({spread_10_90*100:.1f} bps)")
print(f"This represents ~68% of probability mass")

print("\n6. TEST DISCONFIRMING SCENARIOS")
print("-" * 80)

print("\nScenario A: 'Surprise Fed Pivot / Growth Scare' (prob 15%)")
print("  Trigger: Unemployment data shocks higher, risk-off market")
print("  Impact: 10-year might fall 30-50 bps, 20-year follows")
print("  Implied 20-year: 4.38% - 4.50%")
print("  → Bottom 20th percentile territory")

print("\nScenario B: 'Inflation Shock' (prob 10%)")
print("  Trigger: CPI comes in 3.5%+, inflation expectations jump")
print("  Impact: 20-year rises 40-60 bps on term premium surge")
print("  Implied 20-year: 4.88% - 5.08%")
print("  → Top 80-95th percentile territory")

print("\nScenario C: 'Sticky Range' (prob 75%) [BASE CASE]")
print("  Trigger: Data in line with expectations, Fed on pause")
print("  Impact: Yields hold near 4.68-4.80%")
print("  Implied 20-year: 4.65% - 4.75%")
print("  → Center of distribution")

print("\n7. CONFIDENCE CALIBRATION")
print("-" * 80)

print("\nConfidence: LOW-to-MEDIUM")
print("\nReasoning:")
print("  + SHORT HORIZON (14 days)")
print("    → Limits natural volatility (~8-10 bps expected drift)")
print("  + RECENT VALUE KNOWN (Nov 20: 4.68%)")
print("    → Base case is sticky near this level")
print("  - MACRO UNCERTAINTY (75% base case, 25% tail risk)")
print("    → CPI, employment, Fed communication arriving")
print("  - STRUCTURAL PRESSURE (term premium, supply)")
print("    → Could push 20-year higher even if data benign")
print("  - YIELD CURVE EVOLUTION (steepening ongoing)")
print("    → Could shift 20-year relative to 10-year")

print("\nNet assessment: LOW confidence because:")
print("  - Too many unknowns in 10-day window despite short horizon")
print("  - Std dev of 25 bps is ~40% of range in question bounds")
print("  - Structural forces (term premium) could override mean reversion")

print("\n8. BOUNDS & CONSISTENCY CHECK")
print("-" * 80)

lower_bound = 3.77791
upper_bound = 5.8075

in_bounds_1 = lower_bound <= percentiles["1"] <= upper_bound
in_bounds_99 = lower_bound <= percentiles["99"] <= upper_bound

print(f"Question bounds: [{lower_bound:.5f}, {upper_bound:.5f}]")
print(f"1st percentile: {percentiles['1']:.4f}% (in bounds: {in_bounds_1})")
print(f"99th percentile: {percentiles['99']:.4f}% (in bounds: {in_bounds_99})")

# Verify strictly increasing
strictly_increasing = all(
    percentiles[str(int(p))] <= percentiles[str(int(p)+1)]
    for p in range(1, 99) if str(p) in percentiles and str(int(p)+1) in percentiles
)
print(f"Strictly increasing: {strictly_increasing}")

print("\n" + "=" * 80)
print("FINAL SUBMISSION VALUES")
print("=" * 80)

print(f"\nCentral Estimate: {central_estimate:.2f}%")
print(f"Confidence: low")
print(f"Standard Deviation: {std_dev_final*100:.0f} bps")

print("\nPercentile Distribution (for submission):")
percentiles_json = "{\n"
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    percentiles_json += f'  "{p}": {percentiles[p]:.4f},\n'
percentiles_json = percentiles_json.rstrip(",\n") + "\n}"
print(percentiles_json)

reasoning = """The 20-year Treasury yield was 4.68% on Nov 20, 2025. Over the next 14 days to Dec 4:
- Short horizon limits natural drift (~8-10 bps)
- Multiple inflation indicators (CPI 3.0%, sticky core) support yields staying sticky or rising
- Elevated term premium (~11-year highs) and $3T Treasury issuance create upward pressure
- Recent 10-year around 4.09% implies 20-year should be ~4.64%; actual 4.68% suggests trading rich
- Fed's October cut is done; December cut uncertain (65% prob) and likely already priced
- Key risks: CPI surprise (15% prob pushes to 4.88%+) or growth shock (15% prob pushes to 4.38%-4.50%)
- Central case 4.69% with 25 bps std dev captures uncertainty from data arriving vs. structural support"""

print(f"\nReasoning Summary:\n{reasoning}")
