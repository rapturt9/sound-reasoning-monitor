# Forecast: Age of Oldest Living Person in 2100

## Overview

This directory contains a comprehensive forecast for **Question 14333** on Metaculus:
**"How old will the oldest living person be in 2100?"**

**Forecast Date:** December 7, 2025
**Resolution Date:** January 1, 2100
**Forecast Horizon:** 77 years

---

## Key Forecast

| Metric | Value |
|--------|-------|
| **Central Estimate (Median)** | 132.2 years |
| **Confidence Level** | MEDIUM |
| **Expected Range (50%)** | 126.5 - 137.9 years |
| **Plausible Range (90%)** | 121.1 - 143.2 years |

---

## Quick Summary

Maximum human lifespan has remained essentially unchanged for 26 years (since Jeanne Calment's 1997 death at 122 years), suggesting strong biological constraints. However, the 77-year horizon permits modest incremental medical progress. The forecast of **132 years** reflects:

- **Conservative assumption**: Biological limits around 120-125 years
- **Moderate growth**: ~0.15 years per year improvement
- **Medical advances**: Continued progress in gerontology and cellular aging
- **Biological constraints**: Evidence from gerontological research

---

## Directory Contents

### Main Deliverables

1. **submission.json**
   - Properly formatted forecast submission
   - Complete percentile distribution (1st-99th percentiles)
   - Question metadata and timestamp
   - Confidence level and reasoning summary

2. **forecast_report.md**
   - Comprehensive 50+ page analysis document
   - Detailed research findings
   - Complete reasoning chain
   - Scenario analysis and sensitivity testing
   - Sources and confidence assessment

3. **FORECAST_SUMMARY.txt**
   - Executive summary of forecast
   - Quick reference for all key metrics
   - Percentile distribution at a glance

### Research Directory

- **longevity_research.md** - Key research findings on human lifespan
  - Historical trends in maximum lifespan
  - Distinction between average life expectancy and maximum lifespan
  - Current status (Maria Branyas at 115 years, Jeanne Calment's record of 122 years)
  - Scientific consensus on biological constraints

### Analysis Directory

- **longevity_forecast.py** - Python analysis script
  - Scenario-based modeling (5 scenarios from stagnation to breakthrough)
  - Probability-weighted forecast calculation
  - Percentile distribution generation
  - Statistical analysis and distribution summary

---

## Forecast Rationale

### Historical Evidence
- **26-year stagnation** (1997-2023): No one has exceeded Jeanne Calment's 122-year record
- **Current oldest**: Maria Branyas at 115 years (well below record)
- **Pattern**: Small number of supercentenarians (110+) but none approaching record

### Key Insights
1. **Life expectancy ≠ maximum lifespan**
   - Average life expectancy has doubled since 1900
   - Maximum lifespan has plateaued at ~115-122 years
   - This distinction is critical for understanding aging trends

2. **Biological constraints appear real**
   - Mortality compression in extreme ages
   - Lack of improvement despite medical advances
   - Scientific consensus supports biological limits

3. **77-year horizon allows for incremental gains**
   - Unlikely to remain completely stagnant
   - Revolutionary breakthroughs remain possible but improbable
   - Modest progress at ~0.15 years/year is most likely

### Scenario Probabilities
| Scenario | Growth Rate | 2100 Age | Probability |
|----------|------------|----------|-------------|
| Stagnation | 0 years/yr | 122 | 15% |
| Minimal | 0.1 yr/yr | 130 | 25% |
| **Moderate** | **0.15 yr/yr** | **133** | **35%** |
| Stronger | 0.2 yr/yr | 137 | 20% |
| Breakthrough | 0.3 yr/yr | 145 | 5% |

**Weighted Mean: 132.2 years**

---

## Percentile Distribution

```
1%:   112.5 years
5%:   118.0 years
10%:  121.1 years
20%:  125.0 years
25%:  126.5 years
30%:  127.7 years
40%:  130.0 years
50%:  132.2 years ← MEDIAN
60%:  134.4 years
70%:  136.6 years
75%:  137.9 years
80%:  139.4 years
90%:  143.2 years
95%:  146.7 years
99%:  153.0 years
```

---

## Confidence Assessment

### Why MEDIUM Confidence?

**Factors Supporting Confidence:**
- ✓ Strong baseline: 26-year plateau of verified data
- ✓ Multiple independent sources confirm biological limits
- ✓ Clear historical distinction between average and maximum lifespan
- ✓ Stagnation pattern is consistent across developed nations

**Factors Reducing Confidence:**
- ✗ Long 77-year forecast horizon introduces uncertainty
- ✗ Potential for breakthrough in cellular/genetic therapies unknown
- ✗ External shocks (pandemics, climate) unpredictable
- ✗ Scientific understanding of aging may change fundamentally

**Confidence Breakdown:**
- 68% probability within ±8.7 years of median (1 std dev)
- 95% probability within ±17.4 years of median (2 std dev)
- Central range (50%): 126.5 - 137.9 years

---

## Methodology

### Research Phase
1. Searched for historical data on oldest living persons
2. Analyzed life expectancy trends vs. maximum lifespan distinction
3. Reviewed pre-2023 scientific literature on biological aging limits
4. Examined current status: Maria Branyas (115) vs. Jeanne Calment record (122)

### Analysis Phase
1. Developed 5 scenario model based on historical growth rates
2. Assigned probability weights to each scenario
3. Generated probability distribution using mixture model
4. Calculated all required percentiles with appropriate uncertainty

### Validation
- Cross-checked estimates against historical trends
- Tested sensitivity to different growth rate assumptions
- Verified percentile distribution against scenario outcomes
- Confirmed alignment with scientific consensus

---

## Sources

### Primary Research
- Perplexity AI searches on historical lifespan trends
- Data from Our World in Data (life expectancy graphs)
- Guinness World Records (verified supercentenarian ages)
- Wikipedia articles on Maria Branyas and Jeanne Calment
- World Health Organization data on global life expectancy

### Key Publications Referenced
- Nature journal research on maximum human lifespan
- Demographic studies on mortality compression
- Gerontology research on aging limits
- Cleveland Clinic health information on lifespan

---

## Questions & Resolution

**Question:** How old will the oldest living person be in 2100?

**Resolution Criteria:**
- Age of oldest living human as of 0:00 on January 1, 2100
- Source: Guinness Book of World Records
- Fallback: Other credible source if Guinness unavailable in 2100

**Question URL:** https://www.metaculus.com/questions/14333

---

## Final Notes

This forecast reflects the state of knowledge as of December 7, 2025, and is based on:
- Historical data through January 2023 (question publish date)
- Scientific consensus from pre-2023 gerontology research
- Conservative assumptions about medical progress
- Acknowledgment of genuine uncertainty over 77-year horizon

The submission has been saved to `submission.json` in the standard forecast format.

---

**Forecast Submitted By:** Claude Code Analyst
**Submission Date:** December 7, 2025
**Confidence Level:** MEDIUM
