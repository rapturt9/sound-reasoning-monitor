# Finetuning Experiment Resources

## Local Data Files

### Results & Analysis
- 📊 [comparison.csv](metaculus_post/results/comparison.csv) - Full 35-question dataset with scores
- 📊 [top_wins_finetuned.csv](metaculus_post/results/top_wins_finetuned.csv) - Top 5 wins for delpy
- 📊 [top_losses_finetuned.csv](metaculus_post/results/top_losses_finetuned.csv) - Top 5 losses for delpy
- 📄 [ANALYSIS.md](metaculus_post/results/ANALYSIS.md) - Question distribution breakdown

### Bot Code Comparison
- 🤖 [default_metaculus_bot_code.py](metaculus_post/default_metaculus_bot_code.py) - Baseline template bot
- 🤖 [finetuned_metaculus_bot_code.py](metaculus_post/finetuned_metaculus_bot_code.py) - Delpy (Delphi scaffolding)

### Scraped Comments (Full Bot Reasoning)
- 💬 [40114.md](metaculus_post/comments/40114.md) - Fed repos (numeric, WIN)
- 💬 [40118.md](metaculus_post/comments/40118.md) - High yield bonds (numeric)
- 💬 [40122.md](metaculus_post/comments/40122.md) - Corporate yield (numeric, WIN)
- 💬 [40124.md](metaculus_post/comments/40124.md) - Treasury Bill (numeric, WIN)
- 💬 [40162.md](metaculus_post/comments/40162.md) - Alina Habba (binary, LOSS)
- 💬 [40163.md](metaculus_post/comments/40163.md) - Inditex (binary, BIGGEST WIN +77)
- 💬 [40165.md](metaculus_post/comments/40165.md) - Venezuela attack (binary, WIN)
- 💬 [40167.md](metaculus_post/comments/40167.md) - Spanish politics (binary, LOSS)
- 💬 [40169.md](metaculus_post/comments/40169.md) - Tax credits (binary, BIGGEST LOSS -62)
- 💬 [40170.md](metaculus_post/comments/40170.md) - DOJ investigation (binary, LOSS)

### Finetuning Implementation
- 📁 [finetuning/code/](metaculus_post/finetuning/code/) - Training code
- 📄 [finetuning/data/train.jsonl](metaculus_post/finetuning/data/train.jsonl) - 979 training examples
- 📊 [finetuning/png1.png](metaculus_post/finetuning/png1.png) - Grading error rates (stabilized at 0.005)
- 📊 [finetuning/png2.png](metaculus_post/finetuning/png2.png) - Reasoning tokens, duration, grader latency
- 📊 [finetuning/png3.png](metaculus_post/finetuning/png3.png) - OpenAI dashboard (train reward 0.63, valid 0.65)
- 📊 [finetuning/png4.png](metaculus_post/finetuning/png4.png) - Model metadata, token usage (179.4M + 59.4M)
- 📊 [finetuning/unnamed.png](metaculus_post/finetuning/unnamed.png) - Token usage tracking

### Analysis Documents
- 📄 [understanding_finetuning.md](metaculus_post/understanding_finetuning.md) - Comprehensive analysis
- 📄 [README.md](metaculus_post/README.md) - Tournament overview

## Key Quantitative Results

### Overall Performance (35 Questions with Full Overlap)
```
Tournament: minibench-2025-09-29
Link: https://www.metaculus.com/tournament/minibench-2025-09-29/
Note: 35 questions where all 3 bots competed (full overlap)

Average Peer Scores:
- Baseline (o4-mini): 4.16 ⭐
- Finetuned (delpy): 3.23
- High-effort: 1.82

Win Rates:
- Baseline: 37.1% (13/35)
- Finetuned: 34.3% (12/35)
- High-effort: 28.6% (10/35)
```

### Performance by Question Type
```
Numeric Questions (3 total):
- Finetuned win rate: 100% (3/3)
- Average advantage: +16.56 points

Binary Questions (5 in top wins/losses):
- Finetuned win rate: 20% (1/5)
- Average disadvantage: -27.24 points
```

### Top Wins (Finetuned Model)
1. **Q40163** (Inditex EU companies): +77.35 points
2. **Q40124** (Treasury Bill rate): +27.02 points
3. **Q40165** (Venezuela attack): +21.47 points
4. **Q40114** (Fed repos): +18.25 points
5. **Q40122** (Corporate yield): +22.74 points

**Win magnitude:** Average +36.52 points

### Top Losses (Finetuned Model)
1. **Q40169** (Tax credits): -62.30 points
2. **Q40167** (Spanish politics): -38.42 points
3. **Q40170** (DOJ investigation): -36.08 points
4. **Q40162** (Alina Habba): -28.07 points

**Loss magnitude:** Average -37.00 points

### Finetuning Training Stats
```
Dataset: 979 examples
Cost: $1,670 for 1000 examples
Training time: 12h 42m
Tokens: 179.4M prompt + 59.4M completion
Grading: 60% accuracy, 40% reasoning quality
Train reward: 0.63
Validation reward: 0.65
Grading error rate: 0.005 (stable)
```

## Research Papers (With Links)

### Core Forecasting Papers

1. **ForecastBench: A Dynamic Benchmark of AI Forecasting Capabilities**
   - 🔗 [arXiv:2409.19839](https://arxiv.org/abs/2409.19839)
   - 🔗 [Official Site](https://www.forecastbench.org/)
   - Key: Dual leaderboards (baseline vs tournament), GPT-4.5 at 0.101 vs superforecasters 0.081
   - Findings: Scratchpad +2.6% improvement, news retrieval **hurt** performance, crowd forecasts +12.4%

2. **Consistency Checks for Language Model Forecasters**
   - 🔗 [arXiv:2412.18544](https://arxiv.org/abs/2412.18544)
   - 🔗 [GitHub](https://github.com/dpaleka/consistency-forecasting)
   - Key: Arbitrage-based consistency correlates with Brier scores, enables instant evaluation
   - Findings: Consistency ≠ accuracy, but correlated. Useful for debugging reasoning failures.

3. **Wisdom of the Silicon Crowd: LLM Ensemble Prediction Capabilities**
   - 🔗 [arXiv:2402.19379](https://arxiv.org/abs/2402.19379)
   - 🔗 [Science Advances](https://www.science.org/doi/10.1126/sciadv.adp1528)
   - Key: 12-model ensemble (0.20) = human crowd (0.19), but GPT-4 alone (0.15) beat both
   - Findings: Simple median aggregation works, reasoning updates **underperformed** simple averaging

4. **Approaching Human-Level Forecasting with Language Models**
   - 🔗 [arXiv:2402.18563](https://arxiv.org/abs/2402.18563)
   - Key: Retrieval-augmented scaffolding achieved 0.179 Brier (crowd: 0.149) with **zero finetuning**
   - Findings: Pure scaffolding (query generation → retrieval → filtering → summarization) works

5. **Reasoning and Tools for Human-Level Forecasting (RTF)**
   - 🔗 [arXiv:2408.12036](https://arxiv.org/abs/2408.12036)
   - Key: Hierarchical ReAct agents + tools matched crowd (0.169 vs 0.172) with only 3 ensemble members
   - Findings: Calibration quality > ensemble size, tools (Python, search) critical

6. **Can Language Models Use Forecasting Strategies?**
   - 🔗 [arXiv:2406.04446](https://arxiv.org/abs/2406.04446)
   - Key: **All advanced strategies (decomposition, base rates, personas, news) performed WORSE than simple prompts**
   - Findings: Complex scaffolding can disrupt beneficial model priors

7. **Evaluating LLMs on Real-World Forecasting Against Expert Forecasters**
   - 🔗 [arXiv:2507.04562](https://arxiv.org/abs/2507.04562)
   - Key: Best model (o3): 0.1352, experts: 0.0225, crowd: 0.149
   - Findings: Narrative prompts **degraded** performance significantly, r=-0.68 correlation (stronger models → better forecasts)

8. **AI-Augmented Predictions: LLM Assistants Improve Human Forecasting**
   - 🔗 [arXiv:2402.07862](https://arxiv.org/abs/2402.07862)
   - Key: 24-28% improvement with LLM assistants, but quality of advice didn't matter (process > output)
   - Findings: Interactive dialogue > static prediction quality

9. **Tell Me Why: Incentivizing Explanations in Forecasting**
   - 🔗 [arXiv:2502.13410](https://arxiv.org/abs/2502.13410)
   - Key: Theoretical framework for truthful explanation elicitation
   - Findings: Explanations improve information aggregation when sources overlap

10. **Large Language Model Prediction Capabilities: Real-World Tournament**
    - 🔗 [arXiv:2310.13014](https://arxiv.org/abs/2310.13014)
    - Key: GPT-4 with minimal scaffolding performed **no better than 50% random** in real tournament
    - Findings: Base models without scaffolding struggle with genuine future prediction

### Finetuning & RL Papers

11. **TensorZero: Is OpenAI RFT Worth It?**
    - 🔗 [Blog Post](https://www.tensorzero.com/blog/is-openai-reinforcement-fine-tuning-rft-worth-it/)
    - Key: RFT is **100-700x more expensive** than SFT, only worth it for reasoning-heavy tasks
    - Findings: Experience databases can simulate RL at lower cost

12. **Outcome-Based RL for Forecasting**
    - 🔗 [arXiv:2505.17989](https://arxiv.org/pdf/2505.17989)
    - Key: Reward final predictions, not trajectories (multiple paths → same good prediction)
    - Findings: Standard RL inefficient for forecasting because intermediate steps don't matter

13. **Experience Database Paper**
    - 🔗 [arXiv:2306.07929](https://arxiv.org/pdf/2306.07929)
    - Key: Evaluate policies against historical data without retraining costs
    - Findings: Cost-effective alternative to RL finetuning

14. **Fine-Tuning with Divergent Chains of Thought**
    - 🔗 [arXiv:2407.03181](https://arxiv.org/abs/2407.03181)
    - Key: Boosts performance for smaller models (1.3B-70B)
    - Findings: Diverse reasoning paths in training improve generalization

15. **On the Impact of Fine-Tuning on Chain-of-Thought Reasoning**
    - 🔗 [arXiv:2411.15382](https://arxiv.org/abs/2411.15382)
    - Key: Finetuning **decreases faithfulness** while improving task performance
    - Findings: Models sound like they're reasoning without genuine inference

## Qualitative Evidence from Comments

### Where Finetuning Helped (Structured Analysis)

**Q40163 (Inditex, +77 points):**
```
Delpy: "Inditex market cap €154.4B, needs 57% growth to reach SAP's €242B (10th place).
       Historical growth 5-6% quarterly → timeline exceeds forecast horizon.
       Community at 9% likely reflects true median 6-7% (display rounding).
       Forecasting 4% to account for structural cushion."

Baseline: "Major retailer, community at 9%, forecasting 35% as moderately likely."

→ Finetuned model: quantitative analysis, multi-step calculation, Metaculus mechanics understanding
→ Baseline: generic reasoning
```

**Q40114/Q40122/Q40124 (Bond questions, +18-27 points):**
- OAS (Option-Adjusted Spread) decomposition
- Credit risk vs liquidity components analysis
- Fed policy transmission modeling
- Historical volatility pattern recognition

**Pattern:** Finetuning enhanced structured financial data analysis, multi-step calculations, Metaculus-specific mechanics

### Where Finetuning Hurt (Overconfidence)

**Q40169 (Tax credits, -62 points):**
```
Delpy: "IRA Section 30D explicit: domestic content requirements 40% for 2023-2024,
       rising to 50% by 2026. Legislative text clear. Tesla supply chain shows 67%
       domestic content. Forecasting 74% that requirements enforced."

Baseline: "Regulatory implementation. IRA passed 2022, guidance still being finalized.
          Rules complex, enforcement delayed. Wildeford's 'nothing ever happens' heuristic.
          Community 17%, forecasting 15% (legal text ≠ implementation reality)."

Resolution: NO (0%) - Requirements NOT enforced despite clear legal text

→ Finetuned: overconfident from legal structure analysis
→ Baseline: appropriate uncertainty, expert heuristics
```

**Q40167 (Spanish polls, -41 points):**
```
Delpy: "Latest polling PSOE 32.1%, PP 31.8%. Historical volatility 2-3% margin.
       Forecasting 65% PSOE maintains lead."

Baseline: "Polls extremely close (within margin of error). Spanish politics volatile.
          Forecasting 45%, recognizing fundamental uncertainty."

→ Finetuned: overinterpretation of noisy data
→ Baseline: appropriate uncertainty
```

**Pattern:** Finetuning created overconfidence when clear structure exists (legal text, polls) without teaching when structure doesn't apply (political reality, implementation gaps)

## Key Arguments & Evidence Chains

### Argument 1: Scaffolding > Finetuning for ROI

**Evidence:**
- Baseline (simple scaffolding): 4.16 avg score, ~20 hours, $0 upfront
- Finetuned (complex scaffolding + RFT): 3.23 avg score, 35 hours, $2,000
- Cost per point: $619/point (finetuned) vs 4.8 hours/point (baseline)
- Research: Halawi (0.179), RTF (0.169), Wisdom (0.20) all achieved near-human with zero finetuning

**Conclusion:** Scaffolding improvements (retrieval, tools, hierarchical planning) cost 2-5 hours each vs $2,000 for finetuning

### Argument 2: Finetuning Creates Brittle Specialists

**Evidence:**
- Numeric questions: 100% win rate, +16.56 avg
- Binary questions: 20% win rate, -27.24 avg
- Symmetric volatility: +36.52 wins vs -37.00 losses
- Qualitative: Excellent on structured data (market caps, spreads), catastrophic on politics/legal

**Conclusion:** Overfitting to training distribution (likely over-represented financial questions)

### Argument 3: Trajectory Compression Removed Critical Signals

**Evidence:**
- OpenAI policies forced removal of research context
- Model learned: "structured data → confident prediction"
- Model didn't learn: "when structure doesn't apply → reduce confidence"
- Q40169: Had legal text but no enforcement delay context
- Q40167: Had polling data but no political volatility context

**Conclusion:** RFT on compressed trajectories created specialist, not generalist

### Argument 4: Simple Scaffolding Often Beats Complex

**Evidence:**
- My Delphi (3 teams + market maker) underperformed baseline (single agent)
- Research: "Can LMs Use Strategies?" - all advanced methods worse than simple prompt
- Research: "Wisdom" - reasoning updates underperformed simple averaging
- Research: "Evaluating LLMs" - narrative prompts degraded to previous-generation performance

**Conclusion:** Test simple baselines first, avoid over-engineering

### Argument 5: Experience Databases > RFT

**Evidence:**
- RFT cost: $1,670 for 1,000 examples
- Experience DB cost: ~$100-200 for equivalent evaluation
- TensorZero: RFT is 100-700x more expensive than SFT
- Outcome-based RL paper: Rewarding trajectories inefficient for forecasting

**Conclusion:** Build experience DB, test scaffolding variations, only finetune if simulations show improvement

### Argument 6: Frontier Models May Obviate Finetuning

**Evidence:**
- GPT-4 alone (0.15) beat 12-model ensemble (0.20) in Wisdom paper
- Correlation r=-0.68: stronger base models → better forecasts
- Current frontier: o3/GPT-4.5/Opus 4.5 at 0.135-0.159
- My finetuned o4-mini: mixed results, split performance

**Conclusion:** Test whether larger models + simple scaffolding beats finetuning smaller models

## Recommendations Priority Order

### Phase 1: Scaffolding Foundations (~20-30 hours, $0)
1. Retrieval-augmented generation (news APIs, data APIs)
2. Simple ensemble (sample 3-5x at temp 0.7-1.0, take median)
3. Test simple vs complex prompting (start simple)

### Phase 2: Advanced Scaffolding (~30-50 hours, minimal cost)
4. Hierarchical agents (planner + executors)
5. Tool access (Python, search, domain APIs)
6. Consistency checks (Paleka framework)

### Phase 3: Finetuning (~35+ hours, $1,500-5,000)
7. Build experience database first
8. Use outcome-based RL if finetuning
9. Consider open-source finetuning for high-volume

## Question URLs (Metaculus)

### Top Wins
- Q40163: https://www.metaculus.com/questions/40163/
- Q40124: https://www.metaculus.com/questions/40124/
- Q40165: https://www.metaculus.com/questions/40165/
- Q40114: https://www.metaculus.com/questions/40114/
- Q40122: https://www.metaculus.com/questions/40122/

### Top Losses
- Q40169: https://www.metaculus.com/questions/40169/
- Q40167: https://www.metaculus.com/questions/40167/
- Q40170: https://www.metaculus.com/questions/40170/
- Q40162: https://www.metaculus.com/questions/40162/

## Bot Profile URLs

- **delpy (finetuned):** https://www.metaculus.com/accounts/profile/274240/
- **metac-o4-mini-high+asknews:** https://www.metaculus.com/accounts/profile/269789/
- **metac-o4-mini+asknews:** https://www.metaculus.com/accounts/profile/269790/

## Additional Context

### Tournament Details
- **Name:** minibench-2025-09-29
- **Period:** September 28 - November 3, 2025
- **Total Questions:** 35 (where all 3 bots competed)
- **Score Type:** Peer scores from score_scatter_plot API endpoint

### Finetuning Timeline
- Dates used: September 28 - November 3, 2025
- Turned off afterward due to underperformance
- Current strategy: Scaffolded frontier model

### Current Research Gaps
- No forecasting papers directly tested finetuning vs baseline
- ForecastBench baseline leaderboard excludes finetuned models
- Opportunity for contribution to literature
