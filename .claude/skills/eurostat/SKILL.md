---
name: eurostat
description: Eurostat API for European economic data (GDP, inflation, unemployment, trade). No API key needed. Use for EU/European country forecasting.
---

# Eurostat API

European Union statistics. No authentication required.

## Using eurostat Package

```python
import eurostat

# Get GDP data
df = eurostat.get_data_df('nama_10_gdp')
print(df.head())

# Search datasets
toc = eurostat.get_toc_df()
gdp_datasets = toc[toc['title'].str.contains('GDP', case=False)]
```

## Common Dataset Codes

| Code | Description |
|------|-------------|
| nama_10_gdp | GDP and main components |
| namq_10_gdp | Quarterly GDP |
| prc_hicp_manr | HICP inflation (annual rate) |
| une_rt_m | Unemployment rate monthly |
| ext_lt_maineu | EU trade |

## Direct API

```python
import requests

dataset = 'nama_10_gdp'
url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
params = {
    "format": "JSON",
    "geo": "EU27_2020",
    "unit": "CP_MEUR",
    "na_item": "B1GQ"
}
response = requests.get(url, params=params)
data = response.json()
```

## Country Codes

DE (Germany), FR (France), IT (Italy), ES (Spain), EU27_2020 (EU 27), EA20 (Euro Area)
