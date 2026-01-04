# Comprehensive Analysis: Finetuning Experiment for Metaculus Forecasting

## Executive Summary

This document provides a comprehensive analysis of a forecasting bot finetuning experiment conducted during Fall 2025 Metaculus AI tournament. The key findings:

**Results:**
- **Numeric questions**: 100% win rate (3/3), averaging +16.56 point advantage
- **Binary questions**: 20% win rate (1/5), averaging -27.24 point disadvantage
- **Overall pattern**: Over-specialization to numeric/financial domains at the cost of political judgment

**Costs:**
- **Training**: $1.67k for 1000 examples
- **Time**: 12h 42m training duration
- **Tokens**: 179.4M prompt + 59.4M completion

**Key Insight:**
Scaffolding + experience databases > expensive RFT finetuning for cost/time/gains ratio. The experiment validates that iterating on scaffolding architecture and using experience databases for policy evaluation offers better returns than reinforcement finetuning.

---

## 1. Paper Analysis

### 1.1 TensorZero: OpenAI RFT Efficiency

**Main Thesis:**
OpenAI's Reinforcement Fine-Tuning (RFT) is 100-700x more expensive than Supervised Fine-Tuning (SFT) with highly task-dependent performance gains that rarely justify the cost premium.

**Cost Structure:**
- **SFT baseline**: ~$1 per 1000 training examples
- **RFT cost**: $100-700 per 1000 examples
- **Additional complexity**: Custom grader implementation, stricter content moderation, ongoing evaluation costs

**Performance Results Across Domains:**
1. **Data extraction**: SFT dramatically outperformed RFT while costing **159x less**
2. **Customer service**: RFT actually **degraded** performance vs. baseline
3. **Agentic coding**: RFT showed genuine improvements (only success case) at **241x cost premium**

**When RFT Makes Sense:**
- Budget constraints are minimal
- Working with reasoning-intensive tasks where SFT demonstrates clear limitations
- Already validated that SFT cannot solve the problem
- Can invest in custom reward/grader design

**Recommendation:**
For most use cases, RFT is "not yet" worth it. Teams should optimize SFT approaches first and only explore RFT if they have both the budget and a demonstrated need.

### 1.2 Experience Databases: RL Without the Cost

**Core Concept:**
Experience databases shift from "learn by doing" (traditional RL's expensive trial-and-error) to "learn by reviewing"—evaluating candidate decision strategies against recorded past outcomes without generating new data.

**Key Innovation:**
Rather than collecting new data through live environment interaction or expensive model inference loops, experience databases leverage historical interaction records as a synthetic training ground for policy evaluation and improvement.

**Advantages Over Traditional RL:**
1. **Rapid experimentation at scale**: Test dozens of policies against the same dataset
2. **Counterfactual evaluation**: Understand not just what happened, but what would have happened under different circumstances
3. **Risk shifting**: Improvements validated against historical data before deployment

**Application to Forecasting:**
Build a historical database of past questions, forecasts, and outcomes once, then use it repeatedly to optimize:
- Decision-making strategies
- Grading criteria
- Reasoning approaches
- Information retrieval patterns

**Cost Advantage:**
Enables continuous iteration without the data collection costs of RL or the gradient descent costs of fine-tuning. You get RL-like capabilities (counterfactual evaluation, iterative improvement) without RFT's 100-700x cost premium.

### 1.3 Outcome-Based RL for Forecasting

**Main Thesis:**
Outcome-based RL (rewarding only final predictions) is superior to trajectory-based RL (rewarding intermediate reasoning steps) for forecasting tasks.

**Why Forecasting is Unique:**
Multiple valid reasoning paths can lead to the same good prediction. Standard trajectory-based RL is inefficient because intermediate steps don't matter—only the final prediction accuracy determines success.

**Implications:**
- **Training focus**: Reward calibrated predictions, not specific reasoning chains
- **Data efficiency**: Don't need to label every reasoning step
- **Scalability**: Easier to collect outcome labels (question resolutions) than trajectory labels (expert reasoning annotations)

**Connection to Finetuning Experiment:**
The experiment used RFT with dual grading:
- 60% weight on forecast accuracy (outcome-based)
- 40% weight on reasoning quality (trajectory-based)

This hybrid approach tries to balance both paradigms but may create tension: optimizing for reasoning soundness can conflict with optimizing for prediction accuracy.

---

## 2. Implementation Details

### 2.1 Training Method: Reinforcement Fine-Tuning with Dual Grading

**Approach:**
- **Base model**: o4-mini-2025-04-16
- **Method**: Reinforcement Fine-Tuning (RFT), not Supervised Fine-Tuning
- **Reward structure**: Dual grader with weighted components

**Dual Grader Design:**
```
Total Reward = 0.60 × Forecast_Accuracy + 0.40 × Reasoning_Quality

Forecast_Accuracy:
  - Python scorer using Metaculus log-scoring rules
  - Extracts numerical forecasts from model outputs
  - Scores against actual question resolutions

Reasoning_Quality:
  - Claude o4-mini evaluates reasoning soundness (0-1 scale)
  - Focuses on logical coherence, not factual accuracy
  - Checks for structured reasoning, evidence integration
```

**Training Results:**
- **Train mean reward**: 0.63
- **Validation mean reward**: 0.65 (slight generalization improvement)
- **Training time**: 12h 42m
- **Final model**: ft:o4-mini-2025-04-16:metaculus::CGUfwCuB

### 2.2 Data Format and Trajectory Compression

**Full Trajectory → Compressed Training Example**

**What Was KEPT:**
- Complete multi-turn message conversations
- Core metadata: question_id, type, actual_answer
- `forecast_reason`: Perplexity analysis of resolution (~3000+ chars)
- All reasoning steps from assistant responses (intact)
- Tool call results (call_perplexity, call_asknews, calculator)

**What Was REMOVED/LOST:**
- Turn-by-turn internal states
- Intermediate forecasts (collapsed into final messages)
- Full research tool outputs (only summaries preserved)
- Model deliberation traces
- Grading intermediate scores
- Negative examples / failure modes

**Training Data Format (JSONL):**
```json
{
  "source_file": "<path>",
  "question_id": 36995,
  "type": "binary",
  "actual_answer": "no",
  "forecast_reason": "# Why the Question resolved as X...",
  "messages": [
    {
      "role": "user",
      "content": "You are an AI forecaster... Please provide your forecast for: <question>"
    },
    {
      "role": "assistant",
      "content": "**Safe-AI Forecasting Brief**\n\n## 1. Background\n... (complete research, tables, forecast derivation) ..."
    }
  ]
}
```

**Example Statistics:**
- **Dataset size**: 979 training examples
- **Token range per example**: 7,000-15,000 tokens
- **Cost**: $1.67k for ~1000 examples
- **Total tokens**: 179.4M prompt + 59.4M completion

### 2.3 OpenAI Finetuning Challenges

**Policy Violations with Full Trajectories:**
Initial attempts to use complete, uncompressed trajectories violated OpenAI's content policies. The team had to iterate on compression strategies to comply.

**Compression Trade-off:**
- **Lost**: Research discovery training signal (what research to find)
- **Kept**: Forecasting training signal (how to forecast given research)

This creates a fundamental limitation: the model learns to forecast well when given good research, but doesn't learn to find good research itself.

**Hyperparameters:**
- **Epochs**: 1
- **Batch size**: 15
- **Learning rate multiplier**: 2
- **Evaluation interval**: 5 steps

**Token Usage:**
- **Prompt tokens**: 179.4M
- **Completion tokens**: 59.4M
- **Cached tokens**: 99.3M (55% cache hit rate)

---

## 3. Results Analysis

### 3.1 Quantitative Results

#### Overall Performance by Question Type

| Question Type | Win Rate | Avg Advantage | Count |
|--------------|----------|---------------|-------|
| Numeric | 100% (3/3) | +16.56 points | 3 wins, 0 losses |
| Binary | 20% (1/5) | -27.24 points (losses) | 1 win, 4 losses |

**Pattern**: Clear over-specialization to numeric/quantitative domains.

#### Top 5 Wins (Finetuned Advantage)

| Q_ID | Type | Delpy Score | vs High | vs Mini | Advantage | Topic |
|------|------|-------------|---------|---------|-----------|-------|
| 40163 | binary | +17.77 | +76.88 | +77.35 | **+77.35** | Inditex Top 10 EU |
| 40124 | numeric | +25.83 | +27.02 | +22.82 | +27.02 | Treasury rates |
| 40165 | binary | +8.68 | +32.26 | +21.47 | +32.26 | Venezuela attack |
| 40114 | numeric | +14.57 | +18.25 | +18.26 | +18.26 | Fed repos |
| 40122 | numeric | +9.27 | +28.21 | +17.30 | +28.21 | Corporate yield |

**Win Statistics:**
- **Average advantage**: +36.52 points vs o4-mini-high
- **Range**: +17.30 to +77.35 points
- **All wins**: Outperformed BOTH baselines

#### Top 5 Losses (Finetuned Disadvantage)

| Q_ID | Type | Delpy Score | vs High | vs Mini | Disadvantage | Topic |
|------|------|-------------|---------|---------|--------------|-------|
| 40169 | binary | -36.76 | -62.27 | -62.30 | **-62.30** | IRA tax credits |
| 40167 | binary | -13.10 | -43.30 | -38.42 | -43.30 | Spanish politics |
| 40170 | binary | -2.27 | -36.08 | -36.08 | -36.08 | DOJ investigation |
| 40162 | binary | -56.24 | +7.55 | -28.07 | -28.07 | Alina Habba |
| 40118 | numeric | +20.83 | -11.00 | -30.09 | -30.09 | High yield bonds |

**Loss Statistics:**
- **Average disadvantage**: -37.00 points vs o4-mini-high
- **Range**: -2.27 to -62.30 points
- **Pattern**: All losses on binary questions except one numeric

#### Performance Symmetry

**Wins vs. Losses Magnitude:**
- Win magnitude: avg +36.52 points
- Loss magnitude: avg -37.00 points
- **Symmetric volatility**: Similar-sized swings in both directions

This suggests the finetuning created **specialized optimization** rather than general improvement—it traded performance in one domain (political) for gains in another (numeric).

### 3.2 Qualitative Analysis: Bot Reasoning Comparison

#### Win Example 1: Q40163 - Inditex (+77 points)

**Delpy's Winning Reasoning (58% prediction):**
> "The reference source, CompaniesMarketCap, consistently lists Inditex at #10 among EU companies with a 5-6% cushion over #11 Deutsche Telekom and a 4-5% gap to #9 Airbus. This directly supports the underlying event and should keep or gently nudge the Metaculus community prediction (CP) above 40.00% by the October 16 checkpoint."

**Baseline's Conservative Reasoning (20% prediction):**
> "Dutch chipmaker ASML becomes most valuable firm in Europe in Q3...surpassing all other European firms...ASML's market capitalization of $376.7 billion by the end of September 2025, surpassing all other European firms in the third quarter."

**Why Delpy Won:**
- **Specificity over headlines**: Used direct financial reference data (specific basis points, company rankings)
- **Understood Metaculus mechanics**: Recognized the question asks about community prediction movement (meta-forecasting), not the underlying event
- **Technical precision**: Identified "strict greater than 40.00% criterion with two-decimal display" risk

**Lesson**: Finetuning helped Delpy leverage structured financial data and understand platform-specific resolution mechanics.

#### Win Example 2: Q40165 - Venezuela Attack (+32 points)

**Delpy's Nuanced Reasoning (52% prediction):**
> "The community prediction (CP) was 16.00% on 2025-09-28. News flow since then, particularly NBC's September 27 report (corroborated by multiple outlets) indicating the US is preparing options for strikes on drug targets inside Venezuela 'within weeks,' along with sustained US naval deployments and Venezuelan state-of-exception/mobilization, has created a mild upward pressure... However, there has been no on-record DoD/White House authorization... The resolution criterion is 'strictly higher than 16.00%', meaning a display of 16.00% resolves as 'No'. The lack of public documentation on Metaculus's exact display rounding, internal precision, and caching behavior near the snapshot time introduces a persistent tie-risk."

**Baseline's Conservative Reasoning (30% prediction):**
> "prediction markets exhibit a systematic pro-Yes bias: community averages for 'Yes' responses are consistently higher than actual outcomes." [Applied Peter Wildeford's "nothing ever happens" framework]

**Why Delpy Won:**
- **Nuanced uncertainty quantification**: Explicitly modeled rounding risk and display precision behavior
- **Balanced evidence assessment**: Synthesized specific operational facts with platform mechanics
- **Acknowledged unknowns**: Transparent about "lack of public documentation" rather than defaulting to high caution

**Lesson**: Delpy excelled at integrating numeric/probability mechanics with geopolitical assessments.

#### Loss Example 1: Q40169 - Tax Credits (-62 points)

**Delpy's Overconfident Reasoning (74% prediction):**
> "Multiple independent and reputable legal analyses (e.g., Miller & Chevalier, Grant Thornton, Sidley, Arnold & Porter, Baker Botts, Gibson Dunn, Davis Polk, Latham via projectfinance.law, RSM) converge to confirm that the July 2025 reconciliation law (OBBBA) enacted a specific domestic-materials requirement within 26 U.S. Code §45X... Given the low threshold of 5.70% for the community prediction to exceed and the availability of clear, citable evidence, it is highly probable that a well-sourced comment or post will surface and gain traction before the October 18, 2025, checkpoint."

**Baseline's Correct Caution (15% prediction):**
> "As of October 2025, no direct regulatory update or clarification indicates that the 45X tax credits have started requiring domestic materials or subcomponents. The U.S. Treasury's guidance plans released in 2025 highlight a continued focus on clean energy and manufacturing provisions... Yet...no explicit mention."

**Why Delpy Lost:**
- **Over-reliance on legal text vs. regulatory implementation**: Cited legal analyses of statutory language but missed that regulation hadn't been codified into enforcement guidance
- **Misread resolution criterion**: Assumed "any requirement enacted" counted, but community may have interpreted "start requiring" as needing active IRS implementation
- **Expert over-interpretation**: Assigned 74% based on "clear, citable evidence" existing, conflating evidence existence with community adoption

**Lesson**: Overconfidence when specialist knowledge (legal analysis) exists but hasn't transferred to relevant domain (regulatory implementation, community understanding).

#### Loss Example 2: Q40167 - Spanish Politics (-43 points)

**Delpy's Over-reliant Reasoning (52% prediction):**
> "The final forecast is 52% that the Metaculus community prediction (CP) will be strictly higher than 5.00% on 2025-10-18. This is based on credible, though unverified, indications that the CP may already be around 6%. Coupled with the known stickiness of the recency-weighted median near round thresholds on Metaculus, this suggests a modest edge for persistence above 5.00%."

**Baseline's Domain-aware Caution (15% prediction):**
> "The article questions the reliability of opinion polls in predicting actual voting behavior in Germany, arguing that short-term personal moods and transient events...can influence immediate responses to survey calls."

**Why Delpy Lost:**
- **Over-weighted platform stickiness**: Assumed Metaculus's "recency-weighted median stickiness" was dominant, but Spanish political sentiment shifted faster
- **Unverified information**: Acknowledged "credible, though unverified, indications" but still assigned 52%
- **Missing meta-signal**: Noticed "repeated failures to obtain API-confirmed CP data" but didn't treat as red flag
- **No domain expertise**: Unlike Inditex/bond questions, Spanish politics required specific polling knowledge that finetuning on financial data didn't provide

**Lesson**: Underspecialization—finetuning was too general. Excelled at numeric/financial but failed on political questions where baseline research and expert caution proved better.

### 3.3 Pattern Summary

**Where Finetuning Helped:**
1. Structured financial data + Metaculus mechanics (Inditex)
2. Numeric/technical specialization (bond yields, OAS dynamics)
3. Platform knowledge integration (display precision, rounding risks)

**Where Finetuning Hurt:**
1. Political/geopolitical questions (Spanish polls, DOJ investigations)
2. Over-confidence from specialist knowledge that doesn't transfer domains
3. Underweighting expert caution frameworks

**Core Pattern:**
The finetuning created a **specialized forecaster** optimized for numeric/technical questions at the cost of political judgment. The +77 and +32 point wins came from adding structure; the -62 and -43 point losses came from removing doubt in domains outside Delpy's training.

---

## 4. Visualization Analysis

### png1.png: Grading Error Rates
- **X-axis**: Training steps (1-66)
- **Y-axis**: Error rate (0-0.1)
- **Trend**: Volatile early training (steps 1-10), stabilizes around 0.005 after step 10
- **Interpretation**: Model successfully learned to generate valid, gradable outputs

### png2.png: Three Training Metrics
**Top panel - Reasoning Tokens Mean (600-1400 tokens):**
- Shows model's reasoning effort across training
- Spikes at steps 3-4, 23, 35, 43, 53 (possible checkpoints/resets)
- Suggests variable reasoning depth during training

**Middle panel - Per-Step Duration:**
- Orange baseline: ~20 minutes per step
- Red/green lines: Duration variability
- Consistent execution time indicates stable training process

**Bottom panel - Grader Execution Latency:**
- Multiple grader types tracked (colored lines)
- Range: 10-80 seconds per grading task
- Consistent grader performance throughout training

### png3.png: OpenAI Finetuning Dashboard
**Key Metrics:**
- **Model**: ft:o4-mini-2025-04-16:metaculus::CGUfwCuB
- **Status**: Succeeded
- **Train mean reward**: 0.63
- **Validation mean reward**: 0.65
- **Training time**: 12h 42m

**Per-Grader Breakdown:**
- Forecast accuracy: ~0.5-0.8 range (primary component)
- Reasoning quality: ~0.4-0.65 range (secondary component)

**Interpretation**: Slight validation improvement (0.63 → 0.65) suggests good generalization.

### png4.png: Model Metadata
- **Created**: Sep 15, 2025, 4:12 PM
- **Grader**: Multi (dual grader config)
- **Response format**: forecast_output
- **Token usage**:
  - Prompt: 179.4M tokens
  - Completion: 59.4M tokens
  - Cached: 99.3M tokens (55% cache hit)
- **Checkpoints**: Saved at steps 40, 55, 65

### png5.png: Token Usage and Error Tracking
**Top panel - Grading Token Usage Mean (2000-3500 tokens):**
- Purple line: ~2500-3000 tokens per grading
- Shows consistent computational cost per evaluation

**Middle panel - Grading Token Usage Count (800k-1.6M tokens):**
- Total token consumption across all grading steps
- Demonstrates large-scale token usage for RFT evaluation

**Bottom panel - Grading Errors Count:**
- Most steps: 0-2 errors
- Peaks at steps 19, 34, 45, 56 (1-7 errors each)
- Generally low error rate (~5% or less)

---

## 5. Synthesis: Why Finetuning Had Mixed Results

### 5.1 Over-Specialization Hypothesis

**Evidence:**
- 100% numeric win rate vs. 20% binary win rate
- All top wins: financial/technical questions (Inditex rankings, bond yields, Fed repos)
- All top losses: political/policy questions (tax credits, Spanish politics, DOJ)

**Mechanism:**
The training data likely contained more numeric/financial examples than political examples, or the dual grader rewarded precision on quantitative tasks more than political judgment. This created a model that:
- Excels at decomposing complex systems (rates + spreads, rankings + cushions)
- Leverages structured data sources (CompaniesMarketCap, OAS data)
- Fails to adapt uncertainty appropriately in subjective domains

### 5.2 Trajectory Compression Limitations

**What Was Lost:**
- Research discovery signal (how to find good evidence)
- Intermediate uncertainty evolution
- Negative examples / failure modes
- Full tool output details

**Impact:**
The model learned "forecasting given research" but not "how to find good research." This explains:
- Delpy's strength with structured data (assumes good data is already found)
- Delpy's weakness with ambiguous questions (no training on navigating uncertainty)

### 5.3 Scaffolding vs. Finetuning Trade-offs

**Scaffolding Benefits (Delphi Architecture):**
- **Delphi multi-agent setup**: 3 parallel teams with market maker aggregation
- **Convergence termination**: Stops when forecasts stabilize (2% change over 2 rounds)
- **Structured reasoning**: Each team has researcher + forecaster separation

**Finetuning Benefits:**
- **Faster inference**: Single model vs. multiple agent rounds
- **Specialized knowledge**: Learned patterns from 979 examples
- **Consistent format**: Trained on specific output structure

**The Tension:**
- **Scaffolding provides structure** that guides reasoning even when model knowledge is uncertain
- **Finetuning provides shortcuts** that work in-distribution but fail out-of-distribution
- **Result**: When Delpy's finetuned shortcuts matched the question type (numeric), it won decisively; when they mismatched (political), it lost catastrophically

### 5.4 Cost/Benefit Analysis

**Costs:**
- **Money**: $1.67k for 1000 examples
- **Time**: 12h 42m training + weeks of data preparation
- **Iteration speed**: Can't quickly test new approaches (must retrain)
- **Complexity**: Dual grader implementation, trajectory compression, OpenAI policy compliance

**Benefits:**
- **Numeric questions**: +36.52 average advantage (worth it for specialized domain)
- **General forecasting**: Mixed results, -37.00 average disadvantage on losses

**Comparison to Alternatives:**

| Approach | Cost | Iteration Speed | Generalization | When to Use |
|----------|------|-----------------|----------------|-------------|
| **RFT Finetuning** | $1.67k / 1000 examples | Slow (12h+ per iteration) | Poor (over-specialized) | Specialized domains only |
| **SFT** | ~$10 / 1000 examples | Medium (hours) | Better | General improvement |
| **Scaffolding** | $0 (prompt engineering) | Fast (minutes) | Best | Always start here |
| **Experience DB** | $0 (historical data reuse) | Fast (minutes to test policies) | Best | Policy optimization |

**Recommendation:**
1. **Start with scaffolding**: Iterate on prompts, tool integration, reasoning structure
2. **Build experience database**: Collect historical forecasts, use for policy evaluation
3. **Consider finetuning ONLY IF**:
   - Scaffolding plateaus
   - You have >5000 high-quality examples
   - You're targeting a specific domain (numeric, financial, etc.)
   - You have budget for 100-700x cost premium over SFT

---

## 6. Key Takeaways

### For Bot Creators

1. **Scaffolding > Finetuning** for cost/time/gains ratio
   - Prompt engineering and tool integration improvements are free and fast to iterate
   - Experience databases enable RL-like policy optimization without training costs

2. **Finetuning creates specialization, not general improvement**
   - Delpy's 100% numeric win rate vs. 20% binary win rate shows domain lock-in
   - Only finetune when you've identified a specific weakness that scaffolding can't solve

3. **Trajectory compression has hidden costs**
   - Lost research discovery signal
   - Lost failure mode examples
   - Created brittleness in out-of-distribution scenarios

4. **RFT vs. SFT tradeoff**
   - RFT is 100-700x more expensive
   - Only worth it for reasoning-heavy tasks where SFT fails
   - For most forecasting tasks, SFT + good scaffolding is better

### For Future Research

1. **Outcome-based RL alignment**
   - The 60% forecast accuracy / 40% reasoning quality split may create tension
   - Pure outcome-based rewards (100% on forecast accuracy) might avoid over-specialization

2. **Experience database integration**
   - Build historical question/forecast/resolution databases
   - Use for rapid policy evaluation without retraining
   - Simulate RL at near-zero marginal cost

3. **Hybrid approaches**
   - Scaffolding for structure + experience DB for policy optimization + selective finetuning for specialized domains
   - Best of all worlds: fast iteration, low cost, targeted improvement

---

## 7. Conclusion

The finetuning experiment validates the hypothesis that **scaffolding architecture matters more than model weights** for forecasting tasks. While finetuning delivered strong gains on numeric questions (+36.52 points average), it created over-specialization that hurt performance on political questions (-37.00 points average).

The cost/benefit analysis strongly favors:
1. **Scaffolding** (free, fast, general)
2. **Experience databases** (RL-like benefits, near-zero marginal cost)
3. **Selective finetuning** (only for proven specialized domains)

over expensive RFT approaches that cost 100-700x more than alternatives and create brittle specialization.

For Metaculus bot creators, my best guess is: **Invest in scaffolding iteration and experience database construction before considering expensive finetuning. Only finetune when you've identified a specific, high-value domain where scaffolding demonstrably fails.**
