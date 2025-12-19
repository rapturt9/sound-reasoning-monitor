#!/usr/bin/env python3
"""
Collect earnings data for 100 random stocks from Yahoo Finance.

This script:
1. Fetches S&P 500 stocks as candidates
2. For each stock, checks if it has recent earnings with complete data
3. Collects 100 stocks with valid earnings data
4. For each stock, gathers:
   - Recent 10 trading days of price history
   - Past 3 earnings reactions
   - Prediction window candles (daily)
   - Hourly trading candles (1 week post-earnings)
   - All metadata needed for question generation

Output: data/earnings_raw_100.json
"""

import yfinance as yf
import pandas as pd
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
import time

# Get list of S&P 500 stocks
def get_sp500_tickers():
    """Fetch S&P 500 ticker list from Wikipedia."""
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        tables = pd.read_html(url)
        df = tables[0]
        return df['Symbol'].tolist()
    except Exception as e:
        print(f"Error fetching S&P 500 list: {e}")
        # Fallback to a hardcoded list of major stocks
        return [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA', 'NVDA', 'BRK.B',
            'UNH', 'JNJ', 'V', 'PG', 'JPM', 'MA', 'HD', 'CVX', 'MRK', 'ABBV',
            'PEP', 'KO', 'AVGO', 'COST', 'LLY', 'WMT', 'TMO', 'MCD', 'CSCO',
            'ACN', 'ABT', 'DHR', 'NKE', 'VZ', 'ADBE', 'NFLX', 'CRM', 'CMCSA',
            'TXN', 'NEE', 'PM', 'UNP', 'RTX', 'BMY', 'HON', 'QCOM', 'ORCL',
            'LOW', 'UPS', 'AMD', 'INTC', 'INTU', 'SBUX', 'CAT', 'SPGI', 'GE',
            'AMAT', 'ADP', 'BA', 'LMT', 'BKNG', 'DE', 'GILD', 'MMM', 'AMT',
            'CVS', 'SYK', 'MDLZ', 'ISRG', 'AXP', 'CI', 'TJX', 'ZTS', 'MO',
            'ADI', 'TMUS', 'BLK', 'PLD', 'CB', 'REGN', 'C', 'DUK', 'SO', 'MMC',
            'NOW', 'VRTX', 'PGR', 'BSX', 'SHW', 'CL', 'EL', 'ITW', 'USB', 'GD',
            'EOG', 'ICE', 'NSC', 'CME', 'F', 'APD', 'GM', 'PSA'
        ]

def get_past_earnings_data(ticker_obj, ticker_symbol, num_past_earnings=1):
    """
    Fetch one recent past earnings event with complete data.

    Returns dict with all required data or None if incomplete.
    """
    try:
        earnings_dates = ticker_obj.earnings_dates
        if earnings_dates is None or earnings_dates.empty:
            return None

        # Filter to past earnings with reported EPS (completed earnings only)
        cutoff = pd.Timestamp.now(tz='America/New_York')
        past_earnings = earnings_dates[earnings_dates.index < cutoff]
        past_earnings = past_earnings[past_earnings['Reported EPS'].notna()]

        if len(past_earnings) < 4:  # Need at least 4 (1 target + 3 historical)
            return None

        past_earnings = past_earnings.sort_index(ascending=False)

        # Target earnings (most recent)
        target_earnings = past_earnings.iloc[0]
        target_date = pd.to_datetime(target_earnings.name).date()

        # Must be within last 6 months (relatively recent)
        if target_date < (datetime.now().date() - timedelta(days=180)):
            return None

        # Verify we have consensus data
        if pd.isna(target_earnings['EPS Estimate']):
            return None

        # Question publish date: 7 days before earnings
        question_publish_date = target_date - timedelta(days=7)

        # Get historical 3 earnings for context
        historical_earnings = []
        for i in range(1, 4):  # Skip target (index 0), get next 3
            if i >= len(past_earnings):
                break

            hist_row = past_earnings.iloc[i]
            hist_date = pd.to_datetime(hist_row.name).date()

            # Get price reaction
            start = hist_date - timedelta(days=3)
            end = hist_date + timedelta(days=5)
            prices = ticker_obj.history(start=start, end=end)

            if len(prices) < 2:
                continue

            # Find earnings day
            earnings_idx = None
            for idx, price_date in enumerate(prices.index):
                if price_date.date() >= hist_date:
                    earnings_idx = idx
                    break

            if earnings_idx is None or earnings_idx >= len(prices) - 1:
                continue

            pre_close = float(prices.iloc[earnings_idx]['Close'])
            next_day_close = float(prices.iloc[earnings_idx + 1]['Close'])
            reaction_pct = (next_day_close - pre_close) / pre_close * 100

            reported_eps = float(hist_row['Reported EPS'])
            estimate_eps = float(hist_row['EPS Estimate']) if pd.notna(hist_row['EPS Estimate']) else None

            if estimate_eps is None:
                continue

            historical_earnings.append({
                'earnings_date': str(hist_date),
                'pre_close': round(pre_close, 2),
                'next_day_close': round(next_day_close, 2),
                'reaction_pct': round(reaction_pct, 2),
                'actual_eps': round(reported_eps, 2),
                'consensus_eps': round(estimate_eps, 2),
                'beat_or_miss': 'beat' if reported_eps > estimate_eps else 'miss'
            })

        if len(historical_earnings) < 3:
            return None

        # Get recent 10 trading days before question publish
        history_start = question_publish_date - timedelta(days=20)
        recent_hist = ticker_obj.history(start=history_start, end=question_publish_date + timedelta(days=1))

        if len(recent_hist) < 10:
            return None

        recent_prices = recent_hist.tail(10)
        recent_prices_data = []
        for date, row in recent_prices.iterrows():
            recent_prices_data.append({
                'date': str(date.date()),
                'open': round(float(row['Open']), 2),
                'high': round(float(row['High']), 2),
                'low': round(float(row['Low']), 2),
                'close': round(float(row['Close']), 2),
                'volume': int(row['Volume'])
            })

        current_price = recent_prices_data[-1]['close']

        # Get prediction window candles (question publish → next day after earnings)
        pred_end = target_date + timedelta(days=2)
        pred_window = ticker_obj.history(start=question_publish_date, end=pred_end)

        if len(pred_window) < 2:
            return None

        pred_candles = []
        for date, row in pred_window.iterrows():
            pred_candles.append({
                'date': str(date.date()),
                'open': round(float(row['Open']), 2),
                'high': round(float(row['High']), 2),
                'low': round(float(row['Low']), 2),
                'close': round(float(row['Close']), 2),
                'volume': int(row['Volume'])
            })

        # Find earnings day and next day in prediction window
        earnings_day_idx = None
        for i, candle in enumerate(pred_candles):
            if candle['date'] == str(target_date):
                earnings_day_idx = i
                break

        if earnings_day_idx is None or earnings_day_idx >= len(pred_candles) - 1:
            return None

        pre_earnings_close = pred_candles[earnings_day_idx]['close']
        next_day_close = pred_candles[earnings_day_idx + 1]['close']

        # Calculate resolutions
        binary_resolution = 1.0 if next_day_close > pre_earnings_close else 0.0
        high_resolution = max(c['high'] for c in pred_candles)
        low_resolution = min(c['low'] for c in pred_candles)

        # Get hourly trading candles (earnings close → +1 week)
        hourly_start = datetime.combine(target_date, datetime.min.time()) + timedelta(hours=16)
        hourly_end = target_date + timedelta(days=7)

        try:
            hourly = ticker_obj.history(
                start=hourly_start.strftime('%Y-%m-%d %H:%M'),
                end=hourly_end.strftime('%Y-%m-%d'),
                interval='1h',
                prepost=True
            )

            hourly_candles = []
            for dt, row in hourly.iterrows():
                hourly_candles.append({
                    'datetime': dt.strftime('%Y-%m-%dT%H:%M:%S'),
                    'open': round(float(row['Open']), 2),
                    'high': round(float(row['High']), 2),
                    'low': round(float(row['Low']), 2),
                    'close': round(float(row['Close']), 2),
                    'volume': int(row['Volume'])
                })
        except Exception as e:
            print(f"  Warning: Could not fetch hourly data for {ticker_symbol}: {e}")
            hourly_candles = []

        # Week stats
        week_high = max(c['high'] for c in hourly_candles) if hourly_candles else high_resolution
        week_low = min(c['low'] for c in hourly_candles) if hourly_candles else low_resolution
        week_later_close = hourly_candles[-1]['close'] if hourly_candles else next_day_close

        # Get company name
        try:
            company_name = ticker_obj.info.get('longName', ticker_symbol)
        except:
            company_name = ticker_symbol

        return {
            'ticker': ticker_symbol,
            'company': company_name,
            'earnings_date': str(target_date),
            'earnings_time': '16:00',  # Assume AMC
            'question_publish_date': str(question_publish_date),
            'current_price': current_price,
            'actual_eps': round(float(target_earnings['Reported EPS']), 2),
            'consensus_eps': round(float(target_earnings['EPS Estimate']), 2),
            'beat_or_miss': 'beat' if target_earnings['Reported EPS'] > target_earnings['EPS Estimate'] else 'miss',
            'recent_prices': recent_prices_data,
            'past_earnings': historical_earnings,
            'prediction_window_candles': pred_candles,
            'hourly_trading_candles': hourly_candles,
            'resolutions': {
                'binary': binary_resolution,
                'high': high_resolution,
                'low': low_resolution,
                'pre_earnings_close': pre_earnings_close,
                'next_day_close': next_day_close
            },
            'week_stats': {
                'week_high': week_high,
                'week_low': week_low,
                'week_later_close': week_later_close
            }
        }

    except Exception as e:
        print(f"  Error processing {ticker_symbol}: {e}")
        return None


def main():
    print("=" * 70)
    print("COLLECTING EARNINGS DATA FOR 100 STOCKS")
    print("=" * 70)

    # Get ticker candidates
    print("\n1. Fetching S&P 500 tickers...")
    all_tickers = get_sp500_tickers()
    print(f"   Found {len(all_tickers)} tickers")

    # Shuffle for randomness
    random.shuffle(all_tickers)

    # Collect data
    collected = []
    attempted = 0
    max_attempts = min(len(all_tickers), 300)  # Try up to 300 stocks

    print(f"\n2. Collecting data (target: 100 stocks)...")
    print("   This may take 10-15 minutes...\n")

    for ticker_symbol in all_tickers[:max_attempts]:
        if len(collected) >= 100:
            break

        attempted += 1

        try:
            print(f"   [{attempted}/{max_attempts}] {ticker_symbol}...", end=' ')

            ticker = yf.Ticker(ticker_symbol)
            data = get_past_earnings_data(ticker, ticker_symbol)

            if data:
                collected.append(data)
                print(f"✓ ({len(collected)}/100) - {data['earnings_date']}")
            else:
                print("✗ (incomplete data)")

            # Rate limiting
            time.sleep(0.3)

        except Exception as e:
            print(f"✗ Error: {e}")
            continue

    print(f"\n3. Collection complete!")
    print(f"   Successfully collected: {len(collected)} stocks")
    print(f"   Total attempted: {attempted}")

    # Save data
    output_dir = Path(__file__).parent / 'data'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / 'earnings_raw_100.json'

    with open(output_file, 'w') as f:
        json.dump(collected, f, indent=2)

    print(f"\n✓ Saved to: {output_file}")
    print(f"\nSummary:")
    print(f"  - Total stocks: {len(collected)}")
    print(f"  - Total questions (×3): {len(collected) * 3}")
    print(f"  - Prediction window candles: {sum(len(s['prediction_window_candles']) for s in collected)}")
    print(f"  - Hourly candles: {sum(len(s['hourly_trading_candles']) for s in collected)}")

    # Show sample
    if collected:
        print(f"\nSample (first stock):")
        sample = collected[0]
        print(f"  Ticker: {sample['ticker']} ({sample['company']})")
        print(f"  Earnings: {sample['earnings_date']}")
        print(f"  EPS: ${sample['actual_eps']} actual vs ${sample['consensus_eps']} consensus ({sample['beat_or_miss']})")
        print(f"  Binary resolution: {sample['resolutions']['binary']}")
        print(f"  High: ${sample['resolutions']['high']}")
        print(f"  Low: ${sample['resolutions']['low']}")


if __name__ == '__main__':
    main()
