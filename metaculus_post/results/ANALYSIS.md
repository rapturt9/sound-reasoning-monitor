# Metaculus Forecaster Comparison Analysis

**Tournament**: minibench-2025-09-29
**Questions Analyzed**: 35 (shared across all 3 forecasters)
**Score Type**: Peer scores from `score_scatter_plot` API

## Executive Summary

On the 35 questions where all three forecasters competed:
- **Winner**: o4-mini with average peer score of 4.16
- **Runner-up**: Second place with 3.23
- **Third place**: 1.82

## Forecaster Profiles

### finetuned o4-mini (delpy)
- **Average Score**: 3.23
- **Median Score**: 3.80
- **Std Dev**: 15.54
- **Win Rate**: 34.3%
- **Best Score**: 25.83
- **Worst Score**: -56.24

### o4-mini-high
- **Average Score**: 1.82
- **Median Score**: 1.43
- **Std Dev**: 20.99
- **Win Rate**: 28.6%
- **Best Score**: 33.81
- **Worst Score**: -63.79

### o4-mini
- **Average Score**: 4.16
- **Median Score**: 3.65
- **Std Dev**: 18.10
- **Win Rate**: 37.1%
- **Best Score**: 50.92
- **Worst Score**: -59.58

## Question Distribution

### By Question Type

- **binary**: 26 questions (74.3%)
- **numeric**: 9 questions (25.7%)

### By Resolution

- **no**: 16 questions (45.7%)
- **yes**: 10 questions (28.6%)
- **3.7**: 1 questions (2.9%)
- **3.516**: 1 questions (2.9%)
- **4.61**: 1 questions (2.9%)
- **12.18**: 1 questions (2.9%)
- **5.17**: 1 questions (2.9%)
- **5.77**: 1 questions (2.9%)
- **3.66**: 1 questions (2.9%)
- **22562.54**: 1 questions (2.9%)
- **3.54**: 1 questions (2.9%)

## Performance by Question Type

### Binary Questions (n=26)

- **finetuned o4-mini**: -0.70 avg
- **o4-mini-high**: -0.11 avg
- **o4-mini**: 2.40 avg

### Numeric Questions (n=9)

- **finetuned o4-mini**: 14.59 avg
- **o4-mini-high**: 7.37 avg
- **o4-mini**: 9.25 avg

## Top Performance Highlights

### Top 5 Questions Where Finetuned O4-Mini Beat Competitors

**+76.9 point margin**
- Question: [Will the community prediction be higher than 40.00% on 2025-10-16 for the Metaculus question "Will I...](https://www.metaculus.com/questions/40163/)
- Type: binary
- Scores: Finetuned=17.8, High=-59.1, Mini=-59.6

**+22.8 point margin**
- Question: [What will be the value of "6-Month Treasury Bill Secondary Market Rate, Discount Basis" on 2025-10-1...](https://www.metaculus.com/questions/40124/)
- Type: numeric
- Scores: Finetuned=25.8, High=-1.2, Mini=3.0

**+21.5 point margin**
- Question: [Will the community prediction be higher than 16.00% on 2025-10-17 for the Metaculus question "Will t...](https://www.metaculus.com/questions/40165/)
- Type: binary
- Scores: Finetuned=8.7, High=-23.6, Mini=-12.8

**+18.2 point margin**
- Question: [What will be the value of "Overnight Reverse Repurchase Agreements: Treasury Securities Sold by the ...](https://www.metaculus.com/questions/40114/)
- Type: numeric
- Scores: Finetuned=14.6, High=-3.7, Mini=-3.7

**+17.3 point margin**
- Question: [What will be the value of "ICE BofA Single-A US Corporate Index Effective Yield" on 2025-10-15?...](https://www.metaculus.com/questions/40122/)
- Type: numeric
- Scores: Finetuned=9.3, High=-18.9, Mini=-8.0

### Top 5 Questions Where Finetuned O4-Mini Lost to Competitors

**-62.3 point margin**
- Question: [Will the community prediction be higher than 5.70% on 2025-10-18 for the Metaculus question "In 2025...](https://www.metaculus.com/questions/40169/)
- Type: binary
- Scores: Finetuned=-36.8, High=25.5, Mini=25.5

**-43.3 point margin**
- Question: [Will the community prediction be higher than 5.00% on 2025-10-18 for the Metaculus question "Will th...](https://www.metaculus.com/questions/40167/)
- Type: binary
- Scores: Finetuned=-13.1, High=30.2, Mini=25.3

**-36.1 point margin**
- Question: [Will the community prediction be higher than 35.00% on 2025-10-09 for the Metaculus question "Will t...](https://www.metaculus.com/questions/40170/)
- Type: binary
- Scores: Finetuned=-2.3, High=33.8, Mini=33.8

**-30.1 point margin**
- Question: [What will be the value of "ICE BofA High Yield Emerging Markets Corporate Plus Index Option-Adjusted...](https://www.metaculus.com/questions/40118/)
- Type: numeric
- Scores: Finetuned=20.8, High=31.8, Mini=50.9

**-28.1 point margin**
- Question: [Will the community prediction be higher than 55.00% on 2025-10-15 for the Metaculus question "Will A...](https://www.metaculus.com/questions/40162/)
- Type: binary
- Scores: Finetuned=-56.2, High=-63.8, Mini=-28.2

## Visualizations

1. **Average Scores**: `1_average_scores.png`
2. **Score Distribution**: `2_score_distribution.png`
3. **Win Counts**: `3_win_counts.png`
4. **Performance Gap**: `4_performance_gap.png`
5. **Question Types**: `5_question_types.png`
6. **Scores by Type**: `6_scores_by_type.png`
