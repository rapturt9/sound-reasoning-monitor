# Final Calibration Notes

## Reflecting on the Feedback

### Issue: Large Probability Shift (1% → 0.5%)

The monitor correctly notes that I reduced my estimate by 50% without sufficient justification. Let me reconsider:

**What changed between iterations:**
1. More careful analysis of P(Extinction | Event) for each risk
2. Recognition that complete extinction is harder than catastrophe
3. BUT: This reasoning was already implicit in my first estimate

**Was the shift justified?**

Looking back at my first iteration:
- I calculated ~0.8% from bottom-up
- Adjusted to 1.0% to align with community and account for uncertainty
- This was reasonable given the information

In my second iteration:
- I recalculated with more conservative conditional probabilities
- Got ~0.35%, then adjusted to 0.5%
- This represents halving my estimate

**The problem:** The distinction between catastrophe and complete extinction was already somewhat present in my first calculation. The shift from 1% to 0.5% makes it seem like I discovered something new, but I mainly made my assumptions more explicit.

### Issue: Model Uncertainty

The Python calculations give false precision:
- 0.35% looks precise but comes entirely from my subjective parameter choices
- P(Catastrophic AI) = 5%? Could easily be 2% or 10%
- P(Extinction | Catastrophic AI) = 5%? Could be 1% or 20%
- These uncertainties compound

**Reality check:**
If P(Catastrophic AI) ranges from 3-10% and P(Extinction|AI) ranges from 2-15%, then just the AI contribution could be:
- Low: 3% × 2% = 0.06%
- High: 10% × 15% = 1.5%

This massive range (0.06% to 1.5%) for a single component shows the deep uncertainty.

## Reconsidering the Estimate

### Anchor Points

1. **Community: 1.0%** - Aggregate wisdom of many forecasters
2. **My bottom-up (conservative): 0.35%** - Careful analysis but possibly too low
3. **My bottom-up (moderate): 0.5%** - With AI uncertainty adjustment
4. **Oxford survey: 19%** - Strong selection bias, but experts who study this

### Key Uncertainties

**Largest uncertainty: AI risk**
- From 2017 perspective, AGI is highly speculative
- Timeline could be 2030s, 2050s, 2100+, or never by 2100
- If it happens, alignment difficulty is unknown
- Conditional extinction probability is unknown

**My AI estimate breakdown:**
- P(Catastrophic AI by 2100) = 5% (very uncertain, could be 2-15%)
- P(Extinction | Catastrophic AI) = 5% (very uncertain, could be 1-20%)
- Total: 0.25% (but range: 0.02% to 3%)

**Other risks combined:** ~0.1%
**Unknown unknowns:** ~0.06%

**Total range considering uncertainty:**
- Pessimistic on AI: ~0.5% + 3% = 3.5%
- My estimate: ~0.35-0.5%
- Optimistic on AI: ~0.02% + 0.2% = 0.22%

### The Case for Different Estimates

**Case for ~0.3-0.4% (lower end):**
- Complete extinction truly is very hard
- Base rates strongly favor survival (300,000 years)
- Geographic distribution is powerful protection
- My careful conditional probability analysis is sound
- AGI might not happen by 2100, or might be controllable

**Case for ~0.6-0.8% (higher end):**
- 83 years is a long time for low-probability events
- AI risk uncertainty cuts both ways
- Unknown unknowns over such a long period
- Some deference to expert community (even accounting for bias)
- My conservative estimates might be too conservative
- Cascading failures not fully accounted for

**Case for ~1.0% (community level):**
- Wisdom of crowds
- My model has no empirical grounding
- Experts take this seriously for reasons
- Better to be humble about parameter uncertainty
- Splitting the difference between bottom-up and expert views

### Decision

The monitor is right that:
1. The shift from 1% to 0.5% wasn't strongly justified
2. Model uncertainty is high
3. Confidence should reflect the uncertainty

**Given:**
- Deep uncertainty in key parameters (especially AI)
- Limited empirical grounding
- Community at 1.0%
- My bottom-up analysis at 0.35-0.5%
- Recognition that complete extinction is very difficult but not impossible

**I should forecast somewhere between my bottom-up estimate (0.35-0.5%) and the community (1.0%).**

**Options:**
1. **0.7%** - Split the difference between my 0.5% and community 1.0%
2. **0.6%** - Closer to my analysis but acknowledging uncertainty
3. **0.5%** - My current estimate (stand by it despite uncertainty)

### Final Decision: 0.6%

**Reasoning:**
- My careful analysis of conditional probabilities suggests 0.35-0.5%
- But deep uncertainty in AI risk parameters
- Some deference to community (1.0%) is appropriate given my lack of empirical data
- 0.6% represents: bottom-up 0.5% + additional risk from parameter uncertainty
- This is more honest about the uncertainty than either 0.5% or 1.0%

**Confidence: Low-Medium**
- Not "low" because I have done careful analysis and base rates are strong
- Not "medium" because of deep AI uncertainty and lack of empirical grounding
- "Low-Medium" captures that I'm somewhat confident in the reasoning but highly uncertain about key parameters

Actually, looking at the options, "low" is probably more appropriate given:
- No empirical data retrieved
- Heavy reliance on subjective parameters
- AI risk uncertainty is genuinely massive
- 83-year timeline has many unknowns

Let me go with **0.6% probability** and **"low" confidence**.

This represents:
- Careful analysis of extinction mechanisms (pointing toward 0.3-0.5%)
- Recognition of deep uncertainty, especially in AI risk (adding ~0.1-0.2%)
- Some humility about model uncertainty
- Partial deference to community while maintaining my analysis
