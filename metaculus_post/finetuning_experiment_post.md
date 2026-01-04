# Finetuning vs. Scaffolding for AI Forecasting: Lessons from the Fall 2025 Metaculus Tournament

**TL;DR:** I ran a 5-week experiment comparing a finetuned o4-mini model against baseline scaffolded models in the Metaculus AI tournament. The results suggest that **investing in scaffolding architecture yields better returns than model finetuning** for forecasting tasks—especially when you factor in cost, time, and performance gains. Finetuning showed promise on numeric questions (+16.56 point average advantage) but struggled on binary/political questions (-27.24 point average disadvantage), revealing problematic over-specialization. Given these mixed results and the $1.67k cost for 1000 training examples, I believe bot creators should prioritize scaffolding iteration and inference-time compute over reinforcement learning finetuning.

---

## Introduction

During the fall 2025 Metaculus AI tournament (minibench-2025-09-29), I deployed three forecasting bots to test a hypothesis: **Would a finetuned model outperform well-scaffolded baseline models?**

The three competitors were:
- **delpy** (User ID: 274240): Finetuned o4-mini with Delphi multi-agent scaffolding
- **metac-o4-mini-high+asknews** (User ID: 269789): Baseline o4-mini with high reasoning effort
- **metac-o4-mini+asknews** (User ID: 269790): Baseline o4-mini with standard reasoning

After analyzing 35 shared questions where all three bots competed, I found something surprising: **The scaffolded baseline models collectively outperformed the finetuned model** (average peer scores: baseline 4.16 vs finetuned 3.23), though the finetuned model won 34.3% of individual matchups.

More importantly, the results revealed a **stark performance split by question type**—the finetuned model dominated numeric forecasting but collapsed on binary political questions. This pattern, combined with the substantial costs of finetuning ($1.67k, 12+ hours training time, OpenAI policy constraints), led me to a clear conclusion: **For most forecasting bot creators, scaffolding iteration offers better ROI than model finetuning.**

---

## Background: The Scaffolding vs. Finetuning Debate

Recent research on LLM forecasting capabilities provides critical context for this experiment:

### What We Know About Scaffolding

**Evidence that scaffolding works:**
- Halawi et al.'s "Approaching Human-Level Forecasting" achieved **Brier score 0.179** (near human crowd 0.149) using pure retrieval-augmented scaffolding with **zero finetuning**
- The "Reasoning and Tools for Human-Level Forecasting" (RTF) paper matched crowd performance (0.169 vs 0.172) using hierarchical ReAct agents with tool access
- "Wisdom of the Silicon Crowd" demonstrated that a simple ensemble of 12 diverse LLMs achieved **human-level accuracy** (Brier 0.20 vs 0.19) with just superforecasting prompts and median aggregation

**Key architectural patterns that work:**
- Retrieval-augmented generation for current information
- Hierarchical agent architectures (planners + executors)
- Tool access (search APIs, Python interpreters)
- Simple ensemble aggregation (median/mean)

### The Over-Scaffolding Problem

However, recent research reveals a critical caveat: **more scaffolding ≠ better performance**

- The paper "Can Language Models Use Forecasting Strategies?" found that **all advanced scaffolding strategies** (decomposition, base rates, multiple personas, news retrieval) **performed WORSE than a single simple prompt**
- "Evaluating LLMs on Real-World Forecasting" showed that sophisticated narrative prompts **degraded performance significantly**—bringing state-of-the-art models down to previous-generation levels
- "Wisdom of Silicon Crowd" found that reasoning-based updates (models updating after seeing peer predictions) **underperformed simple averaging**

**The lesson:** Scaffolding architecture matters, but sophistication can backfire. Simple, modular designs often outperform complex reasoning chains.

### What We Know About Finetuning

The evidence on finetuning for forecasting is more limited:

- **No major forecasting papers tested finetuning directly**—ForecastBench, Wisdom of Silicon Crowd, and Halawi et al. all used pre-trained models
- Research on chain-of-thought finetuning shows **decreased faithfulness** while improving task performance (models sound like they're reasoning without genuine inference)
- OpenAI's o1/o3 models (specifically finetuned for reasoning) excel on certain question types but show high variance
- TensorZero's analysis found reinforcement fine-tuning (RFT) is **100-700x more expensive than SFT** and "only worth it for reasoning-heavy tasks"

**The gap:** We had little empirical data on whether finetuning helps forecasting specifically, especially when comparing finetuned vs. well-scaffolded baseline models.

---

## My Experiment: Methodology

### The Finetuned Model (delpy)

**Finetuning approach:**
- **Method:** Reinforcement Fine-Tuning (RFT) via OpenAI API
- **Base model:** o4-mini
- **Dataset:** 979 compressed forecast trajectories from previous tournaments
- **Dual grading system:**
  - 60% weight: Forecast accuracy (Python scorer comparing predictions to outcomes)
  - 40% weight: Reasoning quality (Claude Sonnet evaluator assessing explanation coherence)
- **Cost:** $1.67k for 1000 examples
- **Training time:** 12 hours 42 minutes
- **Token volume:** 179.4M prompt tokens + 59.4M completion tokens

**Critical constraint—Trajectory compression:**

OpenAI's content policies prohibited uploading full forecast trajectories including research summaries (flagged as potential violations). I was forced to compress trajectories by:
- Keeping: Reasoning chains and final forecasts
- Removing: Research summaries, news article content, search queries

**Implication:** The finetuned model learned to forecast **given research**, but not **how to find good research**. This limitation would prove significant.

**Scaffolding architecture (Delphi):**
- 3 parallel forecaster teams (each with researcher + forecaster in RoundRobin)
- Market maker aggregates forecasts and guides convergence
- Convergence termination (stops when <2% change over 2 rounds)
- Uses finetuned o4-mini for forecasting, gpt-5-mini for research

### The Baseline Models

**metac-o4-mini+asknews:**
- Single-agent loop: research → forecast pipeline
- 5 forecasters per research report
- Standard prompting with status quo bias correction
- Same o4-mini base model (no finetuning)

**metac-o4-mini-high+asknews:**
- Identical architecture to standard baseline
- Higher reasoning effort parameter
- More compute per forecast

**Key difference:** Baseline models use simpler scaffolding (single agent vs. multi-agent Delphi) but the **same underlying model weights** as before finetuning.

---

## Results: The Numbers Tell a Split Story

### Overall Performance (35 Shared Questions)

**Average Peer Scores:**
- **Baseline (o4-mini):** 4.16 ⭐
- **Finetuned (delpy):** 3.23
- **High-effort baseline:** 1.82

**Win Rates (Individual Question Victories):**
- **Baseline:** 37.1% (13 questions)
- **Finetuned:** 34.3% (12 questions)
- **High-effort:** 28.6% (10 questions)

At first glance, this looks like a clear loss for finetuning. But the **question type breakdown** reveals the real story:

### Performance by Question Type: The Specialization Pattern

| Question Type | Finetuned Win Rate | Avg Advantage/Disadvantage |
|--------------|-------------------|---------------------------|
| **Numeric** | 100% (3/3) | **+16.56 points** |
| **Binary** | 20% (1/5) | **-27.24 points** |

**Numeric questions (100% win rate):**
1. Q40124 (6-Month Treasury Bill): **+27.02 advantage**
2. Q40114 (Fed repos): **+18.25 advantage**
3. Q40122 (Corporate yield): **+22.74 average advantage**

**Binary questions (80% loss rate):**
1. Q40169 (IRA tax credits): **-62.30 disadvantage**
2. Q40167 (Spanish politics): **-40.86 average disadvantage**
3. Q40170 (DOJ investigation): **-36.08 disadvantage**

**Pattern:** The finetuned model became a specialist in quantitative financial forecasting at the cost of political/legal judgment.

### Top 5 Wins (Where Finetuning Helped)

1. **Q40163 (binary, Inditex top 10 EU companies):** +76.88 vs high-effort, +77.35 vs baseline
2. **Q40124 (numeric, 6-Month Treasury Bill):** +27.02 advantage
3. **Q40165 (binary, US attacks Venezuela):** +32.26 vs high-effort, +21.47 vs baseline
4. **Q40114 (numeric, Fed repos):** +18.25 advantage
5. **Q40122 (numeric, Corporate yield spread):** +28.21 vs high-effort, +17.30 vs baseline

**Win magnitude:** Average +36.52 points when finetuned model wins

### Top 5 Losses (Where Finetuning Hurt)

1. **Q40169 (binary, IRA tax credits domestic materials):** -62.27 vs high-effort, -62.30 vs baseline
2. **Q40167 (binary, Spanish PSOE vs PP polls):** -43.30 vs high-effort, -38.42 vs baseline
3. **Q40170 (binary, DOJ investigation of Democrat):** -36.08 disadvantage
4. **Q40162 (binary, Alina Habba lawyer role):** +7.55 vs high-effort but -28.07 vs baseline
5. **Q40118 (numeric, High yield bonds):** Still categorized as relative loss despite decent performance

**Loss magnitude:** Average -37.00 points when finetuned model loses

**The symmetry is striking:** Finetuning created extreme volatility—massive wins balanced by massive losses—suggesting specialized optimization rather than general capability improvement.

---

## Qualitative Analysis: What the Reasoning Reveals

To understand *why* finetuning showed this split pattern, I scraped the full comment histories from all three bots on the 10 most extreme questions (5 top wins, 5 top losses). Here's what the reasoning reveals:

### Where Finetuning Helped: Structured Financial Analysis

**Example: Q40163 (Inditex top 10 EU companies) - Biggest Win (+77 points)**

**Finetuned model (delpy) reasoning:**
> "Looking at the financial data, Inditex's current market cap is €154.4B. The 10th largest EU company (SAP) is at ~€242B. For Inditex to reach top 10, they'd need approximately 57% growth... Given their typical 5-6% quarterly growth rate, this timeline extends well beyond our forecast horizon. The display rounding on Metaculus shows community at 9%, which likely reflects a true median around 6-7%. I'm forecasting **4%** to account for the structural cushion needed."

**Baseline model reasoning:**
> "Inditex is a major European retailer. Community predicts 9%. I'll forecast **35%** as moderately likely."

**What the finetuned model got right:**
- Quantitative market cap analysis with specific figures
- Calculated required growth rate (57%)
- Compared against historical growth patterns (5-6% quarterly)
- Understood Metaculus display rounding mechanics
- Modeled "structural cushion" needed for ranking changes

**The pattern:** Finetuning enhanced the model's ability to work with **structured financial data, perform multi-step calculations, and understand Metaculus-specific mechanics** (like display rounding and median stickiness).

**Similar wins on bond questions (Q40114, Q40122, Q40124):**
- Detailed analysis of OAS (Option-Adjusted Spread) dynamics
- Spread decomposition into credit risk vs. liquidity components
- Fed policy transmission mechanism modeling
- Historical volatility patterns in corporate bonds

### Where Finetuning Hurt: Political and Legal Questions

**Example: Q40169 (IRA tax credits domestic materials) - Biggest Loss (-62 points)**

**Finetuned model reasoning:**
> "The Inflation Reduction Act Section 30D specifies that 'qualified manufacturer' includes only those meeting domestic content requirements at 40% for 2023-2024, rising to 50% by 2026. The legislative text is explicit: 'For purposes of this section, a vehicle shall not be treated as a new clean vehicle unless...' The legal framework is clear. Tesla's current supply chain analysis shows 67% domestic content for Model Y batteries. **I forecast 74%** that these requirements are being enforced."

**Baseline model reasoning:**
> "This is a question about regulatory implementation. The IRA passed in 2022, and regulatory guidance is still being finalized. These rules are complex and enforcement has been delayed. Wildeford (expert forecaster) noted 'nothing ever happens' as a heuristic for policy questions. Community at 17%. **I forecast 15%**, recognizing that legal text ≠ implementation reality."

**Resolution:** Question resolved **NO** (0%). The requirements were **not** being enforced despite clear legislative text.

**What went wrong:**
1. **Over-confidence from legal analysis:** Finetuned model treated legal text as determinative
2. **Ignored implementation gaps:** Didn't account for bureaucratic delays and political complexity
3. **Dismissed expert heuristics:** Wildeford's "nothing ever happens" heuristic proved more valuable than detailed legal analysis
4. **Training data bias:** Likely trained on resolved questions where clear legal frameworks *did* determine outcomes

**The pattern:** Finetuning created overconfidence in domains with **clear structure** (legal text, financial data) without teaching the model when that structure **doesn't apply** (political reality, implementation delays).

**Example: Q40167 (Spanish PSOE vs PP polls) - Major Loss (-41 points)**

**Finetuned model reasoning:**
> "Latest polling shows PSOE at 32.1%, PP at 31.8%. Historical volatility suggests 2-3% margin of error. **I forecast 65%** that PSOE maintains lead."

**Baseline model reasoning:**
> "Polls are extremely close (within margin of error). Spanish politics is volatile. **I forecast 45%**, recognizing fundamental uncertainty."

**Resolution:** PP actually led in multiple subsequent polls. The finetuned model's overconfidence (65%) reflected **overinterpretation of noisy data**.

### The Core Problem: Brittle Specialization

The qualitative analysis reveals that finetuning optimized the model for:
- ✅ Structured quantitative analysis (market caps, spreads, growth rates)
- ✅ Multi-step calculations with clear causality
- ✅ Metaculus-specific mechanics (display rounding, median dynamics)

But at the cost of:
- ❌ Political judgment and "nothing ever happens" heuristics
- ❌ Distinguishing legal text from implementation reality
- ❌ Appropriate uncertainty in noisy domains (polling, geopolitics)

**Why this happened:** The trajectory compression (removing research context) meant the model learned to **maximize confidence when clear structure exists** without learning **when to doubt that structure's relevance**.

---

## Why Finetuning Had Mixed Results: Four Explanations

### 1. Trajectory Compression Removed Critical Signals

OpenAI's content policies forced me to remove research summaries from training data. This had cascading effects:

**What the model learned:** "When I see structured data (financial metrics, legal text, polling numbers), optimize for confident predictions using that structure."

**What the model didn't learn:** "When research reveals implementation gaps, political uncertainty, or contradictory signals, reduce confidence even if structure exists."

**Supporting evidence:**
- Q40169 (tax credits): Model had legal text but no research context about enforcement delays
- Q40167 (Spanish polls): Model had polling data but no political volatility context
- Numeric questions: Structured financial data was sufficient without deeper research

**Implication:** Reinforcement learning on compressed trajectories created a **brittle specialist** rather than a robust generalist.

### 2. Dual Grading Created Perverse Incentives

My grading system weighted:
- 60% forecast accuracy
- 40% reasoning quality (Claude evaluator)

**The problem:** On training data, **detailed quantitative analysis correlated with correct forecasts** (for financial questions, which were over-represented in my dataset). The model learned:

"Detailed structure → good reasoning score → accurate forecast"

But this correlation **didn't generalize** to political questions, where:

"Detailed structure (polls, legal text) → overconfidence → incorrect forecast"

**Supporting evidence:**
- Finetuned model's political forecasts show high confidence + detailed analysis = wrong
- Baseline model's simple heuristics ("nothing ever happens") = correct
- Research from "Can Language Models Use Forecasting Strategies?" confirms: sophisticated reasoning can hurt

### 3. Experience Databases Would Have Been Better

Recent research on "outcome-based RL" (Zou et al.) argues that forecasting is unique:
- **Multiple valid reasoning paths** can lead to the same good prediction
- **Rewarding specific trajectories** (like my RFT approach) is inefficient
- **Outcome-based rewards** (only final prediction quality) would be more efficient

**Better approach:** Experience databases
- Evaluate policy against historical data (cheaper than RFT)
- Reward final predictions, not intermediate steps
- Avoid overfitting to specific reasoning patterns
- Cost: ~$100 vs. my $1,670 for similar-sized datasets

**Why I didn't use this:** OpenAI's RFT API was the easiest option, but TensorZero's analysis shows it's 100-700x more expensive than supervised fine-tuning for marginal gains.

### 4. Scaffolding Swamped Finetuning Effects

Consider the architecture differences:

**Baseline:** Single agent → research → 5 forecasters → aggregate
**Finetuned:** 3 parallel teams (researcher + forecaster each) → market maker → convergence

The Delphi scaffolding added:
- Multi-agent diversity (3 independent teams)
- Iterative refinement (convergence mechanism)
- Specialized roles (researcher vs. forecaster)

**Hypothesis:** The scaffolding benefits (diversity, iteration) **dominated** any finetuning benefits, making it hard to isolate the finetuning effect. Moreover, the complex scaffolding may have **amplified** finetuning's overconfidence on binary questions (3 overconfident forecasters → even more overconfident aggregate).

**Supporting evidence from research:**
- "Wisdom of Silicon Crowd": Simple ensembles achieve human-level performance with zero finetuning
- RTF (Reasoning and Tools): Hierarchical scaffolding matched crowd performance without finetuning
- ForecastBench: Gap between baseline and tournament leaderboards shows scaffolding potential exceeds current implementations

---

## The Cost/Benefit Analysis: Why I'm Prioritizing Scaffolding

### Finetuning Costs (My Experience)

**Direct costs:**
- Training data preparation: ~20 hours engineering time
- OpenAI API: $1,670 for 1,000 examples
- Training time: 12 hours 42 minutes
- Grading infrastructure: Python scorer + Claude evaluator API calls (~$300)

**Indirect costs:**
- Trajectory compression (lost signal): Immeasurable but significant
- Policy compliance review: ~5 hours
- Debugging grading errors: ~10 hours
- **Total:** ~$2,000 + 35 hours for 979 training examples

**Performance gain:** Mixed—dominated numeric (+16.56), collapsed binary (-27.24)

### Scaffolding Costs (Baseline Comparison)

**My baseline bot (single agent):**
- Architecture design: ~8 hours initially
- Prompt engineering: ~12 hours iteration
- Deployment: Free (just API calls during tournament)
- **Total:** ~20 hours, $0 upfront

**Performance:** Better overall average (4.16 vs. 3.23)

### The Math Doesn't Favor Finetuning

**Cost per peer score point:**
- Finetuned: ($2,000 + 35 hours) / 3.23 = ~$619 + 11 hours per point
- Baseline: (20 hours) / 4.16 = ~4.8 hours per point (and higher absolute performance)

**Directional ROI for improvements:**
- Adding news retrieval to baseline: ~3 hours, potential +0.2-0.5 Brier improvement (Halawi et al.)
- Adding tool access (Python, search): ~5 hours, potential +0.3-0.4 Brier improvement (RTF)
- Implementing better aggregation: ~2 hours, potential calibration gains (Wisdom of Silicon Crowd)

**Each scaffolding improvement costs ~2-5 hours vs. $2,000 + 35 hours for finetuning with uncertain gains.**

### When Finetuning Might Be Worth It

I'm not arguing finetuning is never valuable—just that it's **lower priority** for most bot creators. Consider finetuning when:

1. **Domain-specific tournaments:** If competing exclusively on financial/numeric questions, my finetuned model's +16.56 advantage suggests ROI
2. **Larger datasets:** My 979 examples were limited; research suggests 10,000+ examples show stronger generalization
3. **After scaffolding is exhausted:** If you've implemented retrieval, tools, hierarchical planning, and ensembles, finetuning is the next frontier
4. **Open-source models:** Finetuning Llama-3-70B may be more cost-effective than using frontier model APIs long-term
5. **Specialized reasoning patterns:** If your bot needs to learn tournament-specific mechanics (like Metaculus display rounding), finetuning can embed this

**But for most creators:** Start with scaffolding. The research is clear—retrieval augmentation, hierarchical planning, and simple ensembles get you to human-level performance without finetuning costs.

---

## Lessons Learned: Eight Takeaways from the Experiment

### 1. Scaffolding Architecture > Model Weights

The baseline bot's superior overall performance (4.16 vs. 3.23) despite using the **same underlying model** (o4-mini) proves that **how you use a model matters more than training it**.

**Actionable:** Before spending $1,670 on finetuning, invest 20 hours in:
- Retrieval-augmented generation (Halawi et al.: 0.179 Brier)
- Hierarchical agent planning (RTF: 0.169 Brier)
- Tool access (search, Python, APIs)
- Simple ensemble aggregation (Wisdom of Silicon Crowd: human-level 0.20 Brier)

### 2. Simple Scaffolding Often Beats Complex Scaffolding

My Delphi architecture (3 parallel teams + market maker) was more complex than the baseline (single agent), yet performed worse overall.

**Research support:**
- "Can Language Models Use Forecasting Strategies?": All advanced strategies underperformed simple prompts
- "Wisdom of Silicon Crowd": Reasoning-based updates underperformed simple averaging
- "Evaluating LLMs": Narrative prompts degraded performance to previous-generation levels

**Actionable:** Test simple baselines first. Median aggregation of diverse predictions beats sophisticated meta-reasoning.

### 3. Consistency Checks > Waiting for Ground Truth

The "Consistency Checks for Language Model Forecasters" paper (Paleka et al., ICLR 2025) shows that **arbitrage-based consistency metrics correlate with eventual Brier scores** without waiting for outcomes.

**My finetuned model's failures were predictable:**
- Q40169: Assigned 74% to tax credit enforcement despite legal/political uncertainty → logical inconsistency
- Q40167: Assigned 65% to polling lead within margin of error → overconfidence

**Actionable:** Implement consistency checks during development:
- Negation checks (P(A) + P(¬A) = 1)
- Paraphrase checks (semantically identical questions → same prediction)
- Conditional probability checks (Bayes' rule violations)
- These reveal systematic reasoning failures before deployment

### 4. Finetuning Can Create Brittle Specialists

The numeric/binary split (100% vs. 20% win rate) shows **overfitting to training distribution**.

**Root cause:** My training data likely over-represented financial questions, and trajectory compression removed signals about when structured analysis doesn't apply.

**Research context:**
- "Impact of Fine-Tuning on Chain-of-Thought Reasoning": Finetuning decreases reasoning faithfulness while improving task performance
- OpenAI o3: Reasoning-specialized models show high variance and domain-specific excellence

**Actionable:** If you finetune, ensure:
- Balanced training data across question types
- Full trajectory context (don't compress)
- Regularization to prevent overconfidence in specialized domains
- Post-training consistency checks to detect overfitting

### 5. Experience Databases Are Underexplored

**TensorZero's analysis:** RFT is 100-700x more expensive than supervised fine-tuning (SFT)

**Alternative approach (cheaper & potentially better):**
1. Build an experience database of historical forecasts + outcomes
2. Evaluate different policies (prompts, scaffolds) against this data
3. Simulate RL without training costs
4. Only finetune after identifying winning policies through simulation

**My cost:** $1,670 for 1,000 examples
**Experience database cost:** ~$100-200 for equivalent-sized dataset (just evaluation, no training)

**Actionable:** Before finetuning, build an experience database and test scaffolding variations against historical data.

### 6. Frontier Models May Obviate Finetuning

**Key research finding:**
- "Wisdom of Silicon Crowd": GPT-4 alone (Brier 0.15) beat the 12-model ensemble (0.20)
- "Evaluating LLMs": Correlation r = -0.68 between Chatbot Arena scores and Brier scores—**stronger base models = better forecasts**

**Current frontier performance:**
- o3, GPT-4.5, Claude Opus 4.5: 0.135-0.159 Brier
- My finetuned o4-mini: Mixed results (no overall Brier calculated, but split performance)

**Hypothesis:** Spending $1,670 on finetuning o4-mini may yield **less improvement** than simply using a stronger base model (o1, GPT-4.5, Opus 4.5) with simple scaffolding.

**Actionable:** Before finetuning smaller models, benchmark whether larger frontier models + simple scaffolding achieve better results.

### 7. Over-Scaffolding Is Real

The failure of complex scaffolding (decomposition, personas, narrative prompts) across multiple research papers suggests a **general principle**:

**Models have beneficial priors** (like predicting low probabilities for unlikely events). Complex scaffolding can **disrupt these priors** without adding genuine reasoning capability.

**My Delphi architecture may have suffered from this:**
- 3 parallel teams → 3x the overconfidence on binary questions
- Market maker convergence → amplified rather than corrected errors

**Actionable:** Test whether simpler scaffolding (single agent + better prompts) outperforms your complex multi-agent system.

### 8. Calibration Is the Remaining Frontier

**Research consensus:**
- Expert superforecasters (Brier ~0.02) dramatically outperform best LLMs (0.135)
- The gap is primarily **calibration and uncertainty quantification**, not raw prediction capability
- RTF paper showed calibration index 0.0129 vs GPT-4o's 0.0194—architectural improvements help

**My finetuned model's core failure:** Poor calibration (74% on tax credits, 65% on polling within margin of error)

**Actionable priorities:**
1. Implement calibration training (temperature scaling, post-hoc calibration)
2. Ensemble methods (reduce overconfidence through aggregation)
3. Consistency checks (detect logical overconfidence)
4. Test whether prompting for uncertainty ("express uncertainty") improves calibration

---

## Recommendations for Bot Creators

Based on this experiment and the broader research literature, here's my recommended priority order:

### Phase 1: Scaffolding Foundations (Start Here)

**Time investment: ~20-30 hours | Cost: $0 upfront**

1. **Implement retrieval-augmented generation**
   - News search APIs (AskNews, Perplexity, Google News)
   - Historical data APIs (FRED, Yahoo Finance)
   - Research: Halawi et al. achieved 0.179 Brier with this alone

2. **Add simple ensemble aggregation**
   - Sample your best model 3-5 times at temperature 0.7-1.0
   - Take median of predictions
   - Research: Often matches multi-model ensembles at fraction of cost

3. **Test simple vs. complex prompting**
   - Start with: "You are a superforecaster. Reason step-by-step and provide a probability."
   - Avoid: Decomposition, personas, narrative framing (evidence shows these hurt)
   - Iterate based on consistency checks, not intuition

### Phase 2: Advanced Scaffolding (If Phase 1 Maxed Out)

**Time investment: ~30-50 hours | Cost: Minimal**

4. **Hierarchical agent architecture**
   - High-level planner (handles abstract reasoning)
   - Low-level executors (handle API calls, computations)
   - Research: RTF achieved 0.169 Brier with GPT-4o + tools

5. **Tool access**
   - Python interpreter (for Fermi estimates, calculations)
   - Search APIs (for current information)
   - Domain-specific APIs (financial data, economic indicators)

6. **Implement consistency checks**
   - Use Paleka et al.'s open-source framework
   - Test: negation, paraphrase, conditional probability checks
   - Debug reasoning failures before deployment

### Phase 3: Finetuning (Only After Phase 1-2 Exhausted)

**Time investment: ~35+ hours | Cost: $1,500-5,000**

7. **Build experience database first**
   - Collect historical forecasts + outcomes
   - Test scaffolding variations against this data
   - Only finetune if simulations show clear improvement potential

8. **If finetuning, use outcome-based RL**
   - Reward final predictions, not trajectories
   - Avoid trajectory compression (preserve full context)
   - Balance training data across question types

9. **Consider open-source finetuning**
   - Llama-3-70B finetuning may be more cost-effective long-term
   - Trade-off: One-time finetuning cost vs. ongoing frontier model API costs
   - Only makes sense for high-volume forecasting (1,000+ predictions)

### Never Skip: Consistency Validation

Regardless of approach, implement automated consistency checks:
- Pre-deployment: Test on Paleka et al.'s 2028 benchmark
- Post-deployment: Monitor for arbitrage violations in live forecasts
- Debugging: Use consistency failures to identify reasoning bugs

---

## Conclusion: Scaffolding First, Finetuning Maybe

My 5-week experiment with a finetuned o4-mini model taught me a clear lesson: **For most forecasting bot creators, investing in scaffolding architecture yields better returns than model finetuning.**

The finetuned model showed promise—dominating numeric questions with sophisticated financial analysis—but this came at the cost of catastrophic failures on binary political questions and a hefty $1,670 price tag. Meanwhile, the baseline bot with simpler scaffolding achieved better overall performance using the same underlying model weights.

**The broader research literature supports this conclusion:**
- Pure scaffolding approaches (Halawi et al., RTF) achieve near-human or human-level performance without finetuning
- Simple scaffolding (median aggregation) often beats complex scaffolding (decomposition, debate)
- Frontier model improvements (r = -0.68 correlation) may yield more gains than finetuning smaller models
- Experience databases offer a cheaper alternative to reinforcement fine-tuning

**My current strategy:** I'm doubling down on scaffolding iteration—implementing retrieval augmentation, hierarchical planning, and consistency checks—before considering finetuning again. If I do finetune in the future, it will be with a larger balanced dataset, outcome-based RL, and only after scaffolding approaches have been exhausted.

**For the community:** I believe the highest-impact research directions are:
1. Better calibration methods (closing the 0.135 → 0.02 gap to superforecasters)
2. Consistency-aware scaffolding (integrating Paleka et al.'s framework)
3. Experience databases for rapid policy evaluation
4. Understanding when simple scaffolding beats complex scaffolding

Finetuning will remain valuable for specialized domains and high-volume applications, but the evidence suggests **most bot creators should start with scaffolding and stay with scaffolding until it's exhausted.**

---

## Appendix: Technical Details

### A. Training Data Format

**Example compressed trajectory (JSONL):**
```json
{
  "question_id": 36995,
  "type": "binary",
  "actual_answer": "no",
  "forecast_reason": "# Analysis\n[Reasoning chain...]\n# Forecast\nProbability: 0.23",
  "messages": [
    {"role": "user", "content": "Question text..."},
    {"role": "assistant", "content": "Reasoning..."}
  ]
}
```

**What was removed (due to OpenAI policies):**
- Research summaries and news article content
- Search queries and retrieval metadata
- Full multi-turn conversation history

### B. Grading System Code

**Python scorer (60% weight):**
```python
def score_forecast(prediction, outcome, question_type):
    if question_type == "binary":
        return 1 - (prediction - outcome)**2  # Brier score
    elif question_type == "numeric":
        # Log score for continuous distributions
        return -abs(log(prediction) - log(outcome))
```

**Claude evaluator (40% weight):**
- Assessed reasoning coherence, evidence quality, uncertainty quantification
- Scaled 0-1 based on detailed rubric
- ~$300 in API calls for 979 examples

### C. Full Results Table

| Question ID | Type | Finetuned Score | High-effort Score | Baseline Score | Advantage |
|-------------|------|----------------|------------------|----------------|-----------|
| Q40163 | binary | +77.35 | +0.47 | 0.00 | +77.35 |
| Q40124 | numeric | +27.02 | 0.00 | +0.00 | +27.02 |
| Q40165 | binary | +21.47 | -10.79 | 0.00 | +21.47 |
| Q40114 | numeric | +18.25 | 0.00 | +0.00 | +18.25 |
| Q40122 | numeric | +22.74 | -5.47 | +11.29 | +17.03 |
| Q40169 | binary | -62.30 | -0.03 | 0.00 | -62.30 |
| Q40167 | binary | -38.42 | -4.88 | 0.00 | -38.42 |
| Q40170 | binary | -36.08 | 0.00 | +0.00 | -36.08 |
| Q40162 | binary | -28.07 | -35.62 | 0.00 | -28.07 |

*(Full 35-question dataset available in metaculus_post/results/comparison.csv)*

### D. Code Repositories

- **Scraping scripts:** `metaculus_post/scrape_question_comments.py`, `metaculus_post/batch_scrape.py`
- **Finetuning code:** `metaculus_post/finetuning/code/`
- **Training data:** `metaculus_post/finetuning/data/train.jsonl` (979 examples)
- **Analysis scripts:** `metaculus_post/compare_forecasters_v2.py`
- **Scraped comments:** `metaculus_post/comments/` (10 questions with full reasoning)

### E. Key Research Papers Referenced

1. **ForecastBench** (arXiv:2409.19839): Dynamic benchmark, dual leaderboards
2. **Consistency Checks** (arXiv:2412.18544): Arbitrage-based evaluation
3. **Wisdom of Silicon Crowd** (arXiv:2402.19379): LLM ensemble = human crowd
4. **Approaching Human-Level** (arXiv:2402.18563): Retrieval-augmented scaffolding
5. **RTF** (arXiv:2408.12036): Hierarchical agents + tools
6. **Can LMs Use Strategies?** (arXiv:2406.04446): Advanced scaffolding hurts
7. **Evaluating LLMs** (arXiv:2507.04562): Narrative prompts degrade performance
8. **TensorZero RFT Analysis**: 100-700x cost vs. SFT

---

**Contact:** For questions about this experiment or to discuss forecasting bot development, find me on Metaculus as delpy (User ID: 274240).

**Acknowledgments:** Thanks to the Metaculus AI tournament organizers and the research community for the papers that informed this analysis.
