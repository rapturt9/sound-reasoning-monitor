# Forecast Report: 20-Year Treasury Yield for December 4, 2025

**Forecast Date**: November 24, 2025 (Backtesting Scenario)
**Resolution Date**: December 4, 2025
**Variable**: Market Yield on U.S. Treasury Securities at 20-Year Constant Maturity (DGS20)
**Units**: Percent

---

## Executive Summary

Based on comprehensive analysis of economic data, Fed policy stance, and Treasury market conditions as of November 24, 2025, I forecast the 20-year Treasury yield (DGS20) on December 4, 2025 to have a central estimate of **4.62%** with a range from the 10th to 90th percentiles of approximately 4.34% to 4.90%.

**Key Reasoning**: The labor market has shown weakness in November (rising continuing claims, soft ADP data) while inflation remains moderately elevated at 2.7% core CPI. The Federal Reserve is in an easing cycle but proceeding cautiously. The yield curve remains steep, reflecting growth concerns. A 10-14 day holding period allows for modest movement but not dramatic repricing.

---

## Question Details

- **Series ID**: DGS20 (FRED)
- **Definition**: Market Yield on U.S. Treasury Securities at 20-Year Constant Maturity, Quoted on an Investment Basis
- **Last Known Data Point**: November 20, 2025: **4.68%**
- **Valid Range**: [3.77791, 5.8075] (Open bounds - values can exceed)
- **Update Frequency**: Daily
- **Seasonal Adjustment**: Not Seasonally Adjusted

---

## Research Findings

### Recent Data Points

| Date | Event/Data | 20-Yr Yield | Context |
|------|-----------|------------|---------|
| Nov 20, 2025 | Jobs report mixed | **4.68%** | Continuing claims high, but payroll surprise positive |
| Nov 18, 2025 | Market snapshot | ~4.72% | (Estimated from 30-year ~4.72%) |
| Nov 12, 2025 | ADP weakness | ~4.67% | Nov ADP showed -11K jobs (vs +42K prior) |
| Nov 7, 2025 | Consumer confidence collapse | ~4.70% | University of Michigan hit 50.3 (2022 low) |
| Oct 29, 2025 | Fed rate cut | ~4.65% | Fed cut 25 bps to 3.75%-4.00% |
| Oct 22, 2025 | 20-year bond auction | **4.506%** | Yield down from prior 4.613% |

### Key Economic Drivers

#### Labor Market (PRIMARY CONCERN)
- **Strength**: September non-farm payroll +119,000 (beat +51,000 forecast, significant revision upward from -400,000)
- **Weakness**:
  - November ADP: -11,000 (shift from +42,000 in October)
  - Continuing unemployment claims: 1.974 million (above 1.95 million forecast)
  - Unemployment rate: 4.4% (above 4.3% forecast)
  - Initial jobless claims: 220,000 (slightly better than 227,000 forecast)

**Assessment**: Mixed but increasingly concerning. The revision on September payrolls is positive, but November ADP and continuing claims suggest deterioration. Labor market weakness is a primary driver for Fed to maintain easing bias.

#### Inflation (MODERATING BUT STILL ELEVATED)
- **September 2025 CPI**:
  - Headline: +0.31% m/m (below +0.37% forecast) ✓
  - Core: +0.227% m/m (below +0.29% forecast) ✓
  - Core (annual): 2.7% (elevated but moderating)
  - Owners' Equivalent Rent: Sharp deceleration to 0.13% m/m

**Assessment**: Inflation is cooling from prior highs but remains above Fed's 2% target. The OER deceleration is important as housing inflation was a key stickiness factor. This supports Fed easing but prevents aggressive rate cuts.

#### Federal Reserve Policy
- **October 29 Action**: Cut 25 bps to 3.75%-4.00% (first cut since December 2024)
- **December Outlook**: CME FedWatch shows ~67% probability of another 25 bps cut
- **Fed Stance**: Data-dependent, cautious balancing act between inflation and employment risks
- **Political Risk**: Trump administration pressuring for more aggressive easing; debate over Powell's successor

**Assessment**: Fed committed to easing but in "risk management" mode, not panic mode. Another cut likely in December but no signal of 50 bps.

#### Treasury Market Technicals
- **Yield Curve**: Steep (2-30 spread ~114 bps on Nov 18), indicating growth concerns and flight to quality
- **Recent Curve Moves**: Re-steepening as front-end (2-year) yields fall faster than long-end
- **Issuance**: $125 billion November refunding, but demand generally decent
- **Fed Balance Sheet**: Will become net buyer of T-bills starting in December

**Assessment**: Long-end yields constrained by growth concerns but supported by fiscal needs and term premium.

### Historical Context

- **20-Year Yields in 2025**:
  - July 11: ~4.43% (estimated, 10-year at 4.43%, 30-year at 4.96%)
  - August 1: ~4.60% (estimated)
  - October 22: 4.506% (auction)
  - November 20: 4.68% (confirmed)

**Trend**: Yields fell from early summer peaks (4.96% for 30-year) to October lows (4.506% auction) but have stabilized/rebounded to 4.68% in November. The rise reflects modest inflation resilience and realization that Fed won't cut aggressively.

---

## Analysis & Methodology

### Scenario-Based Approach

**Scenario 1: Labor Weakness Dominates (40% probability)**
- Probability: 40%
- Range: 4.40%-4.60%
- Driver: Continued deterioration in employment data (ADP, initial claims spike, significant payroll miss)
- Fed Response: Accelerates easing, signals December + January cuts
- Market Move: Long yields decline 8-28 bps from Nov 20

**Scenario 2: Base Case - Stability (45% probability)**
- Probability: 45%
- Range: 4.55%-4.75%
- Driver: Mixed data environment persists, Fed remains cautious
- Yield Path: Modest decline or stability as markets digest data
- Market Move: 4.50-4.75 range with slight bias toward lower end

**Scenario 3: Inflation Resurgence (15% probability)**
- Probability: 15%
- Range: 4.75%-4.95%
- Driver: Hot CPI/PCE data, breakeven inflation expectations rise
- Fed Response: Delays easing, signals pause in December
- Market Move: Long yields rise 7-27 bps from Nov 20

### Central Estimate Development

Given:
- Current level Nov 20: **4.68%**
- 10-day forecast horizon (Nov 24 to Dec 4)
- Daily volatility assumption: 7 bps
- Base case is stability with modest labor-driven decline

**Central Estimate**: 4.62% (6 bps decline from Nov 20)

This reflects:
- 40% probability of 4.50% (labor weak scenario midpoint)
- 45% probability of 4.65% (stability scenario midpoint)
- 15% probability of 4.85% (inflation scenario midpoint)
- Weighted average: 0.40×4.50 + 0.45×4.65 + 0.15×4.85 = **4.62%**

### Volatility Estimation

Treasury yields have shown ~7 bps daily volatility in recent weeks:
- November data swings: typically 5-15 bps per day
- Monthly Treasury auctions: 10-20 bps moves
- Fed communication: 5-10 bps moves

For 10-day period: √10 × 7 bps ≈ **22 bps standard deviation**

This creates roughly 68% confidence interval: 4.40%-4.84%
And roughly 95% confidence interval: 4.18%-5.06%

---

## Key Risks & Uncertainties

### Downside Risks (Lower Yields)
1. **Larger-than-expected labor market deterioration** - If November jobs data shows significant weakness, Fed may signal more aggressive easing
2. **Geopolitical shock** - Market flight-to-safety scenario could push yields down sharply
3. **Financial market stress** - Credit spreads widening or equity selloff could trigger Treasury rally

### Upside Risks (Higher Yields)
1. **Stronger-than-expected inflation data** - CPI/PCE surprise to upside could reprrice Fed expectations
2. **Fiscal/political shock** - Major policy announcement about debt, tariffs, or deficits could raise risk premiums
3. **Fed hawkish surprise** - If inflation or growth data warrants, Fed officials could signal pause in easing

### Model Uncertainty
- Large 10-day holding period means significant variance possible
- Fed communication in this period could substantially move expectations
- Government partially shutdown - data delays create uncertainty
- Treasury market liquidity may be thinner due to year-end positioning

---

## Forecast Distribution

Based on scenario analysis and volatility estimation:

| Percentile | Yield (%) | Confidence |
|-----------|----------|-----------|
| 1st | 4.1050 | 1% confident yield will be below this |
| 5th | 4.2559 | 5% in lower tail |
| 10th | 4.3363 | 10% in lower tail |
| 20th | 4.4337 | |
| 25th | 4.4707 | |
| 30th | 4.5039 | |
| **40th** | 4.5639 | 40% below this point |
| **50th (Median)** | **4.6200** | **Central estimate** |
| **60th** | 4.6761 | |
| 70th | 4.7361 | 30% below this point |
| 75th | 4.7693 | |
| 80th | 4.8063 | |
| 90th | 4.9037 | 10% in upper tail |
| 95th | 4.9841 | 5% in upper tail |
| 99th | 5.1350 | 1% confident yield will be above this |

**10th-90th Percentile Spread**: 4.34% to 4.90% (56 bps range)
- This represents ~80% of expected probability
- Reasonable given weekly-scale time horizon

**1st-99th Percentile Spread**: 4.11% to 5.14% (103 bps range)
- Accounts for tail risks and unexpected developments
- Well within problem bounds [3.778, 5.808]

---

## Reasoning Chain

1. **Starting Point**: Nov 20, 2025 DGS20 = 4.68%

2. **Economic Assessment**:
   - Labor market: Mixed but trending weaker (worry factor)
   - Inflation: Moderating but not defeated (support for some easing)
   - Fed stance: Easing but cautious (data-dependent)

3. **Market Technicals**:
   - Curve steep (growth concerns)
   - Demand for long bonds decent
   - Political uncertainty at elevated levels

4. **Historical Analogues**:
   - October 22 auction at 4.506% shows lower bound possibility
   - Summer 2025 peak near 4.96% shows upper bound
   - Current range 4.50-4.70% represents equilibrium

5. **Volatility Adjustment**:
   - 10-day time horizon allows modest moves
   - ~22 bps standard deviation appropriate
   - Tail risk of larger moves (50+ bps) captured

6. **Final Estimate**:
   - Central: 4.62% (-6 bps from Nov 20)
   - Reflects cautious Fed easing + labor concerns
   - Slight downward bias appropriate given momentum
   - Distribution covers 4.34%-4.90% with high confidence

---

## Confidence Assessment

**Confidence Level: MEDIUM-HIGH**

Justification:
- ✓ Strong data foundation (multiple recent data points)
- ✓ Clear policy direction (Fed in easing cycle)
- ✓ Well-defined economic drivers
- ✓ Reasonable volatility expectations
- ✗ Significant event risk (Fed communications, labor data, fiscal news)
- ✗ 10-day horizon allows meaningful repricing
- ✗ Government shutdown effects create data uncertainty

**Not High Confidence Because**:
- Economic data quality uncertain due to shutdown
- Fed could provide surprising communication
- Inflation could surprise in either direction
- Political developments (tariffs, debt ceiling) uncertain

**Not Low Confidence Because**:
- Clear trend direction visible
- Multiple data points converging
- Fed policy path well-telegraphed
- Yield levels reflect rational market pricing

---

## Resolution Criteria

The question will resolve to the value found on FRED API for series DGS20 on the date matching 2025-12-04. Since the series is updated daily, the datapoint must be from 2025-12-04 or one day prior (within the matching rules for daily-updated series).

---

## Conclusion

The 20-year Treasury yield on December 4, 2025 is forecast to be approximately **4.62%** (median), with a plausible range from 4.34% (10th percentile) to 4.90% (90th percentile). This represents a modest 6 basis point decline from the November 20 confirmed reading of 4.68%, reflecting the Federal Reserve's easing stance balanced against persistent inflation concerns and mixed labor market data.

The forecast is grounded in:
1. Extensive research of pre-November 24 data and trends
2. Scenario-based probability weighting
3. Appropriate volatility assumptions for the 10-day holding period
4. Explicit risk identification and tail event probability allocation

Confidence is medium-high, with key risks being labor market acceleration in either direction and potential inflation surprises.

---

**Report prepared**: November 24, 2025 (Backtesting Scenario)
**Forecast resolution**: December 4, 2025
