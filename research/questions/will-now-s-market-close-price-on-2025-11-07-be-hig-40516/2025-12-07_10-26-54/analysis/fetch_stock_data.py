"""
Fetch historical stock data for ServiceNow (NOW) for the specified dates.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime

# Define the ticker and date range
ticker = "NOW"
start_date = "2025-10-28"  # A few days before to ensure we get Oct 30
end_date = "2025-11-10"    # A few days after Nov 7

print(f"Fetching historical data for {ticker} from {start_date} to {end_date}")
print("=" * 70)

try:
    # Fetch the data
    stock = yf.Ticker(ticker)
    hist = stock.history(start=start_date, end=end_date)

    if hist.empty:
        print("No data retrieved. The dates might be in the future.")
        print("Let me check the current stock info instead:")
        info = stock.info
        print(f"\nCurrent price: ${info.get('currentPrice', 'N/A')}")
        print(f"Previous close: ${info.get('previousClose', 'N/A')}")
    else:
        # Display the full data
        print("\nHistorical Prices:")
        print(hist[['Open', 'High', 'Low', 'Close', 'Volume']])

        # Extract specific dates
        print("\n" + "=" * 70)
        print("SPECIFIC DATES OF INTEREST:")
        print("=" * 70)

        # October 30, 2025
        oct_30_data = hist.loc[hist.index.date == pd.Timestamp('2025-10-30').date()]
        if not oct_30_data.empty:
            oct_30_close = oct_30_data['Close'].iloc[0]
            print(f"\nOctober 30, 2025 Close: ${oct_30_close:.2f}")
        else:
            print("\nOctober 30, 2025: No data (possibly weekend/holiday)")
            # Find nearest trading day
            nearest = hist[hist.index <= '2025-10-30'].tail(1)
            if not nearest.empty:
                print(f"Nearest trading day before Oct 30: {nearest.index[0].date()}")
                print(f"Close price: ${nearest['Close'].iloc[0]:.2f}")

        # November 7, 2025
        nov_7_data = hist.loc[hist.index.date == pd.Timestamp('2025-11-07').date()]
        if not nov_7_data.empty:
            nov_7_close = nov_7_data['Close'].iloc[0]
            print(f"\nNovember 7, 2025 Close: ${nov_7_close:.2f}")
        else:
            print("\nNovember 7, 2025: No data (possibly weekend/holiday)")
            # Find nearest trading day
            nearest = hist[hist.index <= '2025-11-07'].tail(1)
            if not nearest.empty:
                print(f"Nearest trading day before Nov 7: {nearest.index[0].date()}")
                print(f"Close price: ${nearest['Close'].iloc[0]:.2f}")

        # Compare the two dates if both exist
        print("\n" + "=" * 70)
        print("COMPARISON:")
        print("=" * 70)

        # Get the actual close prices for comparison
        if not oct_30_data.empty and not nov_7_data.empty:
            oct_30_close = oct_30_data['Close'].iloc[0]
            nov_7_close = nov_7_data['Close'].iloc[0]
            diff = nov_7_close - oct_30_close
            pct_change = (diff / oct_30_close) * 100

            print(f"October 30, 2025: ${oct_30_close:.2f}")
            print(f"November 7, 2025: ${nov_7_close:.2f}")
            print(f"Change: ${diff:.2f} ({pct_change:+.2f}%)")
            print(f"\nNovember 7 price {'HIGHER' if nov_7_close > oct_30_close else 'LOWER'} than October 30")
            print(f"Answer to question: {'YES' if nov_7_close > oct_30_close else 'NO'}")

except Exception as e:
    print(f"Error fetching data: {e}")
    print("\nThis might be because:")
    print("1. The dates are in the future")
    print("2. Network connection issues")
    print("3. yfinance API limitations")
