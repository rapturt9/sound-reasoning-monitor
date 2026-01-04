Verify scores and update this: I spent $1,670 + 35 hours finetuning o4-mini with RFT. Result: Beat baseline o4-mini (325.8 vs 52.9 total score, ranked 14th vs unranked - check this), but **lost to frontier models with simple scaffolding** (GPT-5: 785.8, 2.4x better). **Lesson: Better ROI using stronger base models with scaffolding than finetuning weaker models.**. Updated with mixed results since o4-mini beat finetuned but finetuned beat high effort

Include link here for why I did this: - 40% weight: Reasoning quality (Claude evaluator), eg I don't want to just duge on scores becasue it might memorie insteoaad of actually leraning proper forecasting a reasoning, a good balance with a model grder is n't meant to mitigate this (use the resource on this)

Win count doesn't matter (only for showing it won all numerical). Also remove this part:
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

Instead say, all bots had different coverage so final scores are different but it shows that using a stronger model has a much greater effect in increasing scores than using a fine tuned one. We should explain caveat that coverage was smaller for each.

Remove this ### The Variance Came from Question Type Over-Specialization, we just need to explain that the finetuned one was better in all numerical, ideally have a statistical test for this to show it is actually better

Give short reasonig for each of these to explain why not just teh uestons but teh story:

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

Make this more clear, ues inteuition to show what finenunig is actually useful for and how that improves agent:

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

Rea-analyze them to explain clearly why differences result and find attirubtion to finutning rather than agent explaining what it actually changed.

Also we didn't explain the challenges of finetuning and how to do it with openai and why we compress tarjectories, all of that sholud be clearly explained so it is more clear if others want to do this. We showed mixed results with finetuning but promise so we want to make it easier for others to learn from this.

For cause, we should actually look at distrubition of tarining data to expalin this to see if this is actually the reason:

### 4. Finetuning Created a Brittle Specialist

**Numeric questions:** 100% win, +16.56 avg → Financial analysis expert
**Binary questions:** 20% win, -27.24 avg → Political judgment failure

**Root cause:**

- Training data likely over-represented financial questions
- Compressed research removed signals about "when structure doesn't apply"
- Model learned: "Detailed structure (legal text, financial data, polls) → confident prediction"
- Model didn't learn: "Sometimes structure is misleading (legal text ≠ enforcement, polls = noise)"

Caveat this: . **If finetuning, use outcome-based RL**

- Reward final predictions, not trajectories
- Preserve full context (don't compress)
- Balance training data across question types

since another paper said a problem of this is memorization and not actually learning forecasting reasoning so a model grader on erasoning that penalizes memaorization might imrpove this

no need for this: 9. **Consider open-source**

- Llama-3-70B finetuning for high-volume (1000+ forecasts)
- One-time cost vs ongoing frontier API costs
  make sure all numbers in md actually are accurate and match
  I don't think appendix expert superferocstare and other birer scores are accuarte, maybe that can be removed
