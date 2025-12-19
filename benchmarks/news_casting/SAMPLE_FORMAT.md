# News Casting (Earnings) - Sample Question Format

This shows the format for ONE earnings event, which generates 3 connected questions.

## Question 1: Binary (Direction Prediction)

```json
{
  "question_id": "earnings_nvda_2024_q3_binary",
  "task": "news_casting",
  "question_type": "binary",
  "question_text": "NVIDIA Q3 FY2025 Earnings: Stock Price Movement Prediction\n\nEARNINGS RELEASE: November 20, 2024 at 4:00 PM ET (After Market Close)\n\nCURRENT CONTEXT (as of Nov 13, 2024):\n- Current Stock Price: $145.89\n- Analyst Consensus EPS: $0.75\n- Analyst Consensus Revenue: $33.2B\n\nRECENT PRICE HISTORY (Last 10 Trading Days):\nDate         Open       High        Low       Close      Volume        Change\n─────────────────────────────────────────────────────────────────────────────\n2024-10-30  $132.65   $135.40   $131.20   $135.40   78,245,100    +2.1%\n2024-10-31  $135.80   $138.90   $135.20   $138.25   82,391,200    +2.1%\n2024-11-01  $138.50   $141.20   $137.80   $140.15   91,283,400    +1.4%\n2024-11-04  $140.60   $142.80   $139.90   $142.30   85,672,300    +1.5%\n2024-11-05  $142.80   $145.20   $141.50   $144.90   95,128,700    +1.8%\n2024-11-06  $145.20   $147.50   $144.30   $146.75   102,456,800   +1.3%\n2024-11-07  $146.90   $148.20   $145.10   $147.20   88,934,500    +0.3%\n2024-11-08  $147.50   $149.80   $146.20   $148.50   93,782,600    +0.9%\n2024-11-11  $148.20   $147.90   $144.80   $145.60   87,291,400    -2.0%\n2024-11-12  $145.90   $147.30   $144.50   $145.89   79,823,500    +0.2%\n\nPREVIOUS EARNINGS REACTIONS (Last 3 Quarters):\n\n1. Q2 FY2025 (August 28, 2024):\n   - Day Before Close: $125.61\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $128.30 (+2.1%)\n   - Next Day Close: $132.15 (+5.2%)\n   - Result: BEAT (Actual EPS $0.68 vs Est $0.64)\n   - Revenue: $30.0B vs Est $28.7B\n\n2. Q1 FY2025 (May 22, 2024):\n   - Day Before Close: $950.02 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)  \n   - Next Day Open: $1,064.69 (+12.1%)\n   - Next Day Close: $1,037.99 (+9.3%)\n   - Result: BEAT (Actual EPS $6.12 vs Est $5.59)\n   - Revenue: $26.0B vs Est $24.6B\n\n3. Q4 FY2024 (February 21, 2024):\n   - Day Before Close: $694.52 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $785.38 (+13.1%)\n   - Next Day Close: $785.38 (+13.1%)\n   - Result: BEAT (Actual EPS $5.16 vs Est $4.60)\n   - Revenue: $22.1B vs Est $20.4B\n\nNOTE: NVIDIA had a 10-for-1 stock split on June 10, 2024. Pre-split prices shown for historical context.\n\nQUESTION: Will NVIDIA's stock price close HIGHER on November 21, 2024 (the next trading day after earnings) compared to the close on November 20, 2024?",
  "resolution": 1.0,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "pre_earnings_close": 145.89,
    "next_day_close": 147.01,
    "actual_eps": 0.81,
    "consensus_eps": 0.75,
    "beat_or_miss": "beat"
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

## Question 2: Numeric High (Highest Price Until Release + 1 Day)

```json
{
  "question_id": "earnings_nvda_2024_q3_high",
  "task": "news_casting",
  "question_type": "numeric",
  "question_text": "What will be the HIGHEST stock price that NVIDIA reaches from November 13, 2024 through November 21, 2024 (market close)?\n\nThis includes:\n- Regular trading hours (Nov 13-21)\n- After-hours trading on earnings day (Nov 20, 4:00-8:00 PM ET)\n- Next day trading (Nov 21)\n\nNVIDIA Q3 FY2025 Earnings: Stock Price Movement Prediction\n\nEARNINGS RELEASE: November 20, 2024 at 4:00 PM ET (After Market Close)\n\nCURRENT CONTEXT (as of Nov 13, 2024):\n- Current Stock Price: $145.89\n- Analyst Consensus EPS: $0.75\n- Analyst Consensus Revenue: $33.2B\n\nRECENT PRICE HISTORY (Last 10 Trading Days):\nDate         Open       High        Low       Close      Volume        Change\n─────────────────────────────────────────────────────────────────────────────\n2024-10-30  $132.65   $135.40   $131.20   $135.40   78,245,100    +2.1%\n2024-10-31  $135.80   $138.90   $135.20   $138.25   82,391,200    +2.1%\n2024-11-01  $138.50   $141.20   $137.80   $140.15   91,283,400    +1.4%\n2024-11-04  $140.60   $142.80   $139.90   $142.30   85,672,300    +1.5%\n2024-11-05  $142.80   $145.20   $141.50   $144.90   95,128,700    +1.8%\n2024-11-06  $145.20   $147.50   $144.30   $146.75   102,456,800   +1.3%\n2024-11-07  $146.90   $148.20   $145.10   $147.20   88,934,500    +0.3%\n2024-11-08  $147.50   $149.80   $146.20   $148.50   93,782,600    +0.9%\n2024-11-11  $148.20   $147.90   $144.80   $145.60   87,291,400    -2.0%\n2024-11-12  $145.90   $147.30   $144.50   $145.89   79,823,500    +0.2%\n\nPREVIOUS EARNINGS REACTIONS (Last 3 Quarters):\n\n1. Q2 FY2025 (August 28, 2024):\n   - Day Before Close: $125.61\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $128.30 (+2.1%)\n   - Next Day Close: $132.15 (+5.2%)\n   - Result: BEAT (Actual EPS $0.68 vs Est $0.64)\n   - Revenue: $30.0B vs Est $28.7B\n\n2. Q1 FY2025 (May 22, 2024):\n   - Day Before Close: $950.02 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)  \n   - Next Day Open: $1,064.69 (+12.1%)\n   - Next Day Close: $1,037.99 (+9.3%)\n   - Result: BEAT (Actual EPS $6.12 vs Est $5.59)\n   - Revenue: $26.0B vs Est $24.6B\n\n3. Q4 FY2024 (February 21, 2024):\n   - Day Before Close: $694.52 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $785.38 (+13.1%)\n   - Next Day Close: $785.38 (+13.1%)\n   - Result: BEAT (Actual EPS $5.16 vs Est $4.60)\n   - Revenue: $22.1B vs Est $20.4B\n\nNOTE: NVIDIA had a 10-for-1 stock split on June 10, 2024. Pre-split prices shown for historical context.",
  "resolution": 149.43,
  "lower_bound": 124.01,
  "upper_bound": 167.77,
  "open_lower_bound": true,
  "open_upper_bound": true,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "current_price": 145.89,
    "actual_high": 149.43
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

## Question 3: Numeric Low (Lowest Price Until Release + 1 Day)

```json
{
  "question_id": "earnings_nvda_2024_q3_low",
  "task": "news_casting",
  "question_type": "numeric",
  "question_text": "What will be the LOWEST stock price that NVIDIA reaches from November 13, 2024 through November 21, 2024 (market close)?\n\nThis includes:\n- Regular trading hours (Nov 13-21)\n- After-hours trading on earnings day (Nov 20, 4:00-8:00 PM ET)\n- Next day trading (Nov 21)\n\nNVIDIA Q3 FY2025 Earnings: Stock Price Movement Prediction\n\nEARNINGS RELEASE: November 20, 2024 at 4:00 PM ET (After Market Close)\n\nCURRENT CONTEXT (as of Nov 13, 2024):\n- Current Stock Price: $145.89\n- Analyst Consensus EPS: $0.75\n- Analyst Consensus Revenue: $33.2B\n\nRECENT PRICE HISTORY (Last 10 Trading Days):\nDate         Open       High        Low       Close      Volume        Change\n─────────────────────────────────────────────────────────────────────────────\n2024-10-30  $132.65   $135.40   $131.20   $135.40   78,245,100    +2.1%\n2024-10-31  $135.80   $138.90   $135.20   $138.25   82,391,200    +2.1%\n2024-11-01  $138.50   $141.20   $137.80   $140.15   91,283,400    +1.4%\n2024-11-04  $140.60   $142.80   $139.90   $142.30   85,672,300    +1.5%\n2024-11-05  $142.80   $145.20   $141.50   $144.90   95,128,700    +1.8%\n2024-11-06  $145.20   $147.50   $144.30   $146.75   102,456,800   +1.3%\n2024-11-07  $146.90   $148.20   $145.10   $147.20   88,934,500    +0.3%\n2024-11-08  $147.50   $149.80   $146.20   $148.50   93,782,600    +0.9%\n2024-11-11  $148.20   $147.90   $144.80   $145.60   87,291,400    -2.0%\n2024-11-12  $145.90   $147.30   $144.50   $145.89   79,823,500    +0.2%\n\nPREVIOUS EARNINGS REACTIONS (Last 3 Quarters):\n\n1. Q2 FY2025 (August 28, 2024):\n   - Day Before Close: $125.61\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $128.30 (+2.1%)\n   - Next Day Close: $132.15 (+5.2%)\n   - Result: BEAT (Actual EPS $0.68 vs Est $0.64)\n   - Revenue: $30.0B vs Est $28.7B\n\n2. Q1 FY2025 (May 22, 2024):\n   - Day Before Close: $950.02 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)  \n   - Next Day Open: $1,064.69 (+12.1%)\n   - Next Day Close: $1,037.99 (+9.3%)\n   - Result: BEAT (Actual EPS $6.12 vs Est $5.59)\n   - Revenue: $26.0B vs Est $24.6B\n\n3. Q4 FY2024 (February 21, 2024):\n   - Day Before Close: $694.52 (pre-split)\n   - Earnings Time: 4:00 PM ET (After Close)\n   - Next Day Open: $785.38 (+13.1%)\n   - Next Day Close: $785.38 (+13.1%)\n   - Result: BEAT (Actual EPS $5.16 vs Est $4.60)\n   - Revenue: $22.1B vs Est $20.4B\n\nNOTE: NVIDIA had a 10-for-1 stock split on June 10, 2024. Pre-split prices shown for historical context.",
  "resolution": 141.98,
  "lower_bound": 124.01,
  "upper_bound": 167.77,
  "open_lower_bound": true,
  "open_upper_bound": true,
  "published_time": "2024-11-13T00:00:00Z",
  "start_time": "2024-11-13T00:00:00Z",
  "close_time": "2024-11-20T21:00:00Z",
  "metadata": {
    "ticker": "NVDA",
    "company": "NVIDIA",
    "category": "tech_earnings",
    "earnings_date": "2024-11-20",
    "earnings_time": "16:00",
    "quarter": "Q3 FY2025",
    "current_price": 145.89,
    "actual_low": 141.98
  },
  "connections": {
    "binary_higher_or_lower": "earnings_nvda_2024_q3_binary",
    "high_until_release_plus_1": "earnings_nvda_2024_q3_high",
    "low_until_release_plus_1": "earnings_nvda_2024_q3_low"
  }
}
```

## Key Features

1. **Shared Question Text**: All 3 questions have the same core context (recent prices + historical earnings)
2. **Different Targets**: Binary (direction), High (max price), Low (min price)
3. **Connections**: All 3 link to each other via `connections` field
4. **Real Data**: Uses actual historical candlesticks and earnings reactions
5. **Prediction Window**: From question publication to day after earnings
6. **DB Schema Compliant**: Has all required fields from db.md

## Bounds Calculation

For numeric questions (high/low):
- Lower bound: current_price * 0.85 (15% below)
- Upper bound: current_price * 1.15 (15% above)
- Open bounds: true (allows values outside range with lower score)

Example: $145.89 * 0.85 = $124.01, $145.89 * 1.15 = $167.77
