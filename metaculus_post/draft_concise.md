# Frontier Models > Finetuning for AI Forecasting (for the most part)

## TL;DR

I spent $1,670 + 35 hours finetuning o4-mini with RFT. Result: Mixed results, but beat both o4-mini on all numerical questions, but **lost to frontier models with simple scaffolding** (GPT-5: 785.8, 2.4x better). **Lesson: Better ROI using stronger base models with scaffolding than finetuning weaker models.**

**Bot profiles:**

- [delpy (my finetuned bot)](https://www.metaculus.com/accounts/profile/274240/)
- [metac-o4-mini+asknews (baseline)](https://www.metaculus.com/accounts/profile/269790/)
- [metac-o4-mini-high+asknews](https://www.metaculus.com/accounts/profile/269789/)

---

## The Setup: Building Delphi, Then Adding Finetuning

**Tournament:** [minibench-2025-09-29](https://www.metaculus.com/tournament/minibench-2025-09-29/)
**Period:** Sept 28 - Nov 3, 2025
**Questions analyzed:** 35 (only 35 questions where all 3 bots competed)

### Why I Built Scaffolding First

**Initial experiments** showed scaffolding helped—multi-agent systems and better prompting improved forecasts. So I believed architecture mattered more first, before raw model capability.

**My plan:**

1. Build the best scaffolding I could (multi-agent system) based on what worked in initial tests
2. Add finetuning on top to see if it could boost an already-good scaffolded system
3. Compare against simpler baselines

**What I learned:** More scaffolding + finetuning is not necessarily better. Their simple approach beat my complex one.

### My Scaffolding: Delphi (in delpy bot)

- **Architecture:** 3 parallel forecaster teams
  - Each team: researcher + forecaster in RoundRobin
  - Aggregator finds commonalities and updates group forecast
  - Terminates when <2% change over 2 rounds
- **Models:** Finetuned o4-mini (forecasting) + gpt-5-mini (research)
- **Theory:** Multi-agent diversity + iterative refinement should beat single-agent

### Their Scaffolding: Simple Baseline (metac-o4-mini bots)

- **Architecture:** Single-agent loop
  - Research → 5 forecasters → median aggregation
  - Simple, clean pipeline
- **Models:** Same o4-mini base (NO finetuning)
- **Two versions:** Standard + high-effort (more reasoning compute)

### The Finetuning Layer I Added

- **Method:** OpenAI RFT with dual grading
  - 60% weight: Forecast accuracy (Python scorer)
  - 40% weight: Reasoning quality (Claude evaluator)
- **Dataset:** 979 compressed trajectories
  - Includes research (compressed per OpenAI policy)
  - Doesn't teach "how to find better research"
  - Graders evaluate forecast + reasoning
- **Cost:** $1,670, 12h42m training time
- **Training stats:** 179.4M prompt + 59.4M completion tokens

**Methodological note:** I didn't test finetuning with their simple scaffolding, so I **can't isolate** whether underperformance came from:

- Complex scaffolding hurting (Delphi amplifying errors)
- Finetuning hurting (over-specialization)
- The combination hurting in unexpected ways

This is a weakness in my experimental design.

![Training Metrics](finetuning/png3.png)
_Training progress: reward 0.63 (train), 0.65 (validation)_

![Token Usage](finetuning/png4.png)
_Token usage: 179.4M prompt + 59.4M completion tokens_

![Grading Error Rates](finetuning/png1.png)
_Grading error rates stabilized at 0.005_

---

## The Results: What 35 Questions Can (and Can't) Tell Us

### Limited Sample Performance (35 Questions with Full Overlap)

**Context:** I analyzed 35 questions where all 3 bots competed to isolate apples-to-apples comparisons.

| Bot                                 | Avg Score | Win Rate      |
| ----------------------------------- | --------- | ------------- |
| **Baseline (o4-mini)**              | **4.16**  | 37.1% (13/35) |
| **My bot (delpy, finetuned)**       | 3.23      | 34.3% (12/35) |
| High-effort baseline (o4-mini-high) | 1.82      | 28.6% (10/35) |

**My initial reaction:** Their simple setup beat my complex scaffolding + expensive finetuning!

### But the Full Tournament Tells a Different Story

**Final leaderboard (54 total questions):**

- 🤖 **delpy** (my finetuned bot): **325.8 total score** (41 questions, 74.5% coverage) - **Ranked 14th** out of 45 bots
- 🤖 metac-o4-mini+asknews: **52.9 total** (52 questions) - Not ranked (below prize threshold)
- 🤖 metac-o4-mini-high+asknews: **-76.2 total** (48 questions) - Not ranked (negative score)

**What this reveals:** The 35-question subset **wasn't representative**. On the full tournament, my finetuned bot significantly outperformed both baselines.

**However:** I also significantly underperformed the top frontier model baselines:

- 🤖 metac-gpt-5-high+asknews: **785.8 total** (54 questions, 98.2% coverage)
- 🤖 metac-gpt-5+asknews: **567.4 total** (53 questions)

**The real lesson:** Finetuning o4-mini beat unfinetuned o4-mini, but **both lost badly to better frontier models with simple scaffolding**.

![Average Scores](results/1_average_scores.png)
_Average peer scores across all three bots (35-question subset)_

![Win Counts](results/3_win_counts.png)
_Number of questions won by each bot (35-question subset)_

### But the Score Distribution Reveals the Real Story

![Score Distribution](results/2_score_distribution.png)
_Box plot showing score distributions - finetuned model has competitive median but extreme variance_

**Key insight from the box plot:** My finetuned model's **median score was actually the best** of the three, showing the potential of finetuning.

**All models had outliers:**

- **Finetuned (delpy)**: Median ~5, but extreme outliers (+77 to -62)
- **o4-mini** (simple baseline): Median ~3, outliers (+35-45 to -35 to -60)
- **o4-mini-high** (high effort): Median ~2, similar outlier pattern

**What's different:** My finetuned model's outliers were **more extreme and more predictable** - they correlated with question type.

**The sample size problem:** With only 35 questions of overlap, these differences aren't statistically meaningful. The full tournament (41 vs 52 vs 48 questions) showed my finetuned model clearly ahead of both baselines.

### The Variance Came from Question Type Over-Specialization

![Scores by Question Type](results/6_scores_by_type.png)
_Average scores broken down by question type - shows numeric dominance, binary collapse_

**Pattern:** Not just "finetuning failed" - this is **over-specialization**. My bot became a **financial analysis expert** (100% win on numeric) at the cost of **political/legal judgment** (80% loss on binary).

### Top Wins (Where Finetuning Shined)

1. **[Q40163](https://www.metaculus.com/questions/40163/)** (Inditex EU ranking): **+77 points**
2. **[Q40124](https://www.metaculus.com/questions/40124/)** (Treasury Bill rate): **+27 points**
3. **[Q40165](https://www.metaculus.com/questions/40165/)** (Venezuela attack): **+21 points**
4. **[Q40114](https://www.metaculus.com/questions/40114/)** (Fed repos): **+18 points**
5. **[Q40122](https://www.metaculus.com/questions/40122/)** (Corporate yield): **+23 points**

Average magnitude: **+36.52 points** when I won

### Top Losses (Where Finetuning Failed)

1. **[Q40169](https://www.metaculus.com/questions/40169/)** (Tax credits): **-62 points**
2. **[Q40167](https://www.metaculus.com/questions/40167/)** (Spanish politics): **-41 points**
3. **[Q40170](https://www.metaculus.com/questions/40170/)** (DOJ investigation): **-36 points**
4. **[Q40162](https://www.metaculus.com/questions/40162/)** (Alina Habba): **-28 points**

Average magnitude: **-37.00 points** when I lost

**The symmetry tells the story:** Not just slight improvement—extreme volatility suggesting specialist optimization.

---

## What The Reasoning Reveals

### Where Finetuning Helped: Structured Financial Analysis

**[Q40163](https://www.metaculus.com/questions/40163/) (Inditex, +77 points):**

**My bot (delpy):**

> "Inditex market cap €154.4B, needs 57% growth to reach SAP's €242B (10th place). Historical growth 5-6% quarterly → timeline exceeds forecast horizon. Community at 9% likely reflects true median 6-7% (display rounding). **Forecast 4%**."

**Baseline:**

> "Major retailer, community at 9%, **forecast 35%**."

**What worked:**

- Quantitative market cap analysis with specific figures
- Multi-step growth rate calculations
- Understanding Metaculus display rounding mechanics
- Similar wins on bond questions: OAS spread decomposition, Fed policy transmission, historical volatility patterns

### Where Finetuning Hurt: Overconfidence on Politics/Legal

**[Q40169](https://www.metaculus.com/questions/40169/) (Tax credits, -62 points):**

**My bot:**

> "IRA Section 30D explicit: 40% domestic content requirements. Tesla supply chain 67% domestic. Legislative text is clear. **Forecast 74%** that requirements enforced."

**Baseline:**

> "Legal text ≠ implementation reality. Rules complex, enforcement delayed. Wildeford's 'nothing ever happens' heuristic applies. Community 17%. **Forecast 15%**."

**Resolution:** 0% (NOT enforced despite clear legal text)

**What went wrong:**

- Overconfidence from structured legal analysis
- Ignored implementation gaps and bureaucratic delays
- Dismissed expert heuristics ("nothing ever happens")
- Training bias: likely saw resolved questions where legal frameworks DID determine outcomes

**Similar pattern on [Q40167](https://www.metaculus.com/questions/40167/) (Spanish polls):**
My bot: 65% (overinterpreting noisy polling data)
Baseline: 45% (appropriate uncertainty)

---

## Why This Happened: Four Lessons

### 1. Simple Scaffolding Beat Complex Scaffolding

**My expectation:** 3 parallel teams + market maker > single agent
**Reality:** My Delphi (3.23) < their simple baseline (4.16)

**Why?** Multiple recent papers show complex scaffolding can backfire:

[**Can Language Models Use Forecasting Strategies?**](https://arxiv.org/abs/2406.04446) (2024) tested decomposition, base rates, multiple personas, and news retrieval. **All advanced strategies performed WORSE than a single simple prompt.** The researchers hypothesized that complex scaffolding disrupts beneficial model priors (like predicting low probabilities for rare events).

[**Evaluating LLMs on Real-World Forecasting**](https://arxiv.org/abs/2507.04562) (2024) found that sophisticated narrative prompts **degraded SoTA models to previous-generation performance**. Best model (o3): 0.1352, but narrative framing dropped it significantly.

The "Wisdom of Silicon Crowd" paper also found that reasoning-based updates (models updating after seeing peer predictions) **underperformed simple averaging** of independent forecasts.

**Mechanism:** Complex scaffolding can disrupt beneficial priors without adding genuine reasoning capability.

**Lesson for my architecture:** My 3-team Delphi may have amplified errors—3 overconfident forecasters converging to even higher overconfidence—rather than correcting them through diversity.

### 2. Training Doesn't Teach Research Skills

**What my trajectories included:** Compressed research + reasoning + final forecast

**What they DIDN'T include:** How to search better, which sources matter, when more research is needed

**What graders evaluated:** Final forecast (60%) + reasoning quality (40%)
**What graders IGNORED:** Research quality, source selection, information gathering

**Result:** Model learned "use given research confidently" but not "recognize when research is insufficient"

**Examples:**

- [Q40169](https://www.metaculus.com/questions/40169/): Had legal text, didn't seek enforcement context → 74% confidence
- [Q40167](https://www.metaculus.com/questions/40167/): Had polling data, didn't seek political volatility analysis → 65% confidence
- Numeric wins: Financial data was sufficient → worked well

**Better approach:** Outcome-based RL (reward final predictions, not specific reasoning paths)

### 3. The ROI Favors Scaffolding Iteration

**My finetuning cost:**

- Money: $1,670
- Time: 35 hours (prep + training + grading infrastructure)
- Performance: 3.23 avg score
- **Cost per point: ~$619 + 11 hours**

**Their baseline cost:**

- Money: $0 upfront
- Time: ~20 hours (initial architecture)
- Performance: 4.16 avg score (BETTER!)
- **Cost per point: ~4.8 hours**

**What else I could've built for $1,670:**

- Retrieval augmentation: ~3 hours, potential +0.3 Brier ([Halawi et al.](https://arxiv.org/abs/2402.18563) got 0.179 vs crowd 0.149 with just retrieval)
- Tool access (Python, search): ~5 hours, potential +0.4 Brier ([RTF](https://arxiv.org/abs/2408.12036) matched crowd 0.169 vs 0.172)
- Better aggregation: ~2 hours, calibration gains ([Wisdom](https://arxiv.org/abs/2402.19379) matched human 0.20 with simple median)

**Each scaffolding improvement: 1-3 hours vs $1,670 and 12 hours training time for finetuning**

### 4. Finetuning Created a Brittle Specialist

**Numeric questions:** 100% win, +16.56 avg → Financial analysis expert
**Binary questions:** 20% win, -27.24 avg → Political judgment failure

**Root cause:**

- Training data likely over-represented financial questions
- Compressed research removed signals about "when structure doesn't apply"
- Model learned: "Detailed structure (legal text, financial data, polls) → confident prediction"
- Model didn't learn: "Sometimes structure is misleading (legal text ≠ enforcement, polls = noise)"

**Supporting research on finetuning's limitations:**

[**On the Impact of Fine-Tuning on Chain-of-Thought Reasoning**](https://arxiv.org/abs/2411.15382) (2024) found that finetuning **decreases faithfulness of reasoning** while improving task performance—models learn to sound like they're reasoning without genuine inference.

[**ForecastBench: A Dynamic Benchmark of AI Forecasting Capabilities**](https://arxiv.org/abs/2409.19839) (ICLR 2025) explicitly tested only pre-trained models, noting "all models were evaluated as instruction-following chat models **without any additional fine-tuning**"—their baseline leaderboard excludes finetuned models by design.

---

## What Research Says: Scaffolding Often Outperforms Finetuning

### Pure Scaffolding Achieves Near-Human Performance

The most compelling evidence comes from recent LLM forecasting papers that achieved human-level performance with **zero finetuning**:

[**Approaching Human-Level Forecasting with Language Models**](https://arxiv.org/abs/2402.18563) (Halawi et al., 2024) built a retrieval-augmented system that achieved **Brier score 0.179** vs human crowd **0.149** using only:

- Automated search query generation
- News article retrieval from historical corpora
- Multi-stage filtering and summarization
- No model finetuning whatsoever

[**Reasoning and Tools for Human-Level Forecasting**](https://arxiv.org/abs/2408.12036) (RTF, 2024) matched human crowd performance (**0.169 vs 0.172 Brier**) with hierarchical ReAct agents:

- High-level planner handling abstract logic
- Low-level executors for API calls and Python computations
- Only 3 ensemble members (vs large ensembles elsewhere)
- Again, zero finetuning

[**Wisdom of the Silicon Crowd**](https://arxiv.org/abs/2402.19379) (Schoenegger et al., 2024, _Science Advances_) showed a 12-model ensemble achieved **human-level accuracy** (Brier 0.20 vs 0.19) with just:

- "Act as a superforecaster" prompt
- Median aggregation across models
- But notably: GPT-4 alone (0.15) beat both the ensemble AND humans, suggesting **frontier models may not need ensembling**

**The pattern**: Retrieval, tools, and simple aggregation get you to human-level without finetuning costs.

### When Finetuning Makes Sense

**Good candidates:**

1. **Domain-specific tournaments** (my +16.56 numeric advantage shows potential)
2. **After scaffolding exhausted** (retrieval, tools, hierarchy all implemented)
3. **Large datasets** (10k+ examples for generalization; my 979 was small)
4. **Open-source models** (one-time cost vs ongoing frontier API costs)

**Bad candidates:**

1. **Cost-sensitive** applications ($1,670 vs 2-5 hours per scaffolding improvement)
2. **Time-sensitive** iteration (scaffolding faster to test)
3. **General forecasting** (not domain-specific)
4. **Frontier model access** (GPT-4 alone beat 12-model ensemble in [Wisdom](https://arxiv.org/abs/2402.19379))

### Experience Databases: The Underexplored Alternative

[**Is OpenAI Reinforcement Fine-Tuning (RFT) Worth It?**](https://www.tensorzero.com/blog/is-openai-reinforcement-fine-tuning-rft-worth-it/) (TensorZero, 2024) analyzed the cost-effectiveness of RFT and found it's **100-700x more expensive than supervised fine-tuning (SFT)**, only justified for highly reasoning-intensive tasks.

**A cheaper approach** ([Experience Databases paper](https://arxiv.org/pdf/2306.07929), 2023):

1. Build a database of historical forecasts + outcomes
2. Evaluate different policies (prompts, scaffolds) against this retrospective data
3. Simulate RL effects without retraining costs
4. Cost: ~$100-200 vs my $1,670 for RFT

[**Outcome-Based Reinforcement Learning for Forecasting**](https://arxiv.org/pdf/2505.17989) (2024) argues for rewarding **final predictions** rather than intermediate reasoning steps, since multiple valid reasoning paths can lead to the same good prediction. This approach would avoid the overfitting to specific trajectories that hurt my finetuned model.

---

## My Recommendations (Priority Order)

### Phase 1: Scaffolding Foundations (~20-30 hrs, $0)

Start here before considering finetuning:

1. **Retrieval-augmented generation**

   - News APIs (AskNews, Perplexity)
   - Data APIs (FRED, Yahoo Finance)
   - Research: [Halawi](https://arxiv.org/abs/2402.18563) achieved 0.179 Brier with this alone

2. **Simple ensemble**

   - Sample your best model 3-5x at temperature 0.7-1.0
   - Take median of predictions
   - Often matches multi-model ensembles at fraction of cost

3. **Simple prompting**
   - Start: "You are a superforecaster. Reason step-by-step."
   - Avoid: Decomposition, personas, narrative framing (research shows these hurt)

### Phase 2: Advanced Scaffolding (~30-50 hrs, minimal cost)

If Phase 1 is maxed out:

4. **Hierarchical agents**

   - High-level planner (abstract reasoning)
   - Low-level executors (API calls, computations)
   - Research: [RTF](https://arxiv.org/abs/2408.12036) achieved 0.169 Brier

5. **Tool access**

   - Python interpreter (Fermi estimates)
   - Search APIs (current information)
   - Domain-specific APIs

6. **Consistency checks**
   - [Paleka et al. framework](https://github.com/dpaleka/consistency-forecasting)
   - Arbitrage violations predict poor performance
   - Debug reasoning failures before deployment

### Phase 3: Finetuning (~35+ hrs, $1.5-5k)

Only after exhausting Phase 1-2:

7. **Build experience database first**

   - Collect historical forecasts + outcomes
   - Test scaffolding variations against data
   - Only finetune if simulations show clear improvement

8. **If finetuning, use outcome-based RL**

   - Reward final predictions, not trajectories
   - Preserve full context (don't compress)
   - Balance training data across question types

9. **Consider open-source**
   - Llama-3-70B finetuning for high-volume (1000+ forecasts)
   - One-time cost vs ongoing frontier API costs

**Never skip:** Consistency validation ([Paleka et al.](https://arxiv.org/abs/2412.18544))

---

## The Bottom Line

I spent $1,670 + 35 hours finetuning o4-mini and building complex Delphi scaffolding.

**Full tournament results:**

- **Finetuned o4-mini (delpy):** 325.8 total, ranked 14th
- **Baseline o4-mini:** 52.9 total, unranked (6.2x worse)
- **Baseline o4-mini-high:** -76.2 total, unranked (negative)
- **GPT-5 + simple scaffolding:** 785.8 total (2.4x better than my finetuned bot)

**What I learned:**

1. **Finetuning worked** - beat the baseline significantly on the full tournament
2. **But chose the wrong path** - spent $1,670 to improve a weaker model when GPT-5 with simple scaffolding did 2.4x better
3. **Over-specialization cost me** - 100% numeric win but 20% binary created high variance
4. **ROI favors frontier models** - Each scaffolding improvement on GPT-5: 2-5 hours vs $1,670 + 35 hours for finetuning o4-mini

**Sample size caveat:** The 35-question subset analysis showed different results than the full 41-54 question comparison. Small samples make performance ranking difficult.

**My new strategy:**
Doubling down on retrieval, hierarchical planning, and consistency checks. I'll only reconsider finetuning with:

- Larger balanced dataset (10k+ examples)
- Outcome-based RL (not trajectory-based)
- After scaffolding approaches exhausted

**For the community:**
Start with scaffolding. Stay with scaffolding. Only finetune for specialized domains after architecture is maxed out.

---

## Appendix: The Numbers

**Training:**

- Dataset: 979 compressed trajectories
- Cost: $1,670 for 1000 examples
- Time: 12h 42m
- Tokens: 179.4M prompt + 59.4M completion
- Grading: 60% accuracy, 40% reasoning
- Train reward: 0.63, Validation: 0.65
- Error rate: 0.005 (stable)

**Performance:**

- Overall: Baseline 4.16 > Finetuned 3.23 > High-effort 1.82
- Numeric: +16.56 avg (100% win)
- Binary: -27.24 avg (20% win)
- Top win: [Q40163](https://www.metaculus.com/questions/40163/) +77pts
- Top loss: [Q40169](https://www.metaculus.com/questions/40169/) -62pts

**Research context (Brier scores):**

- Expert superforecasters: 0.02
- Best LLMs (o3/GPT-4.5): 0.135-0.159
- Scaffolded approaches: 0.169-0.179 ([Halawi](https://arxiv.org/abs/2402.18563), [RTF](https://arxiv.org/abs/2408.12036))
- Human crowd: 0.149-0.172
- Ensembles: 0.20 ([Wisdom](https://arxiv.org/abs/2402.19379))

**Key research papers:**

- [**ForecastBench**](https://arxiv.org/abs/2409.19839) (ICLR 2025) - Dynamic benchmark, dual leaderboards, excludes finetuned models
- [**Consistency Checks for Language Model Forecasters**](https://arxiv.org/abs/2412.18544) (ICLR 2025) - Arbitrage-based evaluation, instant feedback
- [**Wisdom of the Silicon Crowd**](https://arxiv.org/abs/2402.19379) (Science Advances) - 12-model ensemble = human crowd, but GPT-4 alone beat both
- [**Approaching Human-Level Forecasting**](https://arxiv.org/abs/2402.18563) - Retrieval-augmented scaffolding achieves 0.179 Brier (zero finetuning)
- [**Reasoning and Tools for Human-Level Forecasting**](https://arxiv.org/abs/2408.12036) - Hierarchical agents + tools match human crowd
- [**Can Language Models Use Forecasting Strategies?**](https://arxiv.org/abs/2406.04446) - All advanced strategies worse than simple prompt
- [**Evaluating LLMs on Real-World Forecasting**](https://arxiv.org/abs/2507.04562) - Narrative prompts degrade performance, correlation r=-0.68
- [**On the Impact of Fine-Tuning on CoT Reasoning**](https://arxiv.org/abs/2411.15382) - Finetuning decreases reasoning faithfulness
- [**TensorZero: Is OpenAI RFT Worth It?**](https://www.tensorzero.com/blog/is-openai-reinforcement-fine-tuning-rft-worth-it/) - RFT is 100-700x more expensive than SFT
- [**Outcome-Based RL for Forecasting**](https://arxiv.org/pdf/2505.17989) - Reward final predictions, not trajectories
- [**Experience Databases**](https://arxiv.org/pdf/2306.07929) - Simulate RL without retraining costs
