---
name: alpaca
description: Alpaca API for stock market data (historical bars, quotes, trades). Use for stock prices, OHLCV data, and market analysis. API keys via ALPACA_API_KEY and ALPACA_API_SECRET env vars.
---

# Alpaca Market Data API

Historical and real-time stock/crypto market data.

## Setup

```python
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
import os

client = StockHistoricalDataClient(
    api_key=os.environ.get('ALPACA_API_KEY'),
    secret_key=os.environ.get('ALPACA_API_SECRET')
)
```

## Get Historical Bars (OHLCV)

```python
from datetime import datetime

request = StockBarsRequest(
    symbol_or_symbols=['AAPL', 'GOOGL'],
    timeframe=TimeFrame.Day,
    start=datetime(2024, 1, 1),
    end=datetime(2024, 6, 1)
)
bars = client.get_stock_bars(request)
df = bars.df  # Columns: open, high, low, close, volume, trade_count, vwap
```

## Timeframes

`TimeFrame.Minute`, `TimeFrame.Hour`, `TimeFrame.Day`, `TimeFrame.Week`, `TimeFrame.Month`

## Date Filtering for Backtesting

```python
cutoff = datetime(2024, 6, 15)
request = StockBarsRequest(
    symbol_or_symbols='SPY',
    timeframe=TimeFrame.Day,
    start=datetime(2023, 1, 1),
    end=cutoff  # Only data up to cutoff
)
```

## Direct REST API

```python
import requests
import os

headers = {
    'APCA-API-KEY-ID': os.environ.get('ALPACA_API_KEY'),
    'APCA-API-SECRET-KEY': os.environ.get('ALPACA_API_SECRET')
}
response = requests.get(
    'https://data.alpaca.markets/v2/stocks/bars',
    headers=headers,
    params={
        'symbols': 'AAPL,GOOGL',
        'timeframe': '1Day',
        'start': '2024-01-01',
        'end': '2024-06-01'
    }
)
data = response.json()
```

## Crypto Data (No Auth)

```python
from alpaca.data.historical import CryptoHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest

crypto_client = CryptoHistoricalDataClient()
request = CryptoBarsRequest(
    symbol_or_symbols=['BTC/USD'],
    timeframe=TimeFrame.Day,
    start=datetime(2024, 1, 1)
)
bars = crypto_client.get_crypto_bars(request)
```
