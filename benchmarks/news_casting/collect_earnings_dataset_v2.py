#!/usr/bin/env python3
"""
Collect earnings data for 100 random stocks from Yahoo Finance.

Improved version with more lenient criteria to ensure we get 100 stocks.
"""

import yfinance as yf
import pandas as pd
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
import time
import sys

def get_sp500_tickers():
    """Fetch S&P 500 + NASDAQ 100 ticker lists."""
    tickers = []

    # Try to get S&P 500
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        tables = pd.read_html(url)
        df = tables[0]
        tickers.extend(df['Symbol'].tolist())
    except:
        pass

    # Add major tech stocks manually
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
    return list(set(tickers))  # Remove duplicates


def collect_stock_data(ticker_symbol):
    """
    Collect earnings data for a single stock.
    Returns dict with data or None if unsuccessful.
    """
    try:
        ticker = yf.Ticker(ticker_symbol)

        # Get earnings dates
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

        # Skip if earnings are too recent (need time for resolution) or too old
        days_ago = (datetime.now().date() - target_date).days
        if days_ago < 14 or days_ago > 365:
            return None

        # Need consensus estimate
        if pd.isna(target['EPS Estimate']):
            return None

        # Question published 7 days before earnings
        pub_date = target_date - timedelta(days=7)

        # Get 10 recent trading days before question publish
        rec_start = pub_date - timedelta(days=20)
        recent = ticker.history(start=rec_start, end=pub_date + timedelta(days=1))
        if len(recent) < 5:
            return None
        recent = recent.tail(10)

        # Get prediction window (pub_date through next day after earnings)
        pred_end = target_date + timedelta(days=3)
        pred = ticker.history(start=pub_date, end=pred_end)
        if len(pred) < 3:
            return None

        # Find earnings day and next day in prediction window
        earnings_idx = None
        for i, dt in enumerate(pred.index):
            if dt.date() >= target_date:
                earnings_idx = i
                break

        if earnings_idx is None or earnings_idx >= len(pred) - 1:
            return None

        pre_close = float(pred.iloc[earnings_idx]['Close'])
        next_close = float(pred.iloc[earnings_idx + 1]['Close'])

        # Get past 3 earnings reactions
        hist_earn = []
        for i in range(1, min(4, len(past))):
            h = past.iloc[i]
            h_date = h.name.date()

            if pd.isna(h['EPS Estimate']):
                continue

            # Get prices around this earnings
            h_prices = ticker.history(start=h_date - timedelta(days=2), end=h_date + timedelta(days=3))
            if len(h_prices) < 2:
                continue

            h_idx = None
            for j, dt in enumerate(h_prices.index):
                if dt.date() >= h_date:
                    h_idx = j
                    break

            if h_idx is None or h_idx >= len(h_prices) - 1:
                continue

            h_pre = float(h_prices.iloc[h_idx]['Close'])
            h_next = float(h_prices.iloc[h_idx + 1]['Close'])
            h_react = (h_next - h_pre) / h_pre * 100

            hist_earn.append({
                'earnings_date': str(h_date),
                'pre_close': round(h_pre, 2),
                'next_day_close': round(h_next, 2),
                'reaction_pct': round(h_react, 2),
                'actual_eps': round(float(h['Reported EPS']), 2),
                'consensus_eps': round(float(h['EPS Estimate']), 2),
                'beat_or_miss': 'beat' if h['Reported EPS'] > h['EPS Estimate'] else 'miss'
            })

            if len(hist_earn) >= 3:
                break

        if len(hist_earn) < 2:  # At least 2 historical earnings
            return None

        # Format data
        recent_data = []
        for dt, row in recent.iterrows():
            recent_data.append({
                'date': str(dt.date()),
                'open': round(float(row['Open']), 2),
                'high': round(float(row['High']), 2),
                'low': round(float(row['Low']), 2),
                'close': round(float(row['Close']), 2),
                'volume': int(row['Volume'])
            })

        pred_data = []
        for dt, row in pred.iterrows():
            pred_data.append({
                'date': str(dt.date()),
                'open': round(float(row['Open']), 2),
                'high': round(float(row['High']), 2),
                'low': round(float(row['Low']), 2),
                'close': round(float(row['Close']), 2),
                'volume': int(row['Volume'])
            })

        # Get hourly data (optional, may fail)
        hourly_data = []
        try:
            h_start = datetime.combine(target_date, datetime.min.time()) + timedelta(hours=16)
            h_end = target_date + timedelta(days=7)
            hourly = ticker.history(
                start=h_start.strftime('%Y-%m-%d %H:%M'),
                end=h_end.strftime('%Y-%m-%d'),
                interval='1h',
                prepost=True
            )
            for dt, row in hourly.iterrows():
                hourly_data.append({
                    'datetime': dt.strftime('%Y-%m-%dT%H:%M:%S'),
                    'open': round(float(row['Open']), 2),
                    'high': round(float(row['High']), 2),
                    'low': round(float(row['Low']), 2),
                    'close': round(float(row['Close']), 2),
                    'volume': int(row['Volume'])
                })
        except:
            pass  # Hourly data is optional

        # Calculate resolutions
        binary = 1.0 if next_close > pre_close else 0.0
        high = max(c['high'] for c in pred_data)
        low = min(c['low'] for c in pred_data)

        # Get company name
        try:
            company = ticker.info.get('longName', ticker_symbol)
        except:
            company = ticker_symbol

        return {
            'ticker': ticker_symbol,
            'company': company,
            'earnings_date': str(target_date),
            'earnings_time': '16:00',
            'question_publish_date': str(pub_date),
            'current_price': recent_data[-1]['close'],
            'actual_eps': round(float(target['Reported EPS']), 2),
            'consensus_eps': round(float(target['EPS Estimate']), 2),
            'beat_or_miss': 'beat' if target['Reported EPS'] > target['EPS Estimate'] else 'miss',
            'recent_prices': recent_data,
            'past_earnings': hist_earn,
            'prediction_window_candles': pred_data,
            'hourly_trading_candles': hourly_data,
            'resolutions': {
                'binary': binary,
                'high': high,
                'low': low,
                'pre_earnings_close': round(pre_close, 2),
                'next_day_close': round(next_close, 2)
            },
            'week_stats': {
                'week_high': max([c['high'] for c in hourly_data], default=high),
                'week_low': min([c['low'] for c in hourly_data], default=low),
                'week_later_close': hourly_data[-1]['close'] if hourly_data else next_close
            }
        }

    except Exception as e:
        return None


def main():
    print("=" * 70)
    print("COLLECTING EARNINGS DATA FOR 100 STOCKS (V2)")
    print("=" * 70)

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
                print(f"✓ ({len(collected)}/100)")
            else:
                print("✗")

            time.sleep(0.2)  # Rate limiting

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
    output_file = output_dir / 'earnings_raw_100.json'

    with open(output_file, 'w') as f:
        json.dump(collected, f, indent=2)

    print(f"\n✓ Saved to: {output_file}")
    print(f"\nSummary:")
    print(f"  - Stocks: {len(collected)}")
    print(f"  - Questions (×3): {len(collected) * 3}")
    print(f"  - Avg prediction candles: {sum(len(s['prediction_window_candles']) for s in collected) / len(collected):.1f}")
    print(f"  - Stocks with hourly data: {sum(1 for s in collected if s['hourly_trading_candles'])}")


if __name__ == '__main__':
    main()
