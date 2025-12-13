# LLM Advantage Analysis: Kalshi Markets

## Overview
This analysis evaluated **15,000 Kalshi markets** to identify those where LLM forecasting agents have the strongest competitive advantage. The focus was on the **top 200 markets by trading volume** to ensure liquidity and real-world relevance.

## Methodology

### Scoring Framework (1-10)
- **High Score (8-10)**: Requires qualitative reasoning, news synthesis, contextual understanding
- **Medium Score (5-7)**: Mix of quantitative and qualitative factors
- **Low Score (1-4)**: Pure sports betting, simple price thresholds, or pure quantitative patterns

### Evaluation Criteria

**High LLM Advantage Categories:**
1. **Political/Personnel Decisions** (+4 points)
   - Elections, appointments, nominations, confirmations
   - Requires understanding of political dynamics and polling

2. **Speech/Statement Predictions** (+3 points)
   - What public figures will say in speeches, press conferences, earnings calls
   - Requires contextual understanding and rhetorical analysis

3. **Corporate Earnings Calls** (+3 points)
   - Predicting topics/keywords in earnings discussions
   - Requires business acumen and market analysis

4. **Awards/Subjective Judgments** (+3 points)
   - Game awards, artistic recognition, cultural judgments
   - Requires understanding of trends and community sentiment

**Disqualification Categories:**
- **Sports Betting**: Score capped at 2/10 (minimal LLM edge)
- **Simple Price Thresholds**: Score capped at 3/10 (e.g., "BTC > $100k?")

## Results

### High-Advantage Markets Identified
- **Total candidates**: 39 markets with score ≥ 7/10
- **Total trading volume**: $2,610,647
- **Average volume per market**: $66,940

### Score Distribution
| Score | Count | Percentage |
|-------|-------|------------|
| 10/10 | 17    | 43.6%      |
| 9/10  | 7     | 17.9%      |
| 8/10  | 15    | 38.5%      |

## Top Market Categories

### 1. Corporate Earnings Call Predictions (Score: 10/10)
**Example**: "What will Costco Wholesale Corporation say during their next earnings call?"
- **Volume Leader**: $137,009
- **Why High LLM Advantage**:
  - Requires analyzing recent business performance, market trends, competitive landscape
  - LLMs can synthesize news, financial reports, and industry context
  - Predicting specific keywords requires understanding strategic priorities

### 2. Political Speech Predictions (Score: 10/10)
**Example**: "What will Donald Trump say during remarks at the Congressional Ball?"
- **Volume Leader**: $49,399
- **Why High LLM Advantage**:
  - Requires understanding political context, current events, and rhetorical patterns
  - LLMs excel at analyzing historical speech patterns and current priorities
  - Qualitative reasoning about messaging strategy

### 3. Election Margin Predictions (Score: 9/10)
**Example**: "Will Virginia Attorney General election have the smallest margin of victory in 2025 U.S. Elections?"
- **Volume Leader**: $333,326
- **Why High LLM Advantage**:
  - Comparative analysis across multiple races
  - Requires synthesizing polling data, demographic trends, political dynamics
  - More qualitative than simple win/loss predictions

### 4. Awards Predictions (Score: 8/10)
**Example**: "2025 Best Adaptation?" (Game Awards)
- **Volume**: $72,118
- **Why High LLM Advantage**:
  - Requires understanding cultural trends and community sentiment
  - Analysis of artistic merit, critical reception, popularity
  - LLMs can analyze reviews, social media buzz, industry discourse

### 5. Celebrity/Public Figure Statements (Score: 8/10)
**Example**: "What will Ben Cohen or Jerry Greenfield say during The Late Show with Stephen Colbert?"
- **Volume Leader**: $123,396
- **Why High LLM Advantage**:
  - Understanding speaker's values, recent controversies, show format
  - Contextual reasoning about messaging priorities

## Markets to Avoid

Based on the analysis, the following market types showed **minimal LLM advantage**:

1. **Pure Sports Betting** (Score: 2/10)
   - Example: "Army at UMBC Winner?" (Volume: $1.5M)
   - Historical team performance is more predictive than qualitative reasoning

2. **Simple Price Thresholds** (Score: 3/10)
   - Example: "BTC price up in next 15 mins?" (Volume: $908)
   - Technical analysis and momentum more relevant than LLM reasoning

3. **Pure Market Indices** (Score: 5/10)
   - Example: "Will S&P 500 be above 6849.9999?" (Volume: $84,795)
   - Quantitative models likely outperform qualitative reasoning

## Strategic Recommendations

### Best Targets for LLM Forecasting
1. **Corporate earnings call keyword predictions** (10/10 score, good volume)
2. **Political speech content predictions** (10/10 score, moderate volume)
3. **Election margin comparisons** (9/10 score, excellent volume)
4. **Awards and subjective cultural judgments** (8/10 score, good volume)

### Implementation Priority
**Tier 1 (Start Here)**:
- Earnings call predictions: Highest volume in the 10/10 category
- Political elections: Best balance of volume and LLM advantage

**Tier 2 (Next Phase)**:
- Political speech predictions: Strong LLM fit, moderate volume
- Awards predictions: Cultural reasoning, decent volume

**Avoid**:
- Sports betting (70%+ of top volume markets, but score 2/10)
- Short-term price movements (low LLM advantage)

## Key Insights

1. **Volume ≠ LLM Advantage**: The highest volume markets (sports) have the lowest LLM advantage
2. **Sweet Spot**: Markets requiring news synthesis + contextual reasoning + qualitative judgment
3. **Liquidity Exists**: 39 high-quality markets with avg $67k volume provides sufficient opportunity
4. **Category Diversity**: Strong candidates across politics, business, culture, and current events

## Next Steps

1. **Develop specialized prompts** for each high-value category
2. **Build test harnesses** using the identified 39 markets
3. **Benchmark performance** on earnings call and political speech predictions
4. **Monitor new markets** in these categories as they appear on Kalshi
