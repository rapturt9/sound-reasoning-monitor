"""
HIG Stock Price Analysis
Analyzing the probability of price increase from Nov 25 to Dec 3, 2025
"""

import pandas as pd
from datetime import datetime, timedelta

# Historical price data from the research (as of data cutoff Nov 25, 2025)
price_data = {
    'Date': [
        '2025-11-03', '2025-10-31', '2025-10-30', '2025-10-29', '2025-10-28',
        '2025-10-27', '2025-10-24', '2025-10-23', '2025-10-22', '2025-10-21',
        '2025-10-20', '2025-10-17', '2025-10-16', '2025-10-15', '2025-10-14',
        '2025-10-13', '2025-10-10', '2025-10-09', '2025-10-08', '2025-10-07'
    ],
    'Close': [
        124.27, 124.18, 123.46, 122.36, 122.69,
        124.97, 125.11, 125.25, 124.88, 125.10,
        123.85, 124.46, 123.99, 128.66, 131.18,
        128.74, 129.02, 130.13, 133.01, 133.81
    ]
}

df = pd.DataFrame(price_data)
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date')

print("="*70)
print("HIG STOCK PRICE ANALYSIS - November 25, 2025 Baseline")
print("="*70)

print("\n1. HISTORICAL PRICE DATA (October-November 2025)")
print("-" * 70)
print(df.to_string(index=False))

print("\n2. KEY STATISTICS")
print("-" * 70)
print(f"Latest Close (Nov 3, 2025):     ${df['Close'].iloc[-1]:.2f}")
print(f"Highest Close (Oct 7, 2025):    ${df['Close'].max():.2f}")
print(f"Lowest Close (Oct 28, 2025):    ${df['Close'].min():.2f}")
print(f"Price Range:                     ${df['Close'].min():.2f} - ${df['Close'].max():.2f}")
print(f"Average Price:                   ${df['Close'].mean():.2f}")

# Calculate daily returns
df['Daily_Return'] = df['Close'].pct_change() * 100

print("\n3. PRICE MOMENTUM ANALYSIS")
print("-" * 70)

# Recent momentum (last 5 days in data)
recent_data = df.tail(5)
recent_return = ((recent_data['Close'].iloc[-1] / recent_data['Close'].iloc[0]) - 1) * 100
print(f"5-Day Return (Oct 28 to Nov 3):  {recent_return:+.2f}%")

# October decline vs recovery pattern
oct_first_close = 133.81  # Oct 7
oct_low_close = 122.69    # Oct 28
decline_pct = ((oct_low_close / oct_first_close) - 1) * 100
print(f"Peak to Trough (Oct 7-28):       {decline_pct:.2f}%")

# Recovery after earnings (Oct 28 to Nov 3)
recovery_pct = ((124.27 / 122.69) - 1) * 100
print(f"Recovery Post-Earnings (Oct 28 - Nov 3): {recovery_pct:+.2f}%")

print("\n4. BASELINE FOR FORECAST")
print("-" * 70)
# Using Nov 3 as proxy since Nov 25 data not available
# The question asks: Will Dec 3 close > Nov 25 close?
baseline_price = 124.27  # Latest available
print(f"Estimated Nov 25 Baseline:       ~${baseline_price:.2f}")
print(f"  (Using Nov 3 close as proxy)")
print(f"Forecast Period:                 Nov 25 - Dec 3 (8 trading days)")

print("\n5. PROBABILITY FACTORS")
print("-" * 70)

print("\nPOSITIVE FACTORS (Favoring Increase):")
print("  ✓ Record Q3 earnings ($3.78/share vs $2.53 prior year, +49%)")
print("  ✓ Analyst consensus: Buy with $140+ price targets (7-12% upside)")
print("  ✓ Strong fundamentals: 89.4% combined ratio, ROE 18.4%")
print("  ✓ Rating upgrades from S&P and Moody's")
print("  ✓ Dividend increase 15% signals management confidence")
print("  ✓ Momentum likely from late Oct earnings beat")
print("  ✓ P/E ratio of 10.4 is attractive (vs market ~40)")

print("\nNEGATIVE FACTORS (Favoring Decline):")
print("  ✗ Stock already declined ~8-9% in October")
print("  ✗ Recovery may already be priced in post-earnings")
print("  ✗ Year-end seasonal volatility possible")
print("  ✗ 8-day window is relatively short for meaningful move")
print("  ✗ Insurance sector subject to macro headwinds")

print("\n6. HISTORICAL CONTEXT")
print("-" * 70)
print("November 2024 Performance:       +11.65% (strong month)")
print("52-Week High:                    $135.17 (Sep 4, 2025)")
print("52-Week Low:                     $104.93 (early 2025)")
print("Current Price (Nov 3) vs 52-week High: -8.1%")

print("\n7. EARNINGS IMPACT ASSESSMENT")
print("-" * 70)
print("Q3 Earnings Released:            October 27, 2025")
print("Earnings Conference Call:        October 28, 2025")
print("Expected Recovery Window:        Oct 28 - Nov 15 (typical 2-3 weeks)")
print("Days After Conference by Nov 25: ~28 days")
print("Assessment: Initial shock/recovery likely already occurred")

print("\n" + "="*70)
print("ANALYSIS SUMMARY")
print("="*70)

print("""
The stock has shown the following pattern:
1. Rally through September to $135.17 peak
2. Sharp decline in October (-8.1% by Oct 28)
3. Q3 earnings beat released Oct 27/28
4. Modest recovery from Oct 28 ($122.69) to Nov 3 ($124.27) = +1.3%

Key Insight: By November 25 (28 days post-earnings), the earnings
surprise should be largely priced in. The question is whether:
- Additional market appreciation occurs in the short 8-day window
- Or consolidation/profit-taking occurs

Given:
- Strong fundamentals and analyst support
- But earnings momentum likely already captured by Nov 25
- Short timeframe (8 days) makes meaningful price movement less likely
- Probability should be slightly above 50% given bullish backdrop

Estimated probability of higher close on Dec 3 vs Nov 25: 55-62%
""")

print("="*70)
