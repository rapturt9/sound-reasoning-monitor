# Metaculus Forecaster Comparison Analysis

Head-to-head comparison of forecaster performance on **minibench-2025-09-29** tournament.

## Forecasters Analyzed

- **delpy** (User ID: 274240)
- **metac-o4-mini-high+asknews** (User ID: 269789)
- **metac-o4-mini+asknews** (User ID: 269790)

## Files

### Script
- `compare_metaculus_forecasters.py` - Main analysis script

### Results (in `results/` folder)
- `comparison.csv` - Full dataset with all 35 questions and scores
- `top_wins_delpy.csv` - Top 5 questions where delpy beat both bots
- `top_losses_delpy.csv` - Top 5 questions where delpy lost to bots
- `comparison_analysis.png` - Visualization with 4 charts

## Key Findings

**Tournament**: minibench-2025-09-29
**Questions analyzed**: 35 (where all 3 forecasters competed)

### Performance Summary

**Average Scores:**
- metac-o4-mini+asknews: **4.16** (Winner)
- delpy: **3.23**
- metac-o4-mini-high+asknews: **1.82**

**Win Rates:**
- metac-o4-mini+asknews: 37.1% (13 questions)
- delpy: 34.3% (12 questions)
- metac-o4-mini-high+asknews: 28.6% (10 questions)

### Delpy's Strengths
1. **Community meta-predictions** (+76.9 points best win)
2. **Treasury rates** (6-Month T-Bill, SOFR rates)
3. **Fed operations** (Overnight Reverse Repos)

### Delpy's Weaknesses
1. **Community meta-predictions** (-62.3 points worst loss - inconsistent)
2. **Emerging markets** (High Yield EM Index)

## Usage

Run the analysis:
```bash
python metaculus_post/compare_metaculus_forecasters.py
```

With custom output directory:
```bash
python metaculus_post/compare_metaculus_forecasters.py --output custom/path
```

## Requirements

- Python 3.8+
- pandas
- matplotlib
- requests
- METACULUS_TOKEN environment variable (optional, reduces rate limiting)
