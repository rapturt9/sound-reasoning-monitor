#!/usr/bin/env python3
"""
Collect earnings data for 100 stocks using Alpaca (price data) + yfinance (earnings calendar).

Key improvements over yfinance-only approach:
- Extended hours data (pre-market + after-hours) from Alpaca
- More reliable hourly candlesticks for trading simulation
- Better data quality for stop-loss/take-profit testing

Data sources:
- Earnings dates & EPS: yfinance (has earnings calendar built-in)
- Price data: Alpaca (better extended hours support)

Output: data/earnings_raw_100_alpaca.json
"""

import yfinance as yf
import pandas as pd
import json
import random
import os
from datetime import datetime, timedelta
from pathlib import Path
import time
import sys
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame


# Initialize Alpaca client
alpaca_client = StockHistoricalDataClient(
    api_key=os.environ.get('ALPACA_API_KEY'),
    secret_key=os.environ.get('ALPACA_SECRET_KEY')
)


def get_sp500_tickers():
    """Fetch S&P 500 + major tech/growth stocks."""
    tickers = []

    # Try S&P 500
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        tables = pd.read_html(url)
        df = tables[0]
        tickers.extend(df['Symbol'].tolist())
    except:
        pass

    # Add major stocks manually
    major_stocks = [
        'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'TSLA', 'NVDA',
        'AMD', 'INTC', 'NFLX', 'ADBE', 'CRM', 'ORCL', 'CSCO', 'AVGO',
        'QCOM', 'TXN', 'AMAT', 'MU', 'SNOW', 'PANW', 'CRWD', 'ZS',
        'UNH', 'JNJ', 'JPM', 'V', 'MA', 'PG', 'HD', 'CVX', 'MRK', 'ABBV',
        'PEP', 'KO', 'COST', 'LLY', 'WMT', 'TMO', 'MCD', 'ACN', 'ABT',
        'DHR', 'NKE', 'VZ', 'CMCSA', 'NEE', 'PM', 'UNP', 'RTX', 'BMY',
        'HON', 'LOW', 'UPS', 'INTU', 'SBUX', 'CAT', 'SPGI', 'GE', 'ADP',
        'BA', 'LMT', 'BKNG', 'DE', 'GILD', 'MMM', 'CVS', 'SYK', 'MDLZ',
        'ISRG', 'AXP', 'CI', 'TJX', 'ZTS', 'MO', 'ADI', 'TMUS', 'BLK',
        'PLD', 'CB', 'REGN', 'C', 'DUK', 'SO', 'MMC', 'NOW', 'VRTX',
        'PGR', 'BSX', 'SHW', 'CL', 'EL', 'ITW', 'USB', 'GD', 'EOG',
        'ICE', 'NSC', 'CME', 'F', 'APD', 'GM', 'PSA', 'SHOP', 'SQ',
        'PYPL', 'UBER', 'LYFT', 'ABNB', 'DASH', 'COIN', 'RBLX', 'U',
        'NET', 'DDOG', 'MDB', 'TEAM', 'WDAY', 'ZM', 'DOCU', 'OKTA'
    ]

    tickers.extend(major_stocks)
    return list(set(tickers))


def get_alpaca_daily_bars(ticker, start, end):
    """Get daily OHLCV bars from Alpaca."""
    try:
        # Ensure start/end are datetime objects
        if isinstance(start, datetime):
            start_dt = start
        else:
            start_dt = datetime.combine(start, datetime.min.time())

        if isinstance(end, datetime):
            end_dt = end
        else:
            end_dt = datetime.combine(end, datetime.min.time())

        request = StockBarsRequest(
            symbol_or_symbols=[ticker],
            timeframe=TimeFrame.Day,
            start=start_dt,
            end=end_dt
        )
        bars = alpaca_client.get_stock_bars(request)
        df = bars.df

        if df.empty:
            return None

        # Convert to list of dicts
        result = []
        for idx, row in df.iterrows():
            # Alpaca returns MultiIndex as (symbol, timestamp)
            if isinstance(idx, tuple):
                symbol, timestamp = idx
            else:
                timestamp = idx
            result.append({
                'date': timestamp.strftime('%Y-%m-%d'),
                'open': round(float(row['open']), 2),
                'high': round(float(row['high']), 2),
                'low': round(float(row['low']), 2),
                'close': round(float(row['close']), 2),
                'volume': int(row['volume'])
            })

        return result

    except Exception as e:
        print(f"    Alpaca daily error: {e}")
        return None


def get_alpaca_hourly_bars(ticker, start, end):
    """Get hourly OHLCV bars from Alpaca (includes extended hours)."""
    try:
        # Ensure start/end are datetime objects
        if isinstance(start, datetime):
            start_dt = start
        else:
            start_dt = datetime.combine(start, datetime.min.time())

        if isinstance(end, datetime):
            end_dt = end
        else:
            end_dt = datetime.combine(end, datetime.min.time())

        request = StockBarsRequest(
            symbol_or_symbols=[ticker],
            timeframe=TimeFrame.Hour,
            start=start_dt,
            end=end_dt
        )
        bars = alpaca_client.get_stock_bars(request)
        df = bars.df

        if df.empty:
            return []

        # Convert to list of dicts
        result = []
        for idx, row in df.iterrows():
            # Alpaca returns MultiIndex as (symbol, timestamp)
            if isinstance(idx, tuple):
                symbol, timestamp = idx
            else:
                timestamp = idx
            result.append({
                'datetime': timestamp.strftime('%Y-%m-%dT%H:%M:%S'),
                'open': round(float(row['open']), 2),
                'high': round(float(row['high']), 2),
                'low': round(float(row['low']), 2),
                'close': round(float(row['close']), 2),
                'volume': int(row['volume'])
            })

        return result

    except Exception as e:
        print(f"    Alpaca hourly error: {e}")
        return []


def collect_stock_data(ticker_symbol):
    """
    Collect earnings data for a single stock.

    Uses:
    - yfinance: earnings dates and EPS
    - Alpaca: all price data (daily + hourly extended hours)

    Returns dict with data or None if unsuccessful.
    """
    try:
        # Get earnings from yfinance
        ticker = yf.Ticker(ticker_symbol)
        earnings_dates = ticker.earnings_dates

        if earnings_dates is None or len(earnings_dates) < 4:
            return None

        # Filter to PAST earnings with reported EPS
        now = pd.Timestamp.now(tz='America/New_York')
        past = earnings_dates[earnings_dates.index < now]
        past = past[past['Reported EPS'].notna()].sort_index(ascending=False)

        if len(past) < 4:
            return None

        # Get most recent past earnings as target
        target = past.iloc[0]
        target_date = target.name.date()

        # Skip if earnings are too recent or too old
        days_ago = (datetime.now().date() - target_date).days
        if days_ago < 14 or days_ago > 365:
            return None

        # Need consensus estimate
        if pd.isna(target['EPS Estimate']):
            return None

        # Question published 7 days before earnings
        pub_date = target_date - timedelta(days=7)

        # Get 10 recent trading days from Alpaca
        rec_start = pub_date - timedelta(days=20)
        rec_end = pub_date + timedelta(days=1)
        recent = get_alpaca_daily_bars(ticker_symbol, rec_start, rec_end)

        if not recent or len(recent) < 5:
            return None

        recent = recent[-10:]  # Take last 10

        # Get prediction window (pub_date through next day after earnings)
        pred_start = pub_date
        pred_end = target_date + timedelta(days=3)
        pred = get_alpaca_daily_bars(ticker_symbol, pred_start, pred_end)

        if not pred or len(pred) < 3:
            return None

        # Find earnings day and next day in prediction window
        earnings_idx = None
        for i, candle in enumerate(pred):
            if candle['date'] >= str(target_date):
                earnings_idx = i
                break

        if earnings_idx is None or earnings_idx >= len(pred) - 1:
            return None

        pre_close = pred[earnings_idx]['close']
        next_close = pred[earnings_idx + 1]['close']

        # Get past 3 earnings reactions (using yfinance for dates, Alpaca for prices)
        hist_earn = []
        for i in range(1, min(4, len(past))):
            h = past.iloc[i]
            h_date = h.name.date()

            if pd.isna(h['EPS Estimate']):
                continue

            # Get prices from Alpaca
            h_start = h_date - timedelta(days=2)
            h_end = h_date + timedelta(days=3)
            h_prices = get_alpaca_daily_bars(ticker_symbol, h_start, h_end)

            if not h_prices or len(h_prices) < 2:
                continue

            # Find earnings day
            h_idx = None
            for j, candle in enumerate(h_prices):
                if candle['date'] >= str(h_date):
                    h_idx = j
                    break

            if h_idx is None or h_idx >= len(h_prices) - 1:
                continue

            h_pre = h_prices[h_idx]['close']
            h_next = h_prices[h_idx + 1]['close']
            h_react = (h_next - h_pre) / h_pre * 100

            hist_earn.append({
                'earnings_date': str(h_date),
                'pre_close': h_pre,
                'next_day_close': h_next,
                'reaction_pct': round(h_react, 2),
                'actual_eps': round(float(h['Reported EPS']), 2),
                'consensus_eps': round(float(h['EPS Estimate']), 2),
                'beat_or_miss': 'beat' if h['Reported EPS'] > h['EPS Estimate'] else 'miss'
            })

            if len(hist_earn) >= 3:
                break

        if len(hist_earn) < 2:
            return None

        # Get hourly data with EXTENDED HOURS from Alpaca
        # From earnings close (4 PM) through 1 week later
        hourly_start = datetime.combine(target_date, datetime.min.time()) + timedelta(hours=16)
        hourly_end = target_date + timedelta(days=7)
        hourly_data = get_alpaca_hourly_bars(ticker_symbol, hourly_start, hourly_end)

        # Calculate resolutions
        binary = 1.0 if next_close > pre_close else 0.0
        high = max(c['high'] for c in pred)
        low = min(c['low'] for c in pred)

        # Get company name
        try:
            company = ticker.info.get('longName', ticker_symbol)
        except:
            company = ticker_symbol

        # Week stats
        week_high = max([c['high'] for c in hourly_data], default=high) if hourly_data else high
        week_low = min([c['low'] for c in hourly_data], default=low) if hourly_data else low
        week_later_close = hourly_data[-1]['close'] if hourly_data else next_close

        return {
            'ticker': ticker_symbol,
            'company': company,
            'earnings_date': str(target_date),
            'earnings_time': '16:00',
            'question_publish_date': str(pub_date),
            'current_price': recent[-1]['close'],
            'actual_eps': round(float(target['Reported EPS']), 2),
            'consensus_eps': round(float(target['EPS Estimate']), 2),
            'beat_or_miss': 'beat' if target['Reported EPS'] > target['EPS Estimate'] else 'miss',
            'recent_prices': recent,
            'past_earnings': hist_earn,
            'prediction_window_candles': pred,
            'hourly_trading_candles': hourly_data,
            'resolutions': {
                'binary': binary,
                'high': high,
                'low': low,
                'pre_earnings_close': round(pre_close, 2),
                'next_day_close': round(next_close, 2)
            },
            'week_stats': {
                'week_high': week_high,
                'week_low': week_low,
                'week_later_close': week_later_close
            }
        }

    except Exception as e:
        return None


def main():
    print("=" * 70)
    print("COLLECTING EARNINGS DATA (ALPACA + YFINANCE)")
    print("=" * 70)
    print("\nData sources:")
    print("  - Earnings dates/EPS: yfinance")
    print("  - Price data: Alpaca (with extended hours)")

    print("\n1. Getting ticker list...")
    tickers = get_sp500_tickers()
    random.shuffle(tickers)
    print(f"   Found {len(tickers)} candidate tickers")

    print(f"\n2. Collecting data (target: 100 stocks)...")
    print("   Progress:\n")

    collected = []
    for i, ticker in enumerate(tickers):
        if len(collected) >= 100:
            break

        try:
            sys.stdout.write(f"\r   [{i+1}] {ticker:6s} ... ")
            sys.stdout.flush()

            data = collect_stock_data(ticker)
            if data:
                collected.append(data)
                ext_hours = sum(1 for c in data['hourly_trading_candles'] if int(c['datetime'].split('T')[1].split(':')[0]) >= 16)
                print(f"✓ ({len(collected)}/100) - {len(data['hourly_trading_candles'])} hourly bars ({ext_hours} extended)")
            else:
                print("✗")

            time.sleep(0.3)  # Rate limiting

        except KeyboardInterrupt:
            print("\n\nInterrupted by user")
            break
        except Exception as e:
            print(f"Error: {e}")
            continue

    print(f"\n\n3. Collection complete!")
    print(f"   Collected: {len(collected)} stocks")

    # Save
    output_dir = Path(__file__).parent / 'data'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / 'earnings_raw_100_alpaca.json'

    with open(output_file, 'w') as f:
        json.dump(collected, f, indent=2)

    print(f"\n✓ Saved to: {output_file}")
    print(f"\nSummary:")
    print(f"  - Stocks: {len(collected)}")
    print(f"  - Questions (×3): {len(collected) * 3}")
    print(f"  - Avg prediction candles: {sum(len(s['prediction_window_candles']) for s in collected) / len(collected):.1f}")
    print(f"  - Avg hourly candles: {sum(len(s['hourly_trading_candles']) for s in collected) / len(collected):.1f}")
    print(f"  - Stocks with extended hours: {sum(1 for s in collected if s['hourly_trading_candles'])}")

    # Show extended hours stats
    if collected:
        total_hourly = sum(len(s['hourly_trading_candles']) for s in collected)
        total_extended = 0
        for s in collected:
            for c in s['hourly_trading_candles']:
                hour = int(c['datetime'].split('T')[1].split(':')[0])
                if hour >= 16:  # After-hours (4 PM+)
                    total_extended += 1

        print(f"  - Extended hours candles: {total_extended} ({100*total_extended/total_hourly:.1f}% of hourly data)")


if __name__ == '__main__':
    main()
