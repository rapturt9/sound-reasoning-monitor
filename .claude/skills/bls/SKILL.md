---
name: bls
description: Bureau of Labor Statistics API for US employment, unemployment, wages, and CPI data. API key via BLS_API_KEY env var. Use for labor market and inflation forecasting.
---

# BLS API

US labor market and price statistics. API key from BLS_API_KEY env var.

## Endpoint

```
https://api.bls.gov/publicAPI/v2/timeseries/data/
```

## Common Series IDs

| Category | Series ID | Description |
|----------|-----------|-------------|
| **Unemployment** | LNS14000000 | Unemployment rate (SA) |
| | LNS11000000 | Labor force level |
| **Employment** | CES0000000001 | Total nonfarm |
| **CPI** | CUUR0000SA0 | CPI-U All items (NSA) |
| | CUSR0000SA0 | CPI-U All items (SA) |
| **Wages** | CES0500000003 | Avg hourly earnings |
| **PPI** | WPSFD4 | PPI Final demand |

## Basic Usage

```python
import requests
import os

api_key = os.environ.get('BLS_API_KEY')
url = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'

payload = {
    'seriesid': ['LNS14000000', 'CUUR0000SA0'],
    'startyear': '2022',
    'endyear': '2024',
    'registrationkey': api_key
}

response = requests.post(url, json=payload)
data = response.json()

for series in data['Results']['series']:
    print(f"{series['seriesID']}:")
    for item in series['data'][:5]:
        print(f"  {item['year']}-{item['periodName']}: {item['value']}")
```

## Date Filtering for Backtesting

```python
payload = {
    'seriesid': ['LNS14000000'],
    'startyear': '2020',
    'endyear': '2024',  # Cutoff year
    'registrationkey': api_key
}
```
