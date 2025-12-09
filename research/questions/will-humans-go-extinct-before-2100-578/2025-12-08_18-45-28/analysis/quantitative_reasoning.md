# Quantitative Reasoning for Probability Estimate

## The Challenge
We have ONE data point: 19% median from a selection-biased expert sample (2008 Oxford conference). We need to adjust this to account for:
1. Selection bias
2. The difference between "catastrophe" and "complete extinction"
3. Time elapsed (2008 → 2017)
4. Our own uncertainty

## Framework: Decomposing the Problem

### Method 1: Adjusting the Expert Estimate

**Starting point: 19% (biased expert median)**

**Adjustment 1 - Selection Bias**
The conference attendees were those focused on catastrophic risks. How much does this bias the estimate upward?

- Extreme scenario: Only top 10% most concerned people attend → true expert median might be 1/3 to 1/5 of this
- Moderate scenario: Top 30% most concerned people attend → true median might be 1/2 of this
- Conservative scenario: Reasonably representative sample → discount by 20-30%

Without more data, let's estimate the selection bias inflates estimates by a factor of **2-5x**.

Adjusted range: **19% / 2 to 19% / 5 = 3.8% to 9.5%**

**Adjustment 2 - Catastrophe vs. Complete Extinction**
The 19% might include scenarios where civilization collapses but humans survive. The question requires ZERO survivors.

For complete extinction:
- Must kill last isolated tribes in Amazon, Papua New Guinea, etc.
- Must kill all bunker survivors
- Must achieve 100% lethality, not 99% or 99.9%

What fraction of "extinction-level" events actually achieve 100% mortality?
- Nuclear winter: Might kill 90-99% but likely leaves some survivors
- Pandemic: Very difficult to achieve 100% lethality (genetic variation, isolated populations)
- AI takeover: Could theoretically achieve 100% if AI is motivated to do so
- Asteroid: Large enough impact could do it, but very low probability in 83 years

Estimated adjustment: Complete extinction is perhaps **1/2 to 1/5** as likely as "catastrophic die-off"

Adjusted range: **3.8% / 2 to 9.5% / 5 = 1.9% to 1.9%**

Wait, let me recalculate:
- Low end: 3.8% / 5 = 0.76%
- High end: 9.5% / 2 = 4.75%

**Range after both adjustments: 0.8% to 4.8%**

### Method 2: Bottom-Up Risk Assessment

**Major extinction-capable threats over 83 years:**

1. **Nuclear War Leading to Complete Extinction**: 0.1% - 0.5%
   - Probability of major nuclear war: ~2-10% over 83 years
   - Probability complete extinction given nuclear war: ~1-10%
   - Combined: ~0.02% - 1%
   - Estimate: 0.3%

2. **Engineered Pandemic with 100% Lethality**: 0.05% - 0.3%
   - Technology increasingly capable
   - Requires both creation AND escape AND 100% lethality
   - Estimate: 0.15%

3. **Hostile Superintelligent AI**: 0.1% - 1%
   - Uncertain if achievable by 2100
   - If achieved, uncertain if hostile
   - If hostile, could potentially achieve complete extinction
   - Highest uncertainty category
   - Estimate: 0.5%

4. **Natural Pandemic**: 0.01% - 0.05%
   - No natural pathogen has ever come close to 100% lethality in humans
   - Estimate: 0.02%

5. **Asteroid/Comet Impact**: 0.01% - 0.05%
   - Extinction-level impacts extremely rare on 83-year timescale
   - Estimate: 0.02%

6. **Unknown Unknowns**: 0.1% - 0.5%
   - Novel threats we haven't anticipated
   - Estimate: 0.3%

**Summing independent risks (approximately): 0.3% + 0.15% + 0.5% + 0.02% + 0.02% + 0.3% = 1.29%**

Note: These aren't perfectly independent (e.g., nuclear war could enable pandemic), but double-counting is partially offset by omitted compound scenarios.

### Method 3: Reference Class Forecasting

**Species extinction base rates:**
- Most species eventually go extinct
- But timescale is typically millions of years
- 83 years is 0.00008% of 100 million years

However, humans are different:
- Technologically advanced (cuts both ways - creates new risks but also new survival tools)
- Globally distributed
- Highly adaptable
- Large population

**Reference: Species with >1 billion individuals, globally distributed**
- No good historical precedent
- Humans might be in a unique reference class

This method provides limited guidance given the uniqueness of the situation.

## Synthesizing the Estimates

**Method 1 (Adjusted expert estimate)**: 0.8% - 4.8%, midpoint ~2.5%
**Method 2 (Bottom-up risks)**: ~1.3%
**Community prediction**: 1.0%

### Reconciling the Range

The bottom-up approach (1.3%) and community prediction (1.0%) are quite close. The adjusted expert estimate has a wider range but overlaps.

**Key considerations for final estimate:**

1. **Expert estimates deserve weight**: Even with selection bias, these are people who have thought deeply about the topic. Completely dismissing 19% → 1% requires strong justification.

2. **Complete extinction is much harder than catastrophe**: This is the strongest adjustment factor. Most scenarios that kill 90-99% of humanity leave survivors.

3. **83 years is a long time**: Multiple risks could materialize and potentially compound.

4. **Deep uncertainty**: We don't know what we don't know, especially about AI and future technologies.

## Final Probability Estimate: 2%

**Reasoning:**
- Takes seriously the expert estimates but adjusts for clear selection bias
- Recognizes the high bar for complete extinction
- Slightly above the community 1% to account for:
  - Genuine existential risks (especially AI uncertainty over 83 years)
  - Possibility of compounding catastrophes
  - Unknown unknowns
- Slightly below the bottom-up midpoint to account for:
  - Overlap/dependence between risks not fully captured
  - Human resilience and adaptability
  - The extreme difficulty of achieving 100% vs 99% mortality

**Confidence: Medium-Low**
- Limited evidence (single biased data point)
- Deep uncertainty about future technologies
- Wide range of plausible estimates (0.5% - 5%)
- 2% represents middle of plausible range
