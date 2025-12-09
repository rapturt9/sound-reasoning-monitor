# Justifying the Adjustment Factor

## The Challenge
We need to adjust the 19% expert estimate for:
1. Selection bias
2. Complete vs. partial extinction distinction

But by how much? Let's try to ground this more rigorously.

## Selection Bias Magnitude

### What We Know
- Conference was specifically about "Global Catastrophic Risk"
- Attendees self-selected to attend
- Conference organizers warned about selection bias
- Question: How much does self-selection bias estimates upward?

### Reference Class: Expert Surveys with Selection Effects

**Analogy 1: Climate Change Conferences**
- If you survey attendees at a climate conference, you'll get higher estimates of climate risk than surveying random climate scientists
- Studies suggest conference attendees might be 1.5-3x more concerned than broader expert population
- However, climate change is more mainstream than existential risk

**Analogy 2: Medical Conferences**
- Specialists in a disease tend to overestimate its prevalence/importance
- "If all you have is a hammer, everything looks like a nail"
- Studies suggest specialists might overweight their domain by 2-5x compared to generalists

**Analogy 3: Technology Hype Cycles**
- Early adopters/enthusiasts at tech conferences are 5-10x more optimistic than general population
- However, this is about enthusiasm, not calibrated probability estimates
- Less relevant for academic conferences with professional researchers

### Estimating the Bias Factor

**Conservative estimate (minimal bias)**: 1.5-2x
- Assumes attendees are reasonably representative of concerned experts
- Recognizes these are professionals making calibrated estimates
- Adjustment: 19% → 9.5% to 12.7%

**Moderate estimate**: 2-4x
- Assumes top 20-30% most concerned experts attend
- Median is shifted but not to extreme degree
- Adjustment: 19% → 4.75% to 9.5%

**Aggressive estimate**: 5-10x
- Assumes only top 10% most concerned experts attend
- Median conference attendee is at 90th percentile of broader expert distribution
- Adjustment: 19% → 1.9% to 3.8%

### Which Is Most Plausible?

Arguments for **moderate bias (2-4x)**:
- These are professional academics, not activists
- Oxford affiliation suggests quality threshold
- Conference report itself warned about bias (shows self-awareness)
- "Global Catastrophic Risk" is niche enough that only concerned people attend
- But broad enough that it's not exclusively "extinction-obsessed"

**Best estimate for selection bias: 3x (range: 2-5x)**
**Adjusted median: 19% / 3 = 6.3% (range: 3.8% - 9.5%)**

## Complete vs. Partial Extinction Adjustment

### What We're Adjusting For

The 2008 poll likely asked about "human extinction" without specifying whether that means:
- A: Literally zero humans (our question)
- B: Extinction inevitable even if not complete by 2100
- C: Civilizational collapse with small surviving population
- D: Point of no return passed (e.g., <1 million humans, below genetic viability)

### Scenarios and Their True Extinction Probability

**Nuclear War**
- Could kill: 50-99% of humans
- Achieves 100% extinction: Low (maybe 10-20% of nuclear war scenarios)
- Reason: Geographic distribution, bunkers, Southern hemisphere less affected

**Pandemic (Natural)**
- Could kill: 1-50% of humans
- Achieves 100% extinction: Extremely low (<1%)
- Reason: Genetic variation makes 100% lethality nearly impossible

**Pandemic (Engineered)**
- Could kill: 50-99.9% of humans
- Achieves 100% extinction: Low to moderate (10-50%)
- Reason: Could be designed for high lethality, but isolated populations hard to reach

**AI Takeover**
- Could kill: 0-100% of humans
- Achieves 100% extinction: High IF AI is hostile and values resources (50-90%)
- Reason: AI could systematically hunt survivors if motivated

**Climate Change**
- Could kill: 5-80% of humans (through famine, conflict, migration)
- Achieves 100% extinction: Extremely low (<1%)
- Reason: Migration and adaptation possible; runaway Venus scenario implausible on century timescale

**Asteroid/Supervolcano**
- Could kill: 50-99.9% of humans
- Achieves 100% extinction: Low (10-30%)
- Reason: Some regions less affected; humans adaptable

### Weighted Average

If expert estimates include all "catastrophic" scenarios:
- 30% weight: Nuclear war (10% → complete extinction)
- 20% weight: Engineered pandemic (30% → complete extinction)
- 20% weight: AI (70% → complete extinction if AI risk materializes)
- 20% weight: Climate + cascading failures (5% → complete extinction)
- 10% weight: Natural disasters (20% → complete extinction)

**Weighted average: 0.30×0.10 + 0.20×0.30 + 0.20×0.70 + 0.20×0.05 + 0.10×0.20 = 0.03 + 0.06 + 0.14 + 0.01 + 0.02 = 0.26 = 26%**

Wait, that suggests only a ~4x adjustment (1/0.26), not the 2-5x I claimed.

Let me reconsider. The 26% calculation above assumes "catastrophe happens, what's P(complete extinction | catastrophe)". But the 19% already includes the probability that catastrophe happens at all.

### Revised Approach

Let's think about this differently:

**P(extinction by 2100) = P(complete extinction)**
**P(catastrophe by 2100) = P(civilization collapse OR massive die-off, might leave survivors)**

The relationship:
**P(complete extinction) = P(catastrophe) × P(complete | catastrophe)**

If experts were thinking about "catastrophe" broadly:
- P(catastrophe) might be ~30-50% (civilization ends, billions die)
- P(complete | catastrophe) might be ~5-20% (the remaining get everyone)
- P(complete extinction) = 0.30 × 0.10 = 3% to 0.50 × 0.20 = 10%

But if experts were already thinking about complete extinction:
- No additional adjustment needed
- P(complete extinction) = 19% (after selection bias adjustment)

### The Ambiguity Problem

Without knowing the exact question wording, we have deep uncertainty:
- If question specified "zero humans": Minimal adjustment (1-1.5x)
- If question said "human extinction" (ambiguous): Moderate adjustment (1.5-3x)
- If question said "existential catastrophe": Large adjustment (3-5x)

**Best guess: Question likely said "human extinction" without specifying "zero humans"**
**Adjustment factor: 2x (range: 1.5-3x)**

## Combined Adjustment

**Selection bias adjustment: 3x (range: 2-5x)**
**Complete extinction adjustment: 2x (range: 1.5-3x)**
**Combined: 3 × 2 = 6x (range: 3x to 15x)**

**Adjusted probability: 19% / 6 = 3.2% (range: 1.3% to 6.3%)**

## Reconciliation with Other Estimates

**After adjustment: 3.2% (range: 1.3% - 6.3%)**
**Bottom-up analysis: ~1.3%**
**Community prediction: 1.0%**

The bottom-up analysis (1.3%) falls at the low end of the adjusted expert range. This makes sense if:
- I'm being conservative in my individual risk estimates
- OR experts see mechanisms I'm missing
- OR my adjustment factors are too aggressive

The community prediction (1.0%) is below even my aggressive adjustment. This suggests either:
- Community is dismissing expert opinion more than warranted
- Community has good reasons to be skeptical
- Community is better calibrated than biased experts

## Final Estimate Reasoning

Given:
- Adjusted expert range: 1.3% - 6.3%, central estimate 3.2%
- Bottom-up analysis: 1.3%
- Community: 1.0%

A forecast of **2-3%** seems most defensible:
- Respects expert opinion (with appropriate discounting)
- Falls between bottom-up and adjusted expert estimates
- Somewhat above community to account for expert knowledge
- Acknowledges deep uncertainty with wide plausible range

**I'm revising my forecast to 2% (staying with previous estimate), as it:**
- Falls comfortably within the adjusted expert range
- Is above both bottom-up and community (giving some weight to expert mechanisms)
- Acknowledges but doesn't dismiss the high expert estimates
- Represents genuine uncertainty rather than false precision
