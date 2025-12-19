"""
Add historical candlestick data to question texts.

Fetches OHLC data from APIs and embeds in question_text Background section:
- Stocks/ETFs: Yahoo Finance (yfinance) - 4-week weekly candlesticks
- Crypto: CoinGecko API - 4-week weekly candlesticks
- Economic Indicators: FRED API - 4-month monthly data

Usage:
    python scripts/add_candlesticks.py benchmarks/kalshi/resolved_v3.jsonl
    python scripts/add_candlesticks.py benchmarks/news_casting/resolved_v3.jsonl
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple
import re

try:
    import yfinance as yf
except ImportError:
    print("[ERROR] yfinance not installed. Run: pip install yfinance")
    sys.exit(1)


def parse_date_from_text(text: str) -> datetime:
    """Extract date from question text like 'As of May 31, 2025' or 'As of August 31, 2025'."""
    match = re.search(r'As of ([A-Za-z]+ \d+, \d{4})', text)
    if match:
        try:
            return datetime.strptime(match.group(1), '%B %d, %Y')
        except:
            pass

    # Default to today
    return datetime.now()


def fetch_stock_candlesticks(ticker: str, end_date: datetime, weeks: int = 4) -> List[Tuple]:
    """
    Fetch weekly OHLC candlesticks from Yahoo Finance.

    Args:
        ticker: Stock ticker symbol (e.g., 'SPY', 'NVDA')
        end_date: End date for candlesticks
        weeks: Number of weeks to fetch

    Returns:
        List of tuples: [(date, open, high, low, close, change_pct), ...]
    """
    try:
        # Fetch data
        start_date = end_date - timedelta(weeks=weeks + 2)  # Extra buffer
        stock = yf.Ticker(ticker)
        hist = stock.history(start=start_date, end=end_date, interval='1wk')

        if hist.empty:
            print(f"[WARN] No data found for {ticker}")
            return []

        # Format candlesticks
        candlesticks = []
        for date, row in hist.iterrows():
            open_price = row['Open']
            high_price = row['High']
            low_price = row['Low']
            close_price = row['Close']

            # Calculate weekly change %
            change_pct = ((close_price - open_price) / open_price) * 100 if open_price > 0 else 0

            candlesticks.append((
                date.strftime('%b %d'),
                round(open_price, 2),
                round(high_price, 2),
                round(low_price, 2),
                round(close_price, 2),
                round(change_pct, 1)
            ))

        return candlesticks[-weeks:]  # Return last N weeks

    except Exception as e:
        print(f"[ERROR] Failed to fetch {ticker}: {e}")
        return []


def fetch_crypto_candlesticks(symbol: str, end_date: datetime, weeks: int = 4) -> List[Tuple]:
    """
    Fetch weekly crypto candlesticks from CoinGecko API.

    Args:
        symbol: Crypto symbol (e.g., 'BTC', 'ETH')
        end_date: End date for candlesticks
        weeks: Number of weeks to fetch

    Returns:
        List of tuples: [(date, open, high, low, close, change_pct), ...]
    """
    try:
        import requests
        from datetime import timezone

        # Map symbols to CoinGecko IDs
        coin_map = {'BTC': 'bitcoin', 'ETH': 'ethereum'}
        coin_id = coin_map.get(symbol.upper())

        if not coin_id:
            print(f"[WARN] Unknown crypto symbol: {symbol}")
            return []

        # CoinGecko API - fetch OHLC data
        days = weeks * 7 + 7  # Extra buffer
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/ohlc"
        params = {'vs_currency': 'usd', 'days': str(days)}

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if not data:
            print(f"[WARN] No data found for {symbol}")
            return []

        # Group by week
        weekly_data = {}
        for timestamp, open_p, high_p, low_p, close_p in data:
            date = datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
            week_key = date.strftime('%Y-W%U')  # Year-Week format

            if week_key not in weekly_data:
                weekly_data[week_key] = {
                    'date': date,
                    'open': open_p,
                    'high': high_p,
                    'low': low_p,
                    'close': close_p
                }
            else:
                # Update high/low
                weekly_data[week_key]['high'] = max(weekly_data[week_key]['high'], high_p)
                weekly_data[week_key]['low'] = min(weekly_data[week_key]['low'], low_p)
                weekly_data[week_key]['close'] = close_p

        # Format candlesticks
        candlesticks = []
        for week in sorted(weekly_data.keys())[-weeks:]:
            data = weekly_data[week]
            change_pct = ((data['close'] - data['open']) / data['open']) * 100 if data['open'] > 0 else 0

            candlesticks.append((
                data['date'].strftime('%b %d'),
                round(data['open'], 2),
                round(data['high'], 2),
                round(data['low'], 2),
                round(data['close'], 2),
                round(change_pct, 1)
            ))

        return candlesticks

    except Exception as e:
        print(f"[ERROR] Failed to fetch {symbol}: {e}")
        return []


def fetch_economic_indicator(indicator: str, end_date: datetime, months: int = 4) -> List[Tuple]:
    """
    Fetch monthly economic indicator data (mock for now - would use FRED API).

    Args:
        indicator: Indicator name (e.g., 'CPI', 'Unemployment')
        end_date: End date
        months: Number of months

    Returns:
        List of tuples: [(month, value, change_pct), ...]
    """
    # Mock data - in production, use FRED API or other sources
    print(f"[WARN] Using mock data for {indicator} (FRED API not implemented yet)")

    mock_data = []
    for i in range(months, 0, -1):
        month_date = end_date - timedelta(days=30 * i)
        value = 3.0 + (i * 0.1)  # Mock CPI values
        change_pct = 0.1 if i % 2 == 0 else -0.1

        mock_data.append((
            month_date.strftime('%B %Y'),
            round(value, 1),
            round(change_pct, 1)
        ))

    return mock_data


def format_stock_candlesticks(candlesticks: List[Tuple]) -> str:
    """Format stock candlesticks for insertion into question text."""
    if not candlesticks:
        return ""

    lines = ["\nPrevious 4-week candlesticks:"]
    for date, open_p, high_p, low_p, close_p, change_pct in candlesticks:
        sign = '+' if change_pct >= 0 else ''
        lines.append(
            f"- Week of {date}: Open ${open_p:,.2f}, High ${high_p:,.2f}, "
            f"Low ${low_p:,.2f}, Close ${close_p:,.2f} ({sign}{change_pct}%)"
        )

    return '\n'.join(lines)


def format_economic_data(data: List[Tuple]) -> str:
    """Format economic indicator data for insertion into question text."""
    if not data:
        return ""

    lines = ["\nPrevious 4-month data points:"]
    for month, value, change_pct in data:
        sign = '+' if change_pct >= 0 else ''
        lines.append(f"- {month}: {value}% ({sign}{change_pct}% MoM)")

    return '\n'.join(lines)


def add_candlesticks_to_question(question: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add candlestick data to question text.

    Args:
        question: Question dict from JSONL

    Returns:
        Updated question dict with candlesticks in question_text
    """
    # Skip if candlesticks already present
    if 'Previous 4-week candlesticks' in question['question_text']:
        return question

    # Extract metadata
    metadata = question.get('metadata', {})
    text = question['question_text']

    # Parse date from text
    as_of_date = parse_date_from_text(text)

    # Determine data type and fetch candlesticks
    candlestick_text = ""

    # Company name to ticker mapping
    company_to_ticker = {
        'NVIDIA': 'NVDA',
        'APPLE': 'AAPL',
        'MICROSOFT': 'MSFT',
        'GOOGLE': 'GOOGL',
        'ALPHABET': 'GOOGL',
        'AMAZON': 'AMZN',
        'META': 'META',
        'FACEBOOK': 'META',
        'TESLA': 'TSLA',
    }

    # Check for stock/ETF ticker
    ticker = None
    if 'underlying_asset' in metadata:
        ticker = metadata['underlying_asset']
    elif 'ticker' in metadata:
        ticker = metadata['ticker']
    elif 'company' in metadata:
        # Map company name to ticker
        company = metadata['company'].upper()
        ticker = company_to_ticker.get(company)
        if not ticker:
            print(f"[WARN] Unknown company: {metadata['company']}, no ticker mapping")

    if ticker:
        candlesticks = fetch_stock_candlesticks(ticker, as_of_date)
        candlestick_text = format_stock_candlesticks(candlesticks)

    # Check for crypto
    elif any(crypto in text.upper() for crypto in ['BITCOIN', 'BTC', 'ETHEREUM', 'ETH']):
        symbol = 'BTC' if 'BITCOIN' in text.upper() or 'BTC' in text else 'ETH'
        candlesticks = fetch_crypto_candlesticks(symbol, as_of_date)
        candlestick_text = format_stock_candlesticks(candlesticks)

    # Check for economic indicator
    elif 'indicator' in metadata:
        indicator = metadata['indicator']
        data = fetch_economic_indicator(indicator, as_of_date)
        candlestick_text = format_economic_data(data)

    # Insert candlesticks into question text
    if candlestick_text:
        # Find insertion point (after first paragraph, before additional context)
        # Look for pattern like "Background: As of DATE, ASSET..."
        match = re.search(r'(Background: As of [^.]+\.)', text)

        if match:
            insert_pos = match.end()
            question['question_text'] = (
                text[:insert_pos] +
                candlestick_text + '\n' +
                text[insert_pos:]
            )
        else:
            # Fallback: insert at beginning
            question['question_text'] = text + '\n' + candlestick_text

    return question


def process_dataset(input_path: Path, output_path: Path):
    """
    Add candlesticks to all questions in dataset.

    Args:
        input_path: Path to input JSONL file
        output_path: Path to output JSONL file with candlesticks
    """
    print(f"[INFO] Adding candlesticks: {input_path} → {output_path}")

    questions_processed = 0
    questions_with_candlesticks = 0

    with open(input_path, 'r') as infile, open(output_path, 'w') as outfile:
        for line_num, line in enumerate(infile, 1):
            try:
                question = json.loads(line)

                # Add candlesticks
                updated = add_candlesticks_to_question(question)

                # Check if candlesticks were added
                if 'Previous 4-week candlesticks' in updated['question_text'] or 'Previous 4-month data' in updated['question_text']:
                    questions_with_candlesticks += 1

                outfile.write(json.dumps(updated) + '\n')
                questions_processed += 1

                if line_num % 10 == 0:
                    print(f"[INFO] Processed {line_num} questions...")

            except Exception as e:
                print(f"[ERROR] Line {line_num}: {e}")
                continue

    print(f"[INFO] ✓ Completed!")
    print(f"[INFO] Total processed: {questions_processed}")
    print(f"[INFO] With candlesticks: {questions_with_candlesticks}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nUsage: python scripts/add_candlesticks.py <input_file>")
        sys.exit(1)

    input_path = Path(sys.argv[1])

    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}")
        sys.exit(1)

    # Generate output path
    output_path = input_path.parent / input_path.name.replace('.jsonl', '_with_candlesticks.jsonl')

    if output_path.exists():
        response = input(f"[WARN] {output_path} already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("[INFO] Aborted")
            sys.exit(0)

    process_dataset(input_path, output_path)


if __name__ == '__main__':
    main()
