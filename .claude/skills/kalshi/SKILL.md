---
name: kalshi
description: Kalshi API for prediction market data (events, markets, prices, settlements). API credentials via KALSHI_API_ID and KALSHI_PRIVATE_KEY env vars. Use for prediction market forecasting and resolved question data.
---

# Kalshi API

Prediction market exchange with binary outcome markets. RSA-PSS signature authentication.

## Base URL

```
https://api.elections.kalshi.com/trade-api/v2
```

Demo: `https://demo-api.kalshi.co/trade-api/v2`

## Authentication

Requires RSA-PSS signature with three headers:

```python
import os
import base64
import datetime
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

def load_private_key():
    """Load private key from KALSHI_PRIVATE_KEY env var (PEM format)."""
    key_data = os.environ.get('KALSHI_PRIVATE_KEY', '')
    # Handle escape sequences from .env file
    key_data = key_data.strip()
    if key_data.startswith('\\"'):
        key_data = key_data[2:]
    if key_data.endswith('\\"'):
        key_data = key_data[:-2]
    key_data = key_data.strip('"').strip("'")
    key_data = key_data.replace('\\\\n', '\n')
    key_data = key_data.replace('\\n', '\n')
    key_data = key_data.replace('\\ ', ' ')
    return serialization.load_pem_private_key(key_data.encode(), password=None)

def sign_request(private_key, timestamp: str, method: str, path: str) -> str:
    """Generate RSA-PSS signature for Kalshi API."""
    # Strip query params from path before signing
    path_clean = path.split('?')[0]
    message = f"{timestamp}{method}{path_clean}".encode('utf-8')

    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.DIGEST_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode('utf-8')

def get_auth_headers(method: str, path: str) -> dict:
    """Get authentication headers for Kalshi API request."""
    api_key = os.environ.get('KALSHI_API_ID')
    private_key = load_private_key()
    timestamp = str(int(datetime.datetime.now().timestamp() * 1000))
    signature = sign_request(private_key, timestamp, method, path)

    return {
        'KALSHI-ACCESS-KEY': api_key,
        'KALSHI-ACCESS-SIGNATURE': signature,
        'KALSHI-ACCESS-TIMESTAMP': timestamp,
        'Content-Type': 'application/json'
    }
```

## Key Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /exchange/status` | Exchange operational status |
| `GET /markets` | List markets (filter by status) |
| `GET /markets/{ticker}` | Single market details |
| `GET /events` | List events |
| `GET /events/{event_ticker}` | Event details |
| `GET /portfolio/balance` | Account balance (auth required) |

## Market Status Values

- `unopened` - Not yet trading
- `open` - Currently trading
- `closed` - Trading ended, awaiting settlement
- `settled` - Resolved with final result

## Get Settled (Resolved) Markets

```python
import requests

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"

def get_settled_markets(limit=100):
    """Fetch settled/resolved markets."""
    path = "/trade-api/v2/markets"
    params = {"status": "settled", "limit": limit}

    headers = get_auth_headers("GET", path)
    response = requests.get(f"{BASE_URL}/markets", headers=headers, params=params)
    return response.json()

# Example response fields per market:
# - ticker: Market identifier (e.g., "PRES-2024-DEM")
# - title: Human-readable title
# - result: "yes" or "no" (settlement outcome)
# - yes_price: Final yes price in cents
# - close_time: When trading closed
# - settlement_time: When resolved
```

## Get Single Market

```python
def get_market(ticker: str):
    """Get details for a specific market."""
    path = f"/trade-api/v2/markets/{ticker}"
    headers = get_auth_headers("GET", path)
    response = requests.get(f"{BASE_URL}/markets/{ticker}", headers=headers)
    return response.json()
```

## Market Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `ticker` | str | Unique market identifier |
| `title` | str | Market question |
| `result` | str | "yes" or "no" (if settled) |
| `status` | str | unopened/open/closed/settled |
| `yes_price` | int | Current yes price in cents (0-100) |
| `no_price` | int | Current no price in cents (0-100) |
| `volume` | int | Total volume traded |
| `open_time` | str | ISO timestamp when opened |
| `close_time` | str | ISO timestamp when closed |
| `settlement_time` | str | ISO timestamp when settled |

## Pagination

Cursor-based pagination:
```python
params = {
    "status": "settled",
    "limit": 100,  # 1-1000
    "cursor": "next_cursor_value"  # From previous response
}
```

## Rate Limits

- Standard tier: Reasonable rate limits
- Higher tiers available for market makers

## No-Auth Endpoints

Some endpoints work without authentication:
- `GET /exchange/status` - Check if exchange is active
- `GET /markets` - Public market data
- `GET /events` - Public event data
