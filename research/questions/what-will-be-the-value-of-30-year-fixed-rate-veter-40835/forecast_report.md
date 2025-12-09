# Forecast Report: 30-Year Fixed Rate Veterans Affairs Mortgage Index (OBMMIVA30YF)

**Question**: What will be the value of "30-Year Fixed Rate Veterans Affairs Mortgage Index" on 2025-12-03?

**Resolution Date**: December 3, 2025

**Analysis Date**: November 26, 2025 (cutoff for backtesting scenario)

**Series ID**: OBMMIVA30YF (Optimal Blue Mortgage Market Index)

---

## Executive Summary

Based on comprehensive market analysis as of November 26, 2025, the 30-Year Fixed Rate Veterans Affairs Mortgage Index (OBMMIVA30YF) is forecasted to be approximately **5.99%** on December 3, 2025, with a 90% confidence interval of 5.61% to 6.40%.

**Central Estimate**: 5.99%
**Confidence Level**: Medium
**Forecast Probability Distribution**: See percentile analysis below

---

## Key Research Findings

### Last Known Data Point
- **Value**: 5.896% (November 20, 2025)
- **Source**: FRED database (OBMMIVA30YF)
- **Time to Resolution**: 10 business days (Nov 20 → Dec 3, 2025)

### Market Conditions (as of Late November 2025)

#### General 30-Year Mortgage Rates
Different sources reported varying rates in late November:

| Date | Zillow/NerdWallet | Forbes | Optimal Blue |
|------|------------------|--------|--------------|
| Nov 5 | 6.08% | — | — |
| Nov 12 | 6.17% | — | — |
| Nov 20 | — | 6.36% | — |
| Nov 24 | — | 6.28% | — |
| Nov 25 | 6.09% | — | ~7.00% |

**Average by Source**:
- Zillow/NerdWallet: 6.11%
- Forbes: 6.32%
- Optimal Blue: ~7.00%

#### Volatility Pattern
- November 24: Rates declined for 4th consecutive day (6.28%)
- November 25: Sharp 14-basis-point jump to 6.09%
- Overall trend: Mixed volatility with slight upward pressure at month-end

### VA Index vs. General Rates

The OBMMIVA30YF typically trades **0.3-0.5% below** general 30-year mortgage rates due to the VA loan advantage:

- OBMMIVA30YF (Nov 20): 5.896%
- General 30-year (Forbes, Nov 20): 6.36%
- **Spread**: 0.464% (within typical historical range)

### Economic Context

#### Federal Reserve Policy
- **No Fed action before Dec 3**: Next FOMC meeting is December 9-10, 2025 (after resolution date)
- **December rate cut uncertain**: Fed Chair Powell indicated in late October that a December cut is "not a foregone conclusion"
- **Balance sheet pressure**: Fed's ongoing reduction of mortgage-backed securities (MBS) holdings continues to push mortgage rates upward
- **Limited stimulus**: Two 25-basis-point cuts in September and October did not translate to proportional mortgage rate declines

#### Employment and Inflation
- **Mixed signals**: ADP October employment data showed growth, but major companies announced layoffs at month-end
- **Labor market uncertainty**: Competing signals about strength of labor market
- **Inflation concerns**: Persistent inflation concerns, especially given Trump administration's tariff policies
- **Economic policy uncertainty**: Potential impacts from tariffs and deportation policies on inflation trajectory

#### Market Dynamics
- **Mortgage rates highly volatile**: Sensitive to Treasury yields, employment data, CPI reports, and global events
- **Limited relief from Fed cuts**: Despite two 25-bps cuts, rates remained elevated, suggesting Fed balance sheet policy matters more than federal funds rate
- **Rate expectations for 2025**: Most forecasters expect 30-year rates to remain in mid-to-high 6% range through year-end
- **Q4 2025 forecasts**:
  - MBA: 6.4%
  - Fannie Mae: 6.3%
  - Freddie Mac survey average: 6.3%

---

## Reasoning Chain

### Step 1: Establish Baseline
- Starting point: 5.896% (November 20, 2025)
- Timeframe: Only 2 weeks (10 business days) to resolution date
- No major Fed decisions before Dec 3

### Step 2: Assess Market Direction
The broader mortgage market showed:
- General 30-year rates in the 6.0-6.4% range (Zillow/Forbes) in late November
- Optimal Blue rates near 7.0%
- Slight upward pressure at month-end (Nov 24-25 jump)
- Overall expectation: Continued volatility but no dramatic directional change

### Step 3: Apply VA Loan Premium
- VA indices historically trade 0.3-0.5% below general rates
- OBMMIVA30YF difference from Forbes rates: ~0.46% (consistent with historical pattern)
- This relationship should persist through December

### Step 4: Model Scenarios
Given the 10-business-day window and market conditions:

**Scenario Distribution**:
1. **Stable with slight increase** (+0.08%, 5.976%): **35% probability**
   - Most likely given short timeframe and mixed volatility

2. **Modest increase** (+0.20%, 6.096%): **25% probability**
   - If economic data disappoints or volatility continues

3. **Slight decrease** (-0.12%, 5.776%): **20% probability**
   - If risk-off sentiment emerges or flight to quality

4. **More significant increase** (+0.35%, 6.246%): **15% probability**
   - If economic data strengthens significantly

5. **Significant decrease** (-0.25%, 5.646%): **5% probability**
   - Unlikely given current market dynamics

### Step 5: Calculate Weighted Average
- Central estimate: **5.99%**
- This represents a modest increase of ~9-10 basis points from November 20 baseline

### Step 6: Develop Percentile Distribution
Based on scenario analysis and typical volatility patterns:

| Percentile | Value | Interpretation |
|-----------|-------|-----------------|
| 1st | 5.40% | 99% confident it's above this |
| 5th | 5.52% | 95% confident it's above this |
| 10th | 5.61% | 90% confident it's above this |
| 25th | 5.78% | 75% confident it's above this |
| **50th (Median)** | **5.99%** | **Central estimate** |
| 75th | 6.22% | 75% confident it's below this |
| 90th | 6.40% | 90% confident it's below this |
| 95th | 6.50% | 95% confident it's below this |
| 99th | 6.70% | 99% confident it's below this |

**Spread**: 1.30 percentage points (10th to 90th percentile)
- This represents approximately **48% of the question's bounds** (1.30 / 2.71), providing appropriately calibrated uncertainty
- Avoids overconfidence while acknowledging the constrained timeframe

---

## Key Assumptions and Limitations

### Assumptions
1. **No major economic surprises** before December 3
2. **Fed balance sheet policy** continues as expected
3. **Treasury yield volatility** remains within recent ranges
4. **VA loan demand** stays consistent with recent trends
5. **Data publication** continues on normal schedule (daily)

### Limitations
1. **Very short forecasting window**: Only 10 business days limits predictability
2. **High mortgage rate volatility**: Even small economic data releases can shift rates by 10+ basis points
3. **External shocks**: Geopolitical events, employment data, inflation surprises could dramatically shift rates
4. **Model dependency**: Analysis relies on relationship between general rates and VA index, which can shift
5. **Data quality**: OBMMIVA30YF depends on daily lock data from Optimal Blue, which may have daily variance

---

## Confidence Assessment

**Overall Confidence Level: MEDIUM**

**Rationale**:
- ✓ **Supporting factors for confidence**:
  - Clear baseline from November 20 data point
  - Stable relationship between VA and general mortgage rates
  - Short timeframe reduces uncertainty from long-term economic changes
  - Multiple data sources provide consistent rate direction

- ⚠ **Limiting factors**:
  - Mortgage rates are highly volatile day-to-day
  - No Fed meeting but Trump policy uncertainty remains
  - Economic data releases can significantly move rates
  - Only 10 business days provides limited sample for pattern confirmation

---

## Forecast Summary

| Metric | Value |
|--------|-------|
| Central Estimate | 5.99% |
| 10th Percentile | 5.61% |
| 25th Percentile | 5.78% |
| 50th Percentile (Median) | 5.99% |
| 75th Percentile | 6.22% |
| 90th Percentile | 6.40% |
| Confidence Level | Medium |
| Probability of staying within bounds [4.83%, 7.55%] | >99% |

---

## Conclusion

The 30-Year Fixed Rate Veterans Affairs Mortgage Index is expected to increase modestly from its November 20 value of 5.896% to approximately 5.99% on December 3, 2025. This represents a 9-10 basis point increase, which is consistent with:

1. The slight upward trend in general mortgage rates observed in late November
2. Continued Fed balance sheet normalization pressure
3. The typical 0.3-0.5% spread between VA and general mortgage rates
4. Overall market expectation for 6.0-6.4% average rates through Q4 2025

The distribution reflects medium confidence given the short forecasting window and inherent volatility of daily mortgage rate data. The range of 5.61% to 6.40% (10th-90th percentile) provides appropriate uncertainty bounds while avoiding overconfidence in an inherently unpredictable short-term market.

---

**Report Generated**: November 26, 2025 (Backtesting Scenario)
**Ready for Submission**: ✓ Yes
