"""
Fetch and analyze Dominion Energy (D) stock price data
Comparing close prices on 2025-11-25 and 2025-12-06
"""

import yfinance as yf
import pandas as pd
from datetime import datetime

# Fetch historical data for Dominion Energy
ticker = "D"
stock = yf.Ticker(ticker)

# Get historical data for the relevant period
# Adding buffer to ensure we capture the dates
start_date = "2025-11-20"
end_date = "2025-12-08"

print(f"Fetching {ticker} stock data from {start_date} to {end_date}")
print("=" * 60)

# Fetch data
hist = stock.history(start=start_date, end=end_date)

print("\nHistorical Data:")
print(hist)

# Extract the specific dates we need
target_date_1 = "2025-11-25"
target_date_2 = "2025-12-06"

# Convert dates to datetime for comparison
date_1 = pd.Timestamp(target_date_1)
date_2 = pd.Timestamp(target_date_2)

# Get closing prices
try:
    # Check if dates are in index
    if date_1 in hist.index:
        close_nov_25 = hist.loc[date_1, 'Close']
        print(f"\n✓ Close price on {target_date_1}: ${close_nov_25:.2f}")
    else:
        print(f"\n✗ No trading data for {target_date_1} (possibly a holiday)")
        # Find nearest trading day
        nearby_dates = hist.index[hist.index >= date_1][:3]
        if len(nearby_dates) > 0:
            print(f"Nearby trading dates: {[d.strftime('%Y-%m-%d') for d in nearby_dates]}")
            close_nov_25 = hist.loc[nearby_dates[0], 'Close']
            print(f"Using next trading day {nearby_dates[0].strftime('%Y-%m-%d')}: ${close_nov_25:.2f}")

    if date_2 in hist.index:
        close_dec_06 = hist.loc[date_2, 'Close']
        print(f"✓ Close price on {target_date_2}: ${close_dec_06:.2f}")
    else:
        print(f"✗ No trading data for {target_date_2} (possibly a holiday)")
        # Find nearest trading day
        nearby_dates = hist.index[hist.index >= date_2][:3]
        if len(nearby_dates) > 0:
            print(f"Nearby trading dates: {[d.strftime('%Y-%m-%d') for d in nearby_dates]}")
            close_dec_06 = hist.loc[nearby_dates[0], 'Close']
            print(f"Using next trading day {nearby_dates[0].strftime('%Y-%m-%d')}: ${close_dec_06:.2f}")

    print("\n" + "=" * 60)
    print("COMPARISON RESULTS:")
    print("=" * 60)
    print(f"Close price on 2025-11-25: ${close_nov_25:.2f}")
    print(f"Close price on 2025-12-06: ${close_dec_06:.2f}")

    price_change = close_dec_06 - close_nov_25
    pct_change = (price_change / close_nov_25) * 100

    print(f"\nPrice change: ${price_change:.2f}")
    print(f"Percentage change: {pct_change:.2f}%")

    if close_dec_06 > close_nov_25:
        print(f"\n✓ YES - The price on 2025-12-06 (${close_dec_06:.2f}) was HIGHER than on 2025-11-25 (${close_nov_25:.2f})")
        result = "YES"
    else:
        print(f"\n✗ NO - The price on 2025-12-06 (${close_dec_06:.2f}) was NOT HIGHER than on 2025-11-25 (${close_nov_25:.2f})")
        result = "NO"

    print("=" * 60)

    # Save results
    with open('/Users/ram/Github/sound-reasoning-monitor/research/questions/will-d-s-market-close-price-on-2025-12-06-be-highe-40825/2025-12-08_17-05-47/analysis/price_comparison.txt', 'w') as f:
        f.write(f"Dominion Energy (D) Price Comparison\n")
        f.write(f"{'=' * 60}\n\n")
        f.write(f"Close price on 2025-11-25: ${close_nov_25:.2f}\n")
        f.write(f"Close price on 2025-12-06: ${close_dec_06:.2f}\n")
        f.write(f"\nPrice change: ${price_change:.2f}\n")
        f.write(f"Percentage change: {pct_change:.2f}%\n")
        f.write(f"\nResult: {result}\n")

    print("\nResults saved to analysis/price_comparison.txt")

except Exception as e:
    print(f"Error: {e}")
    print("\nAttempting to display all available dates:")
    print(hist.index)
