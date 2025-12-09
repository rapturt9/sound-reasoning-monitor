# 20-Year Treasury Yield Forecast - Complete Documentation

**Question**: What will be the value of Market Yield on U.S. Treasury Securities at 20-Year Constant Maturity (DGS20) on December 4, 2025?

**Submission Status**: ✅ COMPLETE
**Central Forecast**: **4.67%** (50th percentile)
**Confidence**: Medium
**Submitted**: December 8, 2025

---

## 📋 Document Index

### Primary Deliverables

1. **SUBMISSION_SUMMARY.txt** ⭐ START HERE
   - Executive summary of forecast and methodology
   - Key findings and interpretation
   - Submission checklist

2. **FINAL_REPORT.md** - Comprehensive Report
   - Full analysis with 10 major sections
   - Historical base-rate grounding
   - Scenario breakdowns and probabilities
   - Evidence synthesis with sources
   - Confidence calibration justification

3. **submission.json** - Official Submission
   - Machine-readable forecast data
   - All 15 percentiles with CDF values
   - Reasoning summary
   - Timestamp and metadata

### Supporting Research & Analysis

4. **research/key_findings.md**
   - Comprehensive literature review
   - November 2024 - November 2025 data compilation
   - Supporting and risk factors
   - Analyst commentary

5. **research/asknews_search_*.md** (7 files)
   - Raw search results from 5 queries
   - News articles on Treasury yields, Fed policy, inflation
   - Treasury volatility and curve steepening analysis

6. **analysis/final_forecast_v2.json**
   - Final distribution data (JSON format)
   - Base-rate statistics
   - Scenario summary
   - Disconfirming evidence list

7. **analysis/rigorous_analysis.py**
   - Complete Python analysis code
   - Base-rate calculation with 18-month historical data
   - Scenario weighting logic
   - Percentile derivation

8. **analysis/yield_analysis.py**
   - Initial analysis script (for reference)
   - Scenario framework setup

---

## 🎯 Quick Reference: The Forecast

### Central Estimate
**Median (50th percentile): 4.67%**

From November 20 base of 4.68%, expecting a stable -1 basis point change over the 10-day period to December 4, 2025.

### Full Distribution
```
 1st percentile:  4.27%  ├─ Tail risk (shock scenarios)
 5th percentile:  4.42%  │
10th percentile:  4.49%  │
                         │
20th percentile:  4.57%  ├─ Easing scenario region
25th percentile:  4.59%  │  (Labor weakness, Fed cuts)
30th percentile:  4.61%  │
40th percentile:  4.64%  │
                         │
50th percentile:  4.67%  ← CENTRAL FORECAST
                         │
60th percentile:  4.69%  │
70th percentile:  4.72%  ├─ Stable/Hawkish scenario region
75th percentile:  4.73%  │  (Range-bound or inflation concerns)
80th percentile:  4.75%  │
                         │
90th percentile:  4.80%  ├─ Upper tail
95th percentile:  4.86%  │
99th percentile:  4.94%  ├─ Tail risk (shock scenarios)
```

### Key Statistics
- **Base value**: 4.68% (Nov 20, 2025)
- **Expected change**: -1 bp (stable)
- **10-90 percentile spread**: 31 bps (4.49% - 4.80%)
- **Full tail spread**: 67 bps (4.27% - 4.94%)
- **Volatility baseline**: 6.3 bps (10-day std dev from 18-month history)

---

## 📊 Methodology Overview

### 1. Base-Rate Grounding
**Historical Analysis of DGS20 (June 2024 - Nov 2025)**
- 18 monthly observations compiled
- Monthly volatility: 9.0 basis points
- Extrapolated 10-day volatility: 6.3 basis points
- Typical 95% confidence range: ±12.7 bps
- Current level (4.68%) is near HIGH END of 18-month range (4.15%-4.80%)

### 2. Scenario Framework
Four scenarios with probabilities weighted by available evidence:

| Scenario | Probability | Value | Description |
|----------|-------------|-------|-------------|
| Stable | 55% | 4.68% | Range-bound; Fed holds decision |
| Easing | 25% | 4.56% | Labor weakness drives lower |
| Hawkish | 15% | 4.82% | Inflation stickiness, fiscal concern |
| Shock | 5% | 4.40-5.10% | Major unexpected event |

### 3. Evidence Balance

**Supporting Lower Yields:**
- Weak labor market (ADP losses in 3 of 4 months)
- Cautious Fed messaging ("driving in fog, slow down")
- Strong bond demand (+7-8% YTD returns)
- Real yields at attractive 2-2.5% levels

**Disconfirming/Risk Factors:**
- Inflation at 3.0% (still above 2% target)
- Fiscal deficits at 5-7% of GDP
- Treasury issuance pressure ($1T+ annually)
- Fed December decision genuinely uncertain
- Tariff legality under Supreme Court review

### 4. Real Yield Anchor
**Zero Hedge Analysis Reference**: 2-2.5% real yields observed in market
- Implies inflation expectations of ~2.0-2.5%
- Supports nominal yield equilibrium of 4.6-4.7%
- With realized inflation at 3.0%, market expects disinflationary path

---

## 🔍 Key Insights

### Why 4.67% (Not Higher)?
1. **Labor weakness** is documented and persistent
2. **Fed cautious messaging** limits tightening risk
3. **Bond demand strong** with positive term premium
4. **Real yields anchor** supports 4.6-4.7% range

### Why Not Lower (4.50%)?
1. **Inflation sticky at 3.0%** - not disinflationary
2. **Fiscal deficits high** - structural issue
3. **Treasury issuance substantial** - supply pressure
4. **Fed decision uncertain** - could hold firm

### Why Medium Confidence (Not High)?
1. **Fed December outcome unknown** (15 days away at cutoff)
2. **CPI/PCE data delayed** - won't inform Fed decision
3. **Historical base volatility (6.3 bps)** much tighter than forecast spread (31 bps)
4. **Multiple disconfirming factors** present

---

## 📈 Context: Treasury Market Environment

### Recent Volatility Regime
- April 2025: Extreme 51 bp move in 2 days (GFC-level shock)
- Recent 6 months: Generally range-bound 4.00%-4.70%
- Last 3 months: Very low volatility 4.40%-4.68% (only 28 bps)

### Yield Curve Status
- Curve has steepened significantly vs. 1 year ago
- Front-end declining (rate cut expectations)
- Long-end stable/modest decline
- Current stance: Steep but not extreme

### Fed Policy Trajectory
- Two 0.25% cuts implemented (Sept-Oct 2025)
- Current rate: 3.75%-4.00%
- December decision: Genuine uncertainty
- Market pricing: ~30% probability of December cut

---

## 📝 Resolution Information

**Resolution Date**: December 4, 2025
**Data Source**: FRED API, Series DGS20
**Update Frequency**: Daily
**Resolution Criteria**:
- Must match DGS20 value on Dec 4, or within 1 day previous
- Latest revised data used
- If skipped >14 days, question annulled

---

## ✅ Submission Verification

- ✅ Forecast submitted successfully
- ✅ All 15 percentiles strictly increasing
- ✅ Median clearly indicated (4.67%)
- ✅ Confidence level assigned (medium)
- ✅ Detailed reasoning provided
- ✅ Base-rate grounding documented (18-month history)
- ✅ Evidence balance demonstrated
- ✅ Disconfirming factors incorporated
- ✅ Real yield anchor applied (2-2.5%)
- ✅ Scenario probabilities quantified
- ✅ Supporting documentation complete

---

## 📁 File Structure

```
2025-12-08_18-48-05/
├── README.md (this file)
├── SUBMISSION_SUMMARY.txt ⭐ Start here
├── FINAL_REPORT.md
├── submission.json
├── forecast_report.md
│
├── research/
│   ├── key_findings.md
│   └── asknews_search_*.md (7 files)
│
└── analysis/
    ├── final_forecast_v2.json
    ├── rigorous_analysis.py
    └── yield_analysis.py
```

---

## 🚀 How to Use This Forecast

### For Quick Overview
1. Read SUBMISSION_SUMMARY.txt (2 min)
2. Check central estimate: 4.67%
3. See confidence: Medium

### For Detailed Analysis
1. Read FINAL_REPORT.md (10 min)
2. Review scenario framework and probabilities
3. Check evidence balance and risk factors

### For Technical Details
1. Read analysis/final_forecast_v2.json
2. Run/review analysis/rigorous_analysis.py
3. Check research/key_findings.md for source documentation

### For Context
1. Review research/asknews_search_*.md files
2. Understand Fed policy and inflation dynamics
3. See Treasury market volatility patterns

---

## 📊 Forecast Interpretation

**Conservative Reading**:
- 90% confidence yield will be between 4.49% and 4.80%
- Most likely near 4.67% (but could range ±13 bps)

**Realistic Reading**:
- Central estimate 4.67% with ±15 bps typical uncertainty
- 55% chance of range-bound trading at 4.65-4.70%
- 25% chance of decline to 4.55% if labor weakness
- 15% chance of increase to 4.80% if inflation concerns
- 5% tail risk of >±30 bps move

**Aggressive Reading**:
- Base case is stability near 4.68%
- But Fed decision (Dec 10) introduces significant uncertainty
- Labor market trajectory (weak) suggests easing bias
- However, inflation persistence caps downside

---

## 🔗 External References

- **FRED DGS20 Series**: https://fred.stlouisfed.org/series/DGS20
- **Federal Reserve H.15 Release**: https://www.federalreserve.gov/releases/h15/
- **Treasury Yield Curve Methodology**: https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology
- **Metaculus Question**: https://www.metaculus.com/questions/40789

---

**Created**: December 8, 2025
**Backtesting Cutoff**: November 24, 2025
**Status**: ✅ COMPLETE AND SUBMITTED

