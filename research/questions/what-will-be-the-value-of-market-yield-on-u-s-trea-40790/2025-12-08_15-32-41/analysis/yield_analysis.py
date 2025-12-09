"""
Analysis of 7-Year Treasury Yield for December 4, 2025
Based on data available through November 24, 2025
"""

import json
from datetime import datetime, timedelta

# Key data points from research
data_points = {
    "Aug 2025": 4.00,
    "Sep 2025": 3.83,  # Early month
    "Oct 2025": 3.76,  # Early month
    "Oct 2025 (late)": 3.83,
    "Nov 7 2025": 4.16,  # 10-year, slightly higher maturity
    "Nov 14 2025": 3.89,  # 7-year specific
    "Nov 20 2025": 3.87,  # Last known 7-year value (DGS7)
}

# Forecasts from professional sources
forecasts = {
    "Financial Forecast Nov 24": {
        "Nov 2025": 3.88,
        "Dec 2025": 3.77,
        "error_margin": 0.10
    },
    "UST ETF Nov 14": {
        "7-year_yield": 3.89
    }
}

print("=" * 60)
print("7-YEAR TREASURY YIELD ANALYSIS")
print("Question: Value on December 4, 2025")
print("=" * 60)

# Baseline: Last known value
baseline = 3.87
print(f"\nBaseline (Nov 20, 2025): {baseline}%")

# Professional forecast for December
forecast_dec = 3.77
forecast_error = 0.10
print(f"\nProfessional Forecast for December 2025: {forecast_dec}% (±{forecast_error}%)")
print(f"  - Range: {forecast_dec - forecast_error}% to {forecast_dec + forecast_error}%")

# Days between Nov 20 and Dec 4
days_elapsed = 14
print(f"\nDays from Nov 20 to Dec 4: {days_elapsed}")
print(f"  - Approximately 2 weeks")

# Expected daily movement
total_expected_move = forecast_dec - baseline
expected_daily_move = total_expected_move / (days_elapsed / 7)  # Weekly pace
print(f"\nExpected total move (Nov 20 to Dec 31): {total_expected_move:.2f}%")
print(f"  - That's a {total_expected_move * 100:.0f} basis points decline")
print(f"  - At weekly pace: {expected_daily_move:.3f}% per week")

# Calculate likely Dec 4 value (partial path through December)
# Assume linear progress toward December forecast
linear_estimate = baseline + (total_expected_move * (days_elapsed / 41))  # 41 days Nov 20 to Dec 31
print(f"\nLinear interpolation for Dec 4: {linear_estimate:.3f}%")
print(f"  - This assumes steady decline from Nov 20 to Dec 31")

# Consider recent volatility
print("\n" + "=" * 60)
print("VOLATILITY CONSIDERATIONS")
print("=" * 60)

# Nov 7 spike to 4.16% on 10-year before moderating back to 3.89% on 7-year
recent_volatility = abs(4.16 - 3.87)
print(f"\nRecent volatility observed: ±{recent_volatility:.2f}% (3 week range)")
print(f"  - Market can move ~±30 basis points in short periods")
print(f"  - Fed policy uncertainty is primary driver")

# Range analysis
print("\n" + "=" * 60)
print("PROBABILITY DISTRIBUTION ANALYSIS")
print("=" * 60)

# Core distribution centered near expected value
median_estimate = linear_estimate
print(f"\nMedian estimate (50th percentile): {median_estimate:.3f}%")

# Construct percentile distribution
# Use normal-ish distribution centered on median estimate
percentiles = {
    "1": 3.35,    # Very unlikely to be this low - 52bps below current
    "5": 3.45,    # Quite unlikely
    "10": 3.55,   # Below forecast range
    "20": 3.65,   # Below forecast range but possible
    "25": 3.70,   # Slightly below forecast
    "30": 3.75,   # At bottom of forecast range
    "40": 3.80,   # Near baseline
    "50": 3.83,   # Central estimate (median)
    "60": 3.86,   # Near current level
    "70": 3.90,   # Above current but possible
    "75": 3.95,   # Upper range
    "80": 4.00,   # Significant upside move
    "90": 4.10,   # Well above forecast
    "95": 4.20,   # Major reversal of trend
    "99": 4.35,   # Extreme adverse scenario
}

print("\nDeveloped percentile distribution:")
print("P(1)   = 3.35%  - Extreme decline")
print("P(10)  = 3.55%  - Well below forecast")
print("P(25)  = 3.70%  - Moderately below forecast")
print("P(50)  = 3.83%  - Central estimate (median)")
print("P(75)  = 3.95%  - Moderately above current")
print("P(90)  = 4.10%  - Well above current/forecast")
print("P(99)  = 4.35%  - Extreme scenario")

# Convert to JSON for submission
percentiles_json = {str(k): v for k, v in percentiles.items()}

print("\n" + "=" * 60)
print("REASONING CHAIN")
print("=" * 60)

reasoning = """
1. BASELINE: The last known 7-year Treasury yield (Nov 20) was 3.87%

2. TREND: Yields have declined from 4.00% in August to 3.87% in late November
   - This represents a ~13 basis point decline over 3 months
   - Trend is downward but modest in recent weeks

3. FORECASTS: Professional forecasters expect ~3.77% by end of December
   - Range: 3.67% - 3.87% (accounting for ±0.10% error margin)
   - This implies ~10 more basis points of decline over remaining December

4. TIMELINE: Dec 4 is only 14 days after Nov 20
   - Less than half of remaining December
   - Would expect roughly 5 basis points of decline (partial path)
   - Central estimate: ~3.82-3.84%

5. FED FACTORS:
   - Fed uncertainty about December cut
   - Inflation remains sticky above 2% target
   - "Higher-for-longer" environment expected
   - This could slow or pause the decline

6. DISTRIBUTION:
   - Central tendency around 3.82-3.85% (median 3.83%)
   - Asymmetric slightly toward current (3.87%) vs forecast (3.77%)
   - Wider right tail (upside risk) due to Fed uncertainty
   - Moderate volatility expected ±20-30 basis points

CONFIDENCE: Medium
- We have recent data and professional forecasts
- But only 14 days of projection is highly uncertain
- Fed policy outcome for early December is unclear
"""

print(reasoning)

# Calculate key metrics
p50_value = percentiles["50"]
p25_value = percentiles["25"]
p75_value = percentiles["75"]
interquartile_range = p75_value - p25_value

print(f"\nKey Distribution Metrics:")
print(f"  Median (50th): {p50_value}%")
print(f"  IQR (25-75): {p25_value}% to {p75_value}% (width: {interquartile_range*100:.0f}bp)")
print(f"  10-90 range: 3.55% to 4.10% (width: {(4.10 - 3.55)*100:.0f}bp)")

# Save percentiles to JSON
with open('/Users/ram/Github/sound-reasoning-monitor/research/questions/what-will-be-the-value-of-market-yield-on-u-s-trea-40790/2025-12-08_15-32-41/analysis/percentiles.json', 'w') as f:
    json.dump({
        "percentiles": percentiles_json,
        "reasoning": reasoning,
        "baseline": baseline,
        "forecast_dec": forecast_dec,
        "estimate_dec_4": median_estimate
    }, f, indent=2)

print("\nPercentiles saved to percentiles.json")
