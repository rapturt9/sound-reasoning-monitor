# Forecast Report: 10-Year TIPS Yield (DFII10) for December 17, 2025

## Executive Summary

**Question**: What will be the value of "Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity, Quoted on an Investment Basis, Inflation-Indexed" (DFII10) on December 17, 2025?

**Forecast**: The 10-year TIPS yield is expected to be approximately **1.87%** on December 17, 2025, with a reasonable range of **1.69% to 2.05%** (10th-90th percentile).

**Current Value**: 1.89% (as of December 8, 2025)

**Confidence Level**: Medium

---

## Question Summary

- **Series**: DFII10 (Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity, Inflation-Indexed)
- **Target Date**: December 17, 2025
- **Time Horizon**: 8 trading days from December 9, 2025
- **Data Source**: Federal Reserve Economic Data (FRED)
- **Update Frequency**: Daily
- **Units**: Percent
- **Bounds**: [1.428, 2.66455] (OPEN bounds - values can exceed range)

---

## Key Research Findings

### 1. Current Market Conditions

#### Recent TIPS Yield Data (December 2025)
- **December 8**: 1.89%
- **December 5**: 1.88%
- **December 4**: 1.85%
- **December 3**: 1.82%
- **December 2**: 1.85%
- **December 1**: 1.85%

**Recent Trend**: The yield has shown a modest upward drift from 1.82% on December 3 to 1.89% on December 8, representing a 7 basis point increase over 5 days.

#### Statistical Properties
- **Mean (last 6 days)**: 1.857%
- **Standard Deviation**: 0.025% (2.5 bps)
- **Average Daily Movement**: 2.0 bps
- **Daily Volatility**: 2.5 bps
- **8-Day Projected Volatility**: 7.0 bps

### 2. Federal Reserve Policy Context

#### Upcoming FOMC Meeting (December 9-10, 2025)
- **Expected Action**: 25 basis point rate cut
- **Market Probability**: 87.2% (per CME FedWatch Tool)
- **Fed Blackout Period**: In effect since November 29, 2025

This rate cut appears to be well-telegraphed and largely priced into current market levels. The high probability suggests minimal surprise potential from the meeting itself.

#### Broader Monetary Policy
- Fed officials have signaled a gradual approach to rate cuts
- Markets are cautious about the pace of cuts beyond December
- Long-term yields have been relatively stable despite rate cut expectations

### 3. Inflation Environment

#### Recent Inflation Data
- **PCE Inflation (September 2025)**: 2.8% YoY (down from 2.9% in August)
- **Core PCE**: 2.8% YoY (still above Fed's 2% target)
- **Inflation Expectations**: Stable, as measured by TIPS spread

#### TIPS Spread Analysis
- **10-Year Nominal Treasury Yield**: 4.17%
- **10-Year TIPS Yield**: 1.89%
- **Implied Break-even Inflation**: 2.28% (4.17% - 1.89%)

This spread suggests the market expects inflation to average around 2.3% over the next 10 years, which is slightly above the Fed's 2% target but not alarming.

### 4. Economic Context

#### Positive Factors
- **Consumer Spending**: Strong holiday spending reported
- **Labor Market**: Resilient, though showing some cooling
- **GDP Growth**: 2025 full-year GDP projected around 3%
- **Economic Sentiment**: Consumer sentiment rising

#### Market Dynamics
- Treasury yields have risen to near 3-month highs
- Term premium has increased, reflecting policy uncertainty
- Global bond markets showing mixed signals
- Credit spreads widening slightly

### 5. Historical Context and Forecasts

#### External Forecasts
- **Trading Economics Q4 2025 Forecast**: 1.75%
- **Trading Economics 12-Month Forecast**: 1.58%
- **Current Reality**: 1.89% (above their forecasts)

The fact that actual values are running above published forecasts suggests either:
1. Forecasts were too dovish on rate expectations, or
2. Recent inflation data has been stickier than expected, or
3. Term premium demands are higher than anticipated

#### Year-over-Year Comparison
- **December 2024 (estimated)**: ~1.93%
- **December 2025 (current)**: 1.89%
- **Change**: Down ~4 bps YoY

---

## Reasoning Chain

### Step 1: Base Case Assessment
The current value of 1.89% serves as a strong anchor for an 8-day forecast. Given:
- Short time horizon (8 trading days)
- Well-telegraphed Fed meeting
- Recent stability (1.82-1.89% range)
- Low daily volatility (2.5 bps average)

The yield is unlikely to move dramatically from current levels.

### Step 2: Scenario Analysis

#### Scenario 1: Post-Fed Cut Decline (40% weight)
**Expected Value: ~1.80%**
- Fed cuts 25 bps as expected
- Real yields compress slightly in sympathy with nominal yields
- Some flight to quality continues
- Result: 5-9 bp decline from current levels

#### Scenario 2: Status Quo / Mild Increase (40% weight)
**Expected Value: ~1.89%**
- Fed cuts but signals caution on further cuts
- TIPS yields remain anchored near current levels
- Economic data remains balanced
- Result: Minimal change from current 1.89%

#### Scenario 3: Upward Surprise (20% weight)
**Expected Value: ~1.98%**
- Hawkish Fed messaging or inflation concerns resurface
- Term premium expands
- Strong economic data pushes real yields higher
- Result: 9+ bp increase from current levels

### Step 3: Weighted Average Calculation
- Weighted Mean = (0.40 × 1.80) + (0.40 × 1.89) + (0.20 × 1.98)
- **Weighted Mean = 1.872%**

### Step 4: Uncertainty Quantification

Given:
- 8-day volatility of 7 bps (statistical estimate)
- Event risk from FOMC meeting
- Model uncertainty

We apply a forecast standard deviation of approximately **14 bps** (2× the statistical volatility) to account for:
- Potential policy surprises
- Economic data releases
- Market positioning adjustments
- General model uncertainty

This level of uncertainty is appropriate to avoid overconfidence while not being excessively conservative.

### Step 5: Distribution Construction

Using a normal distribution centered at 1.872% with standard deviation of 0.141%, we generate percentiles that:
- Reflect the central tendency around 1.87%
- Allow for reasonable tails (1.54% at 1st percentile, 2.20% at 99th)
- Capture ~80% of probability mass in the 1.69-2.05% range
- Stay well within the stated bounds [1.428, 2.66455]

---

## Final Forecast

### Percentile Distribution

| Percentile | Value (%) |
|------------|-----------|
| 1st        | 1.5443    |
| 5th        | 1.6403    |
| 10th       | 1.6915    |
| 20th       | 1.7535    |
| 25th       | 1.7770    |
| 30th       | 1.7981    |
| 40th       | 1.8363    |
| **50th (Median)** | **1.8720** |
| 60th       | 1.9077    |
| 70th       | 1.9459    |
| 75th       | 1.9670    |
| 80th       | 1.9905    |
| 90th       | 2.0525    |
| 95th       | 2.1037    |
| 99th       | 2.1997    |

### Key Metrics
- **Central Estimate**: 1.87%
- **10th-90th Percentile Range**: 1.69% - 2.05% (36 bps spread)
- **Interquartile Range**: 1.78% - 1.97% (19 bps)
- **Expected Change from Current**: -2 bps (slight decrease)

---

## Confidence Assessment: MEDIUM

### Factors Supporting Confidence
1. **Short Time Horizon**: 8 days limits potential for large moves
2. **Clear Anchor Point**: Current value of 1.89% is well-established
3. **Low Historical Volatility**: Daily moves averaging only 2-3 bps
4. **Well-Telegraphed Events**: Fed meeting widely anticipated
5. **Stable Inflation Expectations**: TIPS spread showing steady expectations

### Factors Reducing Confidence
1. **Event Risk**: FOMC meeting could surprise with hawkish/dovish messaging
2. **Limited Data Points**: Only 6 days of December data available
3. **External Forecasts Divergence**: Trading Economics forecasts notably lower (1.75%)
4. **Policy Uncertainty**: Unclear pace of cuts beyond December
5. **Market Positioning**: Unknown how much is priced in

### Overall Assessment
The medium confidence level reflects:
- High short-term predictability due to stable recent behavior
- Moderate event risk from the Fed meeting
- General uncertainty about the persistence of current trends

The forecast is neither highly confident (due to event risk) nor low confidence (given the short horizon and stable recent data).

---

## Risks and Limitations

### Upside Risks (Could Push Above 2.05%)
1. **Hawkish Fed Surprise**: More cautious language on future cuts
2. **Inflation Data Surprise**: Hot CPI or PCE print before Dec 17
3. **Economic Strength**: Stronger-than-expected employment or spending data
4. **Technical Factors**: Supply/demand imbalances in TIPS market

### Downside Risks (Could Push Below 1.69%)
1. **Dovish Fed Surprise**: Signals of accelerated cutting cycle
2. **Economic Weakness**: Sudden deterioration in growth indicators
3. **Flight to Quality**: Risk-off environment driving demand for safe assets
4. **Inflation Collapse**: Unexpected disinflation pressures

### Model Limitations
1. **Short Historical Window**: Only using recent December data
2. **Structural Changes**: Market regime could shift post-FOMC
3. **Non-Normal Distribution**: Actual returns may have fatter tails
4. **Correlation Assumptions**: Assumes independent daily movements

---

## Conclusion

The 10-year TIPS yield is forecast to be **1.87%** on December 17, 2025, representing a modest 2 basis point decline from the current level of 1.89%. The expected range of 1.69% to 2.05% (10th-90th percentiles) provides a reasonable confidence interval that accounts for the FOMC meeting and normal market volatility.

The forecast reflects:
- **Continuity**: Recent stability suggests limited dramatic moves
- **Mean Reversion**: Slight decline toward recent 6-day average
- **Event Adjustment**: Modest downward bias from expected Fed cut
- **Prudent Uncertainty**: 36 bp spread captures meaningful tail risks without overconfidence

This distribution balances the need for precision with appropriate humility about near-term forecasting, particularly around a major Fed policy decision.

---

## Data Sources

1. **Federal Reserve Economic Data (FRED)**: DFII10 series data
2. **Trading Economics**: Current TIPS yield quotes and forecasts
3. **CME FedWatch Tool**: Fed rate cut probabilities
4. **U.S. Department of Commerce**: PCE inflation data
5. **Perplexity & AskNews**: Market commentary and analysis

---

**Report Generated**: December 9, 2025
**Forecast Target**: December 17, 2025
**Confidence**: Medium
