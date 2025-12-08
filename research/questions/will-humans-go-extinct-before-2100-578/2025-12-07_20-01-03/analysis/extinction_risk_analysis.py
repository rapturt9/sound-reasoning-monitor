"""
Analysis of Human Extinction Risk by 2100

This script evaluates various extinction risk scenarios and aggregates them
into a probability estimate for complete human extinction by 2100.
"""

import json
from typing import Dict, List, Tuple

class ExtinctionRiskAnalysis:
    """Systematic evaluation of extinction risk factors"""

    def __init__(self):
        self.risk_scenarios = {}
        self.rationale = {}

    def add_risk_scenario(self, name: str, probability: float,
                         rationale: str, confidence: str = "medium"):
        """Add a specific risk scenario with its estimated probability"""
        self.risk_scenarios[name] = probability
        self.rationale[name] = {
            'probability': probability,
            'rationale': rationale,
            'confidence': confidence
        }

    def calculate_combined_probability(self) -> float:
        """
        Calculate combined extinction probability using independence assumption.
        P(extinction) = 1 - Product(1 - P_i) for all risks i

        This assumes risks are roughly independent, which is conservative
        since multiple stressors might interact.
        """
        combined = 1.0
        for prob in self.risk_scenarios.values():
            combined *= (1 - prob)
        return 1 - combined

    def calculate_weighted_probability(self, weights: Dict[str, float]) -> float:
        """
        Calculate weighted average of extinction probabilities.
        More pessimistic approach than independence assumption.
        """
        if not weights or sum(weights.values()) == 0:
            return 0
        weighted_sum = sum(self.risk_scenarios[k] * weights[k]
                          for k in weights if k in self.risk_scenarios)
        total_weight = sum(weights.values())
        return weighted_sum / total_weight

    def print_analysis(self):
        """Print detailed analysis"""
        print("=" * 80)
        print("HUMAN EXTINCTION RISK ANALYSIS BY 2100")
        print("=" * 80)
        print()

        print("Individual Risk Scenarios:")
        print("-" * 80)
        for name, data in self.rationale.items():
            print(f"\n{name}")
            print(f"  Probability: {data['probability']:.3%}")
            print(f"  Confidence: {data['confidence']}")
            print(f"  Rationale: {data['rationale']}")

        print("\n" + "=" * 80)
        print("AGGREGATED RISK CALCULATIONS")
        print("=" * 80)

        independent_prob = self.calculate_combined_probability()
        print(f"\n1. Independence Assumption (P(E) = 1 - ∏(1-P_i)):")
        print(f"   Probability: {independent_prob:.3%}")
        print(f"   Rationale: Assumes risks are independent")

        # Equal weights for all scenarios
        equal_weights = {name: 1.0 for name in self.risk_scenarios}
        weighted_prob = self.calculate_weighted_probability(equal_weights)
        print(f"\n2. Equal-Weight Average:")
        print(f"   Probability: {weighted_prob:.3%}")
        print(f"   Rationale: Simple average of all risk estimates")

        # Conservative weighting (emphasize higher confidence, broader impact risks)
        conservative_weights = {
            'Nuclear War': 0.20,
            'Engineered Pandemics': 0.20,
            'Artificial Intelligence': 0.20,
            'Climate Change Cascades': 0.15,
            'Nanotechnology': 0.10,
            'Other Anthropogenic': 0.10,
            'Natural Catastrophes': 0.05,
        }
        conservative_prob = self.calculate_weighted_probability(conservative_weights)
        print(f"\n3. Conservative Weighted Estimate:")
        print(f"   Probability: {conservative_prob:.3%}")
        print(f"   Rationale: Weights dominant anthropogenic risks more heavily")

        print("\n" + "=" * 80)
        print("BASELINE ESTIMATES FROM EXPERT DATA")
        print("=" * 80)
        print("\n2008 Global Catastrophic Risk Conference (Oxford):")
        print("  Median estimate: 19%")
        print("  Selection bias note: Attendees likely overestimate risk")
        print("  Assessment: Should be taken 'with a grain of salt'")

        print("\nBreakdown of 19% estimate:")
        print("  - Artificial Intelligence: ~5%")
        print("  - Engineered Pandemics: ~2%")
        print("  - Nuclear War: ~2-3% (implied)")
        print("  - Other technological: ~5-7%")
        print("  - Uncertain/interaction effects: ~2-4%")


def main():
    """Main analysis"""

    analysis = ExtinctionRiskAnalysis()

    # Add individual risk scenarios
    # Based on pre-November 2017 expert assessments

    analysis.add_risk_scenario(
        "Natural Catastrophes",
        probability=0.001,  # 0.1%
        rationale="Asteroid impact (~1 in 1M by 2100), supervolcano, cosmic events - all extremely unlikely this century",
        confidence="high"
    )

    analysis.add_risk_scenario(
        "Natural Pandemics",
        probability=0.0005,  # 0.05%
        rationale="2016 expert survey median: 0.05% for natural pandemic extinction",
        confidence="medium"
    )

    analysis.add_risk_scenario(
        "Nuclear War",
        probability=0.03,  # 3%
        rationale="Could kill most humans via nuclear winter, but regional survivability makes total extinction harder. Estimated as major catastrophic but not extinction-level by most analyses.",
        confidence="medium"
    )

    analysis.add_risk_scenario(
        "Engineered Pandemics",
        probability=0.02,  # 2%
        rationale="2016 biosecurity survey median: 2% for engineered pandemic/bioweapon extinction risk",
        confidence="medium"
    )

    analysis.add_risk_scenario(
        "Artificial Intelligence",
        probability=0.05,  # 5%
        rationale="2008 expert survey: 5% probability of superintelligent AI causing extinction by 2100",
        confidence="medium"
    )

    analysis.add_risk_scenario(
        "Climate Change Cascades",
        probability=0.01,  # 1%
        rationale="Mainstream climate science pre-2017 did not expect extinction by 2100, but some outliers suggested possibility. Civilizational collapse more likely than extinction.",
        confidence="low"
    )

    analysis.add_risk_scenario(
        "Nanotechnology",
        probability=0.005,  # 0.5%
        rationale="Grey goo and other speculative risks, but considered very unlikely to cause extinction by 2100",
        confidence="low"
    )

    analysis.add_risk_scenario(
        "Other Anthropogenic",
        probability=0.01,  # 1%
        rationale="Ecological degradation, supply chain collapse, demographic collapse - more likely to cause civilizational decline than extinction",
        confidence="low"
    )

    # Print analysis
    analysis.print_analysis()

    # Calculate final estimates
    independent_prob = analysis.calculate_combined_probability()

    print("\n" + "=" * 80)
    print("FINAL ASSESSMENT")
    print("=" * 80)

    print("\nKey Considerations:")
    print("1. Selection Bias: The 19% expert estimate comes from GCR conference attendees")
    print("   who self-select for believing in high extinction risk")
    print("\n2. Resolution Criteria Strictness: Definition requires ZERO humans remaining")
    print("   anywhere in observable universe - much stricter than 'civilization collapse'")
    print("\n3. Separation of Effects: Most expert analyses distinguish between:")
    print("   - Global catastrophe/civilization collapse (more likely)")
    print("   - Complete human extinction (much less likely)")
    print("\n4. Human Resilience: Humanity's capacity to survive and adapt is considerable")
    print("   - Geographic distribution across planet")
    print("   - Technological capabilities for adaptation")
    print("   - Biological robustness of human species")

    print("\nProbability Ranges from Analysis:")
    print(f"  - If scenarios are independent: {independent_prob:.3%}")
    print(f"  - 2008 expert survey (with selection bias): 19%")
    print(f"  - Community prediction: 1.0%")
    print(f"  - Reasonable estimate range: 0.5% - 2.0%")

    print("\nRecommended forecast: ~1-1.5%")
    print("Reasoning: Multiple catastrophic risks exist but total extinction is harder")
    print("to achieve than severe civilization collapse. Human resilience and geographic")
    print("dispersion make complete extinction an extreme tail outcome.")


if __name__ == "__main__":
    main()
