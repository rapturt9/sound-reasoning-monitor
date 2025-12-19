#!/usr/bin/env python3
"""Debug the Alpaca collector to find the strftime issue."""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

# Test with NVDA
ticker = yf.Ticker('NVDA')
earnings_dates = ticker.earnings_dates

print("Earnings dates type:", type(earnings_dates))
print("First few earnings:")
print(earnings_dates.head())

# Get most recent past
now = pd.Timestamp.now(tz='America/New_York')
past = earnings_dates[earnings_dates.index < now]
past = past[past['Reported EPS'].notna()].sort_index(ascending=False)

target = past.iloc[0]
print("\nTarget earnings:", target)
print("Target name:", target.name)
print("Target name type:", type(target.name))

target_date = target.name.date()
print("\nTarget date:", target_date)
print("Target date type:", type(target_date))

pub_date = target_date - timedelta(days=7)
print("\nPub date:", pub_date)
print("Pub date type:", type(pub_date))

# Test datetime.combine
rec_start = pub_date - timedelta(days=20)
print("\nRec start:", rec_start)
print("Rec start type:", type(rec_start))

# This is what we pass to Alpaca
rec_end = pub_date + timedelta(days=1)
print("\nRec end:", rec_end)
print("Rec end type:", type(rec_end))

# Test datetime conversion
if isinstance(rec_start, datetime):
    start_dt = rec_start
else:
    start_dt = datetime.combine(rec_start, datetime.min.time())

print("\nConverted start_dt:", start_dt)
print("Type:", type(start_dt))
