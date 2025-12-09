# 30-Year Fixed Rate Veterans Affairs Mortgage Index Forecast

**Question**: What will be the value of "30-Year Fixed Rate Veterans Affairs Mortgage Index" on 2025-12-03?

**Metaculus URL**: https://www.metaculus.com/questions/40835

**Series ID**: OBMMIVA30YF (Optimal Blue Mortgage Market Index)

---

## Quick Summary

| Metric | Value |
|--------|-------|
| **Forecast Value** | 5.99% |
| **Central Estimate** | 5.99% (50th percentile) |
| **90% Confidence Range** | 5.61% - 6.40% |
| **Last Known Value** | 5.896% (Nov 20, 2025) |
| **Expected Change** | +9-10 basis points |
| **Confidence Level** | Medium |
| **Submission Status** | ✅ Complete |

---

## Documentation

### 📊 Main Reports

1. **[forecast_report.md](./forecast_report.md)** - Comprehensive forecast report
   - Detailed market analysis
   - Research findings
   - Reasoning chain
   - Full percentile distribution
   - ~4,000 words

2. **[COMPLETION_REPORT.md](./COMPLETION_REPORT.md)** - Task completion report
   - Work completed summary
   - Forecast details
   - File inventory
   - Resolution timeline
   - Statistical summary

3. **[SUBMISSION_SUMMARY.md](./SUBMISSION_SUMMARY.md)** - Submission details
   - Forecast parameters
   - Percentile table
   - Reasoning summary
   - Quality metrics

### 📁 Research Files

**Directory**: `research/`

- **mortgage_market_analysis.md** - Comprehensive market analysis with:
  - 30-year mortgage rates data (November 2025)
  - Federal Reserve policy context
  - VA loan market trends
  - Economic conditions assessment
  - Key observations and forecasting considerations

- **asknews_search_*.md** - Raw search results from news queries

### 🔬 Analysis Files

**Directory**: `analysis/`

- **rate_forecast_analysis.py** - Python analysis script containing:
  - Data compilation and organization
  - Scenario modeling (5 scenarios with probabilities)
  - Market trend analysis
  - Percentile distribution calculation
  - Export data for submission
  - Detailed comments and explanations

### 📋 Submission

**Directory**: `2025-12-08_15-06-18/`

- **submission.json** - Official Metaculus submission containing:
  - All 15 required percentiles
  - CDF values (200-point distribution)
  - Reasoning summary
  - Confidence level
  - Question and timestamp metadata

---

## Key Findings

### Market Overview (Late November 2025)
- **General 30-Year Rates**: 6.08% - 6.36% range
- **VA Index Advantage**: 0.3-0.5% discount from general rates
- **Optimal Blue Rates**: ~7.00%
- **Recent Trend**: Volatile with upward pressure

### Forecast Rationale

The forecast of **5.99%** is based on:

1. **Baseline**: 5.896% (November 20, 2025)
2. **Time Window**: Only 10 business days limits shifts
3. **Market Trend**: Slight upward pressure in late November
4. **Fed Policy**: No meeting before December 3
5. **Economic Context**: Mixed employment/inflation signals
6. **Historical Pattern**: VA index typically 0.3-0.5% below general rates

### Probability Distribution

**Full Percentile Range**:
```
1st:  5.40% ─────────────────────────────────────
5th:  5.52% ──────────────────────────────────────
10th: 5.61% ───────────────────────────────────────
25th: 5.78% ────────────────────────────────────────
50th: 5.99% ║ ◄─── CENTRAL ESTIMATE ───►
75th: 6.22% ────────────────────────────────────────
90th: 6.40% ───────────────────────────────────────
95th: 6.50% ──────────────────────────────────────
99th: 6.70% ─────────────────────────────────────
```

**10th-90th Range**: 5.61% to 6.40% (79 basis points)

---

## Methodology

### Research Phase
- 5 targeted news searches
- 48+ articles reviewed
- Multiple financial data sources
- Federal Reserve policy analysis
- Employment and inflation data

### Analysis Phase
- Comparative rate analysis
- VA market dynamics assessment
- Federal Reserve impact evaluation
- Volatility pattern analysis

### Forecasting Phase
- Scenario-based modeling (5 scenarios)
- Probability weighting by likelihood
- Percentile distribution generation
- Uncertainty quantification
- Confidence calibration (Medium)

---

## Data Sources

### Primary Sources
- **NerdWallet**: Zillow mortgage rate data
- **Forbes**: Mortgage advisor rate reports
- **Fortune**: Financial analysis
- **Optimal Blue**: Market index data
- **Federal Reserve**: Policy updates
- **FRED Database**: Historical index values

### Data Quality
- ✅ Multiple independent sources
- ✅ Cross-validated findings
- ✅ Recent and current information
- ✅ Official and reliable outlets

---

## Forecast Confidence

### Confidence Level: MEDIUM

**Supporting Factors**:
- Clear baseline data point (Nov 20)
- Stable VA-to-general rate relationship
- Short forecasting window (10 days)
- Multiple consistent data sources

**Limiting Factors**:
- High daily mortgage rate volatility
- Economic policy uncertainty
- Potential for unexpected data releases
- Limited sample period for validation

---

## Resolution

**Resolution Date**: December 3, 2025

The forecast will be resolved when the FRED database publishes the daily value of OBMMIVA30YF for December 3, 2025.

**Expected Publication**: December 3-4, 2025 (daily update)

**Actual Metaculus Resolution**: Within 1-2 weeks of publication

---

## Files Quick Reference

```
📦 project root
├── README.md                    ◄─── You are here
├── forecast_report.md           ◄─── Main comprehensive report
├── SUBMISSION_SUMMARY.md        ◄─── Submission details
├── COMPLETION_REPORT.md         ◄─── Task completion summary
│
├── 📁 research/
│   ├── mortgage_market_analysis.md
│   └── asknews_search_*.md
│
├── 📁 analysis/
│   └── rate_forecast_analysis.py
│
└── 📁 2025-12-08_15-06-18/
    └── submission.json          ◄─── Official submission
```

---

## Quick Links

- 🎯 **Main Forecast Report**: [forecast_report.md](./forecast_report.md)
- 📊 **Submission Details**: [SUBMISSION_SUMMARY.md](./SUBMISSION_SUMMARY.md)
- ✅ **Completion Report**: [COMPLETION_REPORT.md](./COMPLETION_REPORT.md)
- 🔬 **Analysis Code**: [analysis/rate_forecast_analysis.py](./analysis/rate_forecast_analysis.py)
- 📋 **Official Submission**: [2025-12-08_15-06-18/submission.json](./2025-12-08_15-06-18/submission.json)

---

## Forecast Summary

**The 30-Year Fixed Rate Veterans Affairs Mortgage Index is forecast to be 5.99% on December 3, 2025, with a medium confidence level.**

This represents a modest 9-10 basis point increase from the November 20 baseline of 5.896%, consistent with:
- Late November upward rate pressure
- Stable VA loan market conditions
- Federal Reserve policy expectations
- Short-term market volatility patterns

The 90% confidence interval of 5.61% to 6.40% provides appropriate uncertainty bounds for a volatile mortgage market in a short 10-business-day forecasting window.

---

**Last Updated**: December 8, 2025
**Status**: ✅ Forecast Submitted and Documented
**Confidence**: Medium
**Ready for Resolution**: Yes
