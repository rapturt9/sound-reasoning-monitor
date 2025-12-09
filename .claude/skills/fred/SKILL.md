---
name: fred
description: FRED API (Federal Reserve Economic Data) for fetching economic time series. Use for interest rates, inflation, GDP, employment, and financial indicators. API key available via FRED_API_KEY env var.
---

# FRED API

Federal Reserve Economic Data - 800,000+ economic time series.

## Setup

```python
from fredapi import Fred
import os

fred = Fred(api_key=os.environ.get('FRED_API_KEY'))
```

## Common Series IDs

| Category | Series ID | Description |
|----------|-----------|-------------|
| **Interest Rates** | DGS10 | 10-Year Treasury Yield |
| | DGS2 | 2-Year Treasury Yield |
| | FEDFUNDS | Federal Funds Rate |
| | DFEDTARU | Fed Funds Target Upper |
| **Inflation** | CPIAUCSL | CPI All Urban Consumers |
| | PCEPI | PCE Price Index |
| | T10YIE | 10-Year Breakeven Inflation |
| **GDP/Economy** | GDP | Gross Domestic Product |
| | GDPC1 | Real GDP |
| | UNRATE | Unemployment Rate |
| **Financial** | SP500 | S&P 500 Index |
| | VIXCLS | VIX Volatility Index |
| | BAMLH0A0HYM2 | High Yield Spread |

## Basic Usage

```python
# Get series data
data = fred.get_series('DGS10')
print(data.tail())

# With date range
data = fred.get_series('DGS10',
    observation_start='2023-01-01',
    observation_end='2024-01-01'
)

# Get series info
info = fred.get_series_info('DGS10')
print(info['title'], info['frequency'])
```

## Date Filtering for Backtesting

```python
from datetime import datetime

cutoff = datetime(2024, 6, 15)

# Filter to data available before cutoff
data = fred.get_series('DGS10',
    observation_end=cutoff.strftime('%Y-%m-%d')
)
```

## Search for Series

```python
results = fred.search('inflation expectations')
print(results[['id', 'title']].head(10))
```

## Direct API (No SDK)

```python
import requests
import os

api_key = os.environ.get('FRED_API_KEY')
response = requests.get(
    'https://api.stlouisfed.org/fred/series/observations',
    params={
        'series_id': 'DGS10',
        'api_key': api_key,
        'file_type': 'json',
    }
)
for obs in response.json()['observations'][-5:]:
    print(obs['date'], obs['value'])
```
