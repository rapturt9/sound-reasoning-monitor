# Forecast Report: 20-Year Treasury Yield on December 4, 2025

**Backtesting Date**: November 24, 2025
**Forecast Date**: December 4, 2025
**Forecast Horizon**: 10 days

---

## Executive Summary

This report forecasts the value of the 20-Year Treasury Yield (DGS20 series from FRED) on December 4, 2025, based on economic conditions and data available through November 24, 2025.

**Central Estimate**: 4.68%
**Confidence Level**: MEDIUM
**Distribution Type**: Normal distribution with σ = 0.15% (150 bps)

---

## Question Details

- **Series**: Market Yield on U.S. Treasury Securities at 20-Year Constant Maturity, Quoted on an Investment Basis (DGS20)
- **Last Known Value**: 4.68% (November 20, 2025)
- **Forecast Date**: December 4, 2025
- **Resolution Criteria**: FRED API datapoint matching 2025-12-04 (or within 1 day previous per update frequency)

---

## Research Findings

### Recent History
- **October 22, 2025**: 20-year yield at 4.506% (auction)
- **November 20, 2025**: 20-year yield at 4.68% (most recent)
- **Change**: +17.4 bps over 29 days, or +6 bps per day

### Related Yields (as of early November 2025)
- **10-year yield**: 4.09% (Nov 7)
- **30-year yield**: 4.70% (Nov 7)
- **10-20 spread**: ~55 bps (typical)
- **20-30 spread**: ~20 bps

### Macroeconomic Context

#### Federal Reserve Policy
- **October 29, 2025**: Fed cut rates by 25 bps to 3.75%-4.00% target range
- **December Expectations**: 65% market probability of another 25 bps cut
- **Overall Stance**: Cautious easing while monitoring inflation

#### Inflation
- **Latest CPI** (October 2025): 3.0% YoY
- **Core CPI**: 3.0%
- **Fed's Preferred Measure (PCE)**: ~2.7-3.0%, above 2% target
- **Assessment**: Inflation sticky above 2% target; market expectations have declined from earlier 2025 levels

#### Labor Market
- **Recent Weakness**: ADP showing job losses in 3 of last 4 months
- **Market Sentiment**: ~50% household expectation of rising unemployment
- **Fed Priority**: Protecting employment as risk focus shifts from inflation

#### Treasury Supply and Demand
- **November Borrowing**: Treasury plans $125 billion in new issuance
- **Long-term Outlook**: $3 trillion in additional borrowing projected over next decade
- **Term Premium**: At elevated levels (significant support for longer yields)
- **Fed Actions**: Ending QT and beginning T-bill purchases in December

### Yield Curve Dynamics
- **Curve Shape**: Steepening (bull steepening pattern)
- **2-10 Spread**: ~50-54 bps as of late October/early November
- **Implications**: Long-end yields relatively sticky despite front-end easing
- **Reuters Forecast**: Expect modest yield curve steepening by January 2026

### Market Outlook
- **Reuters Survey** (50+ bond strategists, Nov 6-13):
  - 10-year yield forecast: 4.10% in 3 months, 4.21% in 1 year
  - **Interpretation**: Long yields expected to rise modestly despite Fed cuts
  - **Drivers**: Term premium, supply pressures, sticky inflation expectations

---

## Analysis and Reasoning

### Key Factors Supporting the Central Estimate

1. **Recent Value Known**: Last observation on Nov 20, 2025 was 4.68%
   - Only 14 days between Nov 24 (cutoff) and Dec 4 (forecast date)
   - Historical daily moves: ~6 bps per day (very small)
   - Limited time for major repricing

2. **Sticky Long-End Yields**:
   - Despite Fed easing, long yields not falling significantly
   - Term premium elevated and likely to remain so
   - Treasury supply pressures persist
   - Supports yields holding near current levels

3. **Inflation Remains Sticky**:
   - Core inflation at 3.0%, well above 2% target
   - Real yields still attractive
   - No catalyst for major yield collapse

4. **Fed Meeting Timing**:
   - Fed's December meeting is Dec 17-18
   - Dec 4 is before the meeting, so minimal pre-meeting repricing
   - Market already priced in expected December cut

### Uncertainty Factors

1. **Economic Data Between Nov 24-Dec 4**:
   - Employment reports could shift expectations
   - Any inflation data could surprise
   - These are known unknowns that could shift the market

2. **Yield Curve Steepening**:
   - If steepening accelerates, could push 20-year higher
   - If curve flattens, could push 20-year lower
   - Current bias is toward continued steepening

3. **Market Risk Sentiment**:
   - Risk-off sentiment could support Treasuries
   - Risk-on could push yields higher on growth optimism
   - Unclear direction given mixed economic signals

### Why Not a Tight Distribution?

Despite knowing the Nov 20 value and having only 14 days:
- Economic data TBD in this window
- Term premium dynamics could shift
- Market positioning could create volatility
- Treasury supply could impact pricing
- Standard deviation of 150 bps (~1% range for 10th-90th spread) accounts for these uncertainties

---

## Probability Distribution

### Percentile Distribution

| Percentile | Value (%) |
|-----------|-----------|
| 1st       | 4.2165    |
| 5th       | 4.4333    |
| 10th      | 4.4877    |
| 20th      | 4.5537    |
| 25th      | 4.5789    |
| 30th      | 4.6014    |
| 40th      | 4.6420    |
| **50th**  | **4.6800** |
| 60th      | 4.7180    |
| 70th      | 4.7586    |
| 75th      | 4.7811    |
| 80th      | 4.8063    |
| 90th      | 4.8723    |
| 95th      | 4.9267    |
| 99th      | 5.1435    |

**10th-90th Range**: 4.49% to 4.87% (38 bps spread)

### Scenario Analysis

| Scenario | Probability | Yield | Rationale |
|----------|-------------|-------|-----------|
| Major Fed Pivot + Deflation Fears | 10% | 4.35% | Unexpected economic weakness |
| Modest Risk-Off, Yields Fall | 15% | 4.50% | Employment data disappoints |
| **Stable/Hold - Most Likely** | **50%** | **4.68%** | Data roughly in line with expectations |
| Inflation Concerns Rise | 15% | 4.85% | CPI/inflation data surprises higher |
| Major Inflation Shock | 10% | 5.05% | Unexpected inflation acceleration |

---

## Validation Checks

### Bounds Verification
- **Question Bounds**: [3.77791, 5.8075]
- **1st Percentile**: 4.2165% ✓ (within bounds)
- **99th Percentile**: 5.1435% ✓ (within bounds)

### Distribution Quality
- **Strictly Increasing**: ✓ PASS
- **Reasonable Spread**: ✓ PASS (10th-90th = 38 bps, appropriate given short horizon)
- **Central Estimate**: ✓ PASS (at 50th percentile)

---

## Assumptions

1. **No major geopolitical shocks** between Nov 24-Dec 4
2. **Economic data** between Nov 24-Dec 4 is **not extreme** in either direction
3. **Fed maintains cautious stance** (no emergency rate actions)
4. **Term premium remains elevated**, supporting longer yields
5. **Treasury supply** absorbs normally without disruption
6. **No significant shift** in inflation expectations

---

## Sensitivity Analysis

### What Could Move Yields Significantly?

**Lower (below 4.50%)**:
- Unexpected economic weakness (employment drops significantly)
- Flight-to-quality on market stress
- Hawkish Fed pivot gets reversed due to data

**Higher (above 4.85%)**:
- Inflation surprise (CPI significantly above expectations)
- Economic data stronger than expected
- Term premium compression
- Reversal of risk-off sentiment

---

## Confidence Assessment

**Confidence Level: MEDIUM**

**Factors Supporting Higher Confidence:**
- Recent data point is known (Nov 20: 4.68%)
- Short time horizon (only 14 days)
- Limited historical volatility in this period

**Factors Limiting Confidence:**
- New economic data will arrive (CPI, employment)
- Fed communication could shift expectations
- Yield curve dynamics still evolving
- Inflation expectations could shift
- Term premium could change

---

## Conclusion

The 20-year Treasury yield is forecast to be **4.68%** on December 4, 2025, with a 50% probability of being at or near this level. The distribution reflects moderate uncertainty (150 bps standard deviation) around this central estimate, capturing the possibility of economic surprises in the 10-day window but anchored to the known recent value.

The most likely range is **4.49%-4.87%** (10th-90th percentiles), with tail risks potentially extending to 4.22%-5.14%.

**Key Insight**: The stickiness of the long end of the curve, elevated term premium, and short time horizon all suggest yields will remain relatively stable near current levels, absent a major economic surprise or shift in Fed expectations.

---

**Report Date**: December 8, 2025 (analyzing backtesting scenario as of November 24, 2025)
**Analysis Complete**: Ready for forecast submission
