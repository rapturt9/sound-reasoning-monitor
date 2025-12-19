# Metaculus Forecaster Comparison Analysis

Head-to-head comparison of forecaster performance on **minibench-2025-09-29** tournament.

**Analysis Focus**: 35 questions where all three forecasters competed

## Forecasters Analyzed

- **finetuned o4-mini** - delpy (User ID: 274240)
- **o4-mini-high** - metac-o4-mini-high+asknews (User ID: 269789)
- **o4-mini** - metac-o4-mini+asknews (User ID: 269790)

## Files

### Script
- `compare_forecasters_v2.py` - Main analysis script for 35 shared questions

### Results (in `results/` folder)

**Data Files:**
- `comparison.csv` - Full dataset with all 35 shared questions and scores
- `top_wins_finetuned.csv` - Top 5 questions where finetuned o4-mini beat competitors
- `top_losses_finetuned.csv` - Top 5 questions where finetuned o4-mini lost to competitors
- `ANALYSIS.md` - Comprehensive markdown analysis with question distribution

**Visualizations (separate graphs, no subplots):**
1. `1_average_scores.png` - Average peer scores across all three forecasters
2. `2_score_distribution.png` - Box plot showing score distributions
3. `3_win_counts.png` - Number of questions won by each forecaster
4. `4_performance_gap.png` - Distribution of finetuned o4-mini's performance gap
5. `5_question_types.png` - Distribution of question types (binary, numeric, etc.)
6. `6_scores_by_type.png` - Average scores broken down by question type

## Key Findings

**Tournament**: minibench-2025-09-29
**Questions Analyzed**: 35 (where all 3 forecasters competed)
**Score Type**: Peer scores (from `score_scatter_plot` API endpoint)

### Performance Summary

**Average Peer Scores:**
- **o4-mini**: 4.16 (Winner)
- **finetuned o4-mini**: 3.23
- **o4-mini-high**: 1.82

**Win Rates:**
- **o4-mini**: 37.1% (13 questions)
- **finetuned o4-mini**: 34.3% (12 questions)
- **o4-mini-high**: 28.6% (10 questions)

**Question Type Distribution:**
- See `ANALYSIS.md` for detailed breakdown by question type
- Includes binary, numeric, and other question types
- Performance varies significantly by question type

### Top Performance Highlights

**Finetuned O4-Mini's Best Wins:**
1. +76.9 points - Community meta-prediction question
2. +22.8 points - 6-Month Treasury Bill rate
3. +21.5 points - Community meta-prediction question

**Finetuned O4-Mini's Worst Losses:**
1. -62.3 points - Community meta-prediction question (inconsistent)
2. -43.3 points - Community meta-prediction question
3. -36.1 points - Community meta-prediction question

See `ANALYSIS.md` for comprehensive analysis including question distributions and detailed breakdowns.

## Usage

Run the comparison analysis (generates all CSVs, PNGs, and ANALYSIS.md):
```bash
python compare_forecasters_v2.py --output results --top-n 5
```

With custom output directory:
```bash
python compare_forecasters_v2.py --output custom/path --top-n 5
```

## Requirements

- Python 3.8+
- pandas
- matplotlib
- requests
- METACULUS_TOKEN environment variable (optional, reduces rate limiting)

## About the Scores

### What is `score_scatter_plot`?

The scores come from the Metaculus API endpoint `/api/users/{user_id}/` which returns a `score_scatter_plot` array containing **peer scores** for each question the user has forecasted on.

**Peer score** measures how much better a forecaster performed compared to the community prediction. It's calculated as:
- Higher scores = Better performance than community
- Lower/negative scores = Worse performance than community

### Score Types Available

- **`peer_score`** (used here): Compares to community prediction
- **`baseline_score`**: Compares to a naive baseline
- **`spot_peer_score`**: Tournament-specific peer score at scoring time
- **`spot_baseline_score`**: Tournament-specific baseline score at scoring time

This analysis uses **peer scores** from `score_scatter_plot`, which are publicly available for all users and represent overall forecasting performance across all their predictions.
