import pandas as pd
import numpy as np
import json

url = 'https://fred.stlouisfed.org/data/DGS20.txt'
# Read the data, skip the first header line
df = pd.read_csv(url, sep='\s+', header=None, comment='#', names=['date','value'], skiprows=1, parse_dates=['date'])
# Filter up to cutoff date (2025-11-24)
cutoff = pd.to_datetime('2025-11-24')
df_cut = df[df['date'] <= cutoff]
# Latest value before cutoff
latest_row = df_cut.iloc[-1]
latest_date = latest_row['date'].date()
latest_value = latest_row['value']
# Compute 30-day volatility (std dev) for the 30 days preceding cutoff
start_window = cutoff - pd.Timedelta(days=30)
window_df = df_cut[df_cut['date'] >= start_window]
volatility = window_df['value'].std()
result = {
    'latest_date': str(latest_date),
    'latest_value': latest_value,
    'volatility': volatility
}
print(json.dumps(result))
