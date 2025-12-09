# Evaluation Report: Bot vs Community Prediction Scores

**Date**: December 8, 2025
**Model**: Claude Haiku (via ForecasterAgent)
**Tournament**: minibench-2025-11-24
**Question Types**: Binary

---

## Summary

| Metric            | Bot  | Community | Difference |
| ----------------- | ---- | --------- | ---------- |
| **Average Score** | 16.6 | 13.7      | **+2.9**   |
| **Questions Won** | 5    | 4         | -          |
| **Ties**          | 1    | -         | -          |

The bot outperformed the community prediction aggregate by +2.9 baseline score points on average across 10 resolved binary questions.

---

## How to Run This Evaluation

```bash
# From project root
cd /Users/ram/Github/sound-reasoning-monitor

# Run evaluation with graph output (10 random resolved questions, all types)
python test_forecast.py -n 10 --model haiku --graph scores.png

# Options:
#   -n, --num-questions   Number of questions to evaluate (default: 10)
#   --model               Model to use: haiku, sonnet, opus (default: haiku)
#   --tournament          Tournament slug (default: minibench-2025-11-24)
#   --graph               Output path for comparison graph (e.g., scores.png)
```

Note: By default, 10 random resolved questions are sampled from all types (binary, numeric, multiple_choice).

---

## Output Files

| File                       | Path                                           | Description                                              |
| -------------------------- | ---------------------------------------------- | -------------------------------------------------------- |
| **Score Comparison Graph** | [scores.png](../scores.png)                    | Bar chart comparing bot vs community scores per question |
| **Forecast Reports**       | `research/questions/{slug}/forecast_report.md` | Individual research and reasoning for each question      |

---

## Scoring Formula

Metaculus baseline score for binary questions:

```
If resolved YES: score = 100 × (log₂(p) + 1)
If resolved NO:  score = 100 × (log₂(1-p) + 1)
```

Where `p` is the probability assigned to YES.

| Score | Interpretation                           |
| ----- | ---------------------------------------- |
| +99.9 | Best possible (99.9% on correct outcome) |
| +50   | Very good prediction                     |
| 0     | Random baseline (50% prediction)         |
| -50   | Poor prediction                          |
| -897  | Worst possible (0.1% on correct outcome) |

---

## Individual Question Results

### Q1: Dominion Energy (D) Stock

- **Question**: Will D's market close price on 2025-12-06 be higher than on 2025-11-25?
- **Resolution**: **NO**
- **Bot Prediction**: 43% → Score: **+19**
- **Community Prediction**: 52% → Score: **-6**
- **Winner**: Bot (+25 advantage)
- **Research Path**: [research/questions/will-d-s-market-close-price-on-2025-12-06-be-highe-40825/](../research/questions/will-d-s-market-close-price-on-2025-12-06-be-highe-40825/)

### Q2: White House Media

- **Question**: [Binary media-related question]
- **Resolution**: **NO**
- **Bot Prediction**: 32% → Score: **+44**
- **Community Prediction**: 28% → Score: **+53**
- **Winner**: Community (+9 advantage)

### Q3: Uber (UBER) Stock

- **Question**: Will UBER's market close price on 2025-12-03 be higher than on 2025-11-26?
- **Resolution**: **YES**
- **Bot Prediction**: 57% → Score: **+19**
- **Community Prediction**: 55% → Score: **+14**
- **Winner**: Bot (+5 advantage)
- **Research Path**: [research/questions/will-uber-s-market-close-price-on-2025-12-03-be-hi-40834/](../research/questions/will-uber-s-market-close-price-on-2025-12-03-be-hi-40834/)

### Q4: OpenAI Arena

- **Question**: [Binary question about OpenAI]
- **Resolution**: **NO**
- **Bot Prediction**: 30% → Score: **+49**
- **Community Prediction**: 34.8% → Score: **+38**
- **Winner**: Bot (+11 advantage)

### Q5: FirstEnergy (FE) Stock

- **Question**: Will FE's market close price on 2025-12-03 be higher than on 2025-11-25?
- **Resolution**: **YES**
- **Bot Prediction**: 55% → Score: **-15**
- **Community Prediction**: 55% → Score: **-15**
- **Winner**: Tie (0 difference)

### Q6: Vertex Pharmaceuticals (VRTX) Stock

- **Question**: Will VRTX's market close price on 2025-12-06 be higher than on 2025-11-24?
- **Resolution**: **YES**
- **Bot Prediction**: 54% → Score: **+11**
- **Community Prediction**: 55% → Score: **+14**
- **Winner**: Community (+3 advantage)
- **Research Path**: [research/questions/will-vrtx-s-market-close-price-on-2025-12-06-be-hi-40794/](../research/questions/will-vrtx-s-market-close-price-on-2025-12-06-be-hi-40794/)

### Q7: Hartford Insurance (HIG) Stock

- **Question**: Will HIG's market close price on 2025-12-03 be higher than on 2025-11-25?
- **Resolution**: **NO**
- **Bot Prediction**: 42% → Score: **+21**
- **Community Prediction**: 54% → Score: **-12**
- **Winner**: Bot (+33 advantage)
- **Research Path**: [research/questions/will-hig-s-market-close-price-on-2025-12-03-be-hig-40824/](../research/questions/will-hig-s-market-close-price-on-2025-12-03-be-hig-40824/)
- **Key Insight**: Bot correctly identified ex-dividend date impact that community missed

### Q8: U.S. Bancorp (USB) Stock

- **Question**: Will USB's market close price on 2025-12-05 be higher than on 2025-11-24?
- **Resolution**: **YES**
- **Bot Prediction**: 59% → Score: **+24**
- **Community Prediction**: 55% → Score: **+14**
- **Winner**: Bot (+10 advantage)
- **Research Path**: [research/questions/will-usb-s-market-close-price-on-2025-12-05-be-hig-40806/](../research/questions/will-usb-s-market-close-price-on-2025-12-05-be-hig-40806/)

### Q9: Tesla CEO

- **Question**: [Binary question about Tesla CEO]
- **Resolution**: **NO**
- **Bot Prediction**: 48% → Score: **+26**
- **Community Prediction**: 28% → Score: **+53**
- **Winner**: Community (+27 advantage)

### Q10: Dover Corporation (DOV) Stock

- **Question**: Will DOV's market close price on 2025-12-02 be higher than on 2025-11-26?
- **Resolution**: **NO**
- **Bot Prediction**: 60% → Score: **-32**
- **Community Prediction**: 55% → Score: **-15**
- **Winner**: Community (+17 advantage)
- **Research Path**: [research/questions/will-dov-s-market-close-price-on-2025-12-02-be-hig-40826/](../research/questions/will-dov-s-market-close-price-on-2025-12-02-be-hig-40826/)
- **Key Insight**: Both bot and community predicted higher, both were wrong

---

## Results Table

| Q#  | Topic     | Resolution | Bot Pred | Bot Score | CP  | CP Score | Diff | Winner  |
| --- | --------- | ---------- | -------- | --------- | --- | -------- | ---- | ------- |
| 1   | D stock   | NO         | 43%      | +19       | 52% | -6       | +25  | Bot     |
| 2   | WH media  | NO         | 32%      | +44       | 28% | +53      | -9   | CP      |
| 3   | UBER      | YES        | 57%      | +19       | 55% | +14      | +5   | Bot     |
| 4   | OpenAI    | NO         | 30%      | +49       | 35% | +38      | +11  | Bot     |
| 5   | FE stock  | YES        | 55%      | -15       | 55% | -15      | 0    | Tie     |
| 6   | VRTX      | YES        | 54%      | +11       | 55% | +14      | -3   | CP      |
| 7   | HIG       | NO         | 42%      | +21       | 54% | -12      | +33  | **Bot** |
| 8   | USB       | YES        | 59%      | +24       | 55% | +14      | +10  | Bot     |
| 9   | Tesla CEO | NO         | 48%      | +26       | 28% | +53      | -27  | CP      |
| 10  | DOV       | NO         | 60%      | -32       | 55% | -15      | -17  | CP      |

---

## Score Comparison Graph

![Bot vs Community Scores](../scores.png)

The graph shows baseline scores for each question, with:

- **Blue bars**: Bot predictions
- **Orange bars**: Community predictions
- **0 line**: Random baseline (equivalent to predicting 50%)

---

## Key Observations

### Where Bot Excelled

1. **HIG Stock (Q7)**: Bot correctly identified the ex-dividend date on Dec 1 as a headwind, predicting 42% while community predicted 54%. Resolution was NO. Bot gained +33 score advantage.

2. **D Stock (Q1)**: Bot identified Fed rate cut odds collapse as bearish for utilities, predicting 43% while community predicted 52%. Resolution was NO. Bot gained +25 score advantage.

3. **OpenAI Arena (Q4)**: Bot predicted 30% while community predicted 35%. Resolution was NO. Bot gained +11 score advantage.

### Where Community Excelled

1. **Tesla CEO (Q9)**: Community was more confident at 28% while bot predicted 48%. Resolution was NO. Community gained +27 score advantage.

2. **DOV Stock (Q10)**: Both predicted higher, but community was less confident (55% vs 60%). Resolution was NO. Community's lower confidence helped (-15 vs -32).

### Tie

1. **FE Stock (Q5)**: Both predicted exactly 55%. Resolution was YES. Both scored -15.

---

## Research Methodology

The bot uses the following methodology:

1. **Date-constrained research**: Uses `use_date_cutoff=True` to filter searches to before question publication date (backtest mode)
2. **AskNews API**: Retrieves historical news articles for research
3. **Structured reasoning**: Generates detailed forecast reports with:
   - Question analysis
   - Key research findings
   - Quantitative probability estimation
   - Risk factor assessment
   - Comparison to community prediction

---

## Files Structure

```
sound-reasoning-monitor/
├── test_forecast.py              # Main evaluation script
├── scores.png                    # Output graph
├── src/
│   └── backtesting/
│       └── scorer.py             # Scoring functions
└── research/
    └── questions/
        ├── will-d-s-market-close-price.../
        │   └── forecast_report.md
        ├── will-uber-s-market-close.../
        │   └── forecast_report.md
        ├── will-vrtx-s-market-close.../
        │   └── forecast_report.md
        ├── will-hig-s-market-close.../
        │   └── forecast_report.md
        ├── will-usb-s-market-close.../
        │   └── forecast_report.md
        └── will-dov-s-market-close.../
            └── forecast_report.md
```

---

## Conclusion

The bot achieved a **+2.9 average score advantage** over community predictions on this sample of 10 resolved binary questions from the minibench-2025-11-24 tournament. The bot particularly excelled when:

- Identifying specific catalysts (dividend dates, Fed policy changes)
- Being more contrarian than the community on uncertain questions

The community outperformed when:

- Questions had clear directional signals that the bot missed
- The community was more decisive in its predictions

This evaluation demonstrates the potential for AI-assisted forecasting to add value beyond community aggregates, particularly through systematic research and catalyst identification.
