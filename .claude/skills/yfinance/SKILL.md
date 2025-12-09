---
name: yfinance
description: Yahoo Finance API via yfinance for stock prices, historical data, options, and financials. No API key needed. Use for stock/market forecasting questions.
---

# yfinance

Free stock market data from Yahoo Finance. No authentication required.

## Get Historical Prices

```python
import yfinance as yf

# Single stock
aapl = yf.Ticker("AAPL")
df = aapl.history(period="1y")  # OHLCV data
print(df[['Open', 'High', 'Low', 'Close', 'Volume']].tail())

# Multiple stocks
data = yf.download(['AAPL', 'GOOGL', 'MSFT'], start='2023-01-01', end='2024-01-01')
print(data['Close'].tail())
```

## Period Options

`1d`, `5d`, `1mo`, `3mo`, `6mo`, `1y`, `2y`, `5y`, `10y`, `ytd`, `max`

## Date Range for Backtesting

```python
from datetime import datetime
cutoff = datetime(2024, 6, 15)
df = yf.download('SPY', start='2020-01-01', end=cutoff)
```

## Stock Info & Financials

```python
ticker = yf.Ticker("AAPL")
print(ticker.info['marketCap'], ticker.info['sector'])
print(ticker.quarterly_financials)
```

## Index & Futures Tickers

| Ticker | Description |
|--------|-------------|
| ^GSPC | S&P 500 Index |
| ^VIX | VIX Volatility |
| ^TNX | 10-Year Treasury |
| SPY | S&P 500 ETF |
| BTC-USD | Bitcoin |
| GC=F | Gold Futures |
| CL=F | Crude Oil Futures |
