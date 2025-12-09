---
name: worldbank
description: World Bank API for global development indicators (GDP, population, poverty, health). No API key needed. Use for country-level economic and demographic forecasting.
---

# World Bank API

16,000+ indicators across 45+ databases. No authentication required.

## Base URL

```
https://api.worldbank.org/v2/
```

## Common Indicators

| Indicator | Code | Description |
|-----------|------|-------------|
| **GDP** | NY.GDP.MKTP.CD | GDP (current US$) |
| | NY.GDP.MKTP.KD.ZG | GDP growth (annual %) |
| **Population** | SP.POP.TOTL | Total population |
| | SP.POP.GROW | Population growth (annual %) |
| **Inflation** | FP.CPI.TOTL.ZG | Inflation, consumer prices (annual %) |
| **Unemployment** | SL.UEM.TOTL.ZS | Unemployment (% of labor force) |
| **Trade** | NE.EXP.GNFS.ZS | Exports (% of GDP) |
| **Poverty** | SI.POV.DDAY | Poverty headcount ($2.15/day) |

## Basic Usage

```python
import requests
import pandas as pd

# Get GDP for all countries
url = "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD"
params = {"format": "json", "per_page": 1000, "date": "2020:2023"}
response = requests.get(url, params=params)
data = response.json()[1]  # [0] is metadata, [1] is data

df = pd.DataFrame(data)
print(df[['country', 'date', 'value']].head())
```

## Single Country

```python
# US GDP growth
url = "https://api.worldbank.org/v2/country/US/indicator/NY.GDP.MKTP.KD.ZG"
params = {"format": "json", "date": "2015:2023"}
response = requests.get(url, params=params)
```

## Date Filtering for Backtesting

```python
cutoff_year = 2024
params = {"format": "json", "date": f"2015:{cutoff_year}"}
```

## Country Codes

USA, CHN, DEU, GBR, FRA, JPN, IND, BRA, EU (European Union), WLD (World)
