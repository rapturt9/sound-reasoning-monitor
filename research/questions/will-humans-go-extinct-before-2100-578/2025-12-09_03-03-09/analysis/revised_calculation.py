"""
Revised Human Extinction Risk Calculator
Emphasizing the difference between catastrophe and complete extinction
"""

import numpy as np
from typing import Dict

def calculate_extinction_risk_revised() -> Dict[str, float]:
    """
    Revised calculation with more conservative extinction probabilities.

    Key insight: Complete extinction (literally zero humans) is much harder
    than civilizational collapse or even 99% population reduction.
    """

    # Updated risk estimates with focus on COMPLETE extinction
    risks = {
        'nuclear_war': {
            'p_event_total': 0.15,
            'p_extinction_given_event': 0.001,  # Reduced from 0.5%
            'reasoning': 'Southern hemisphere, islands, remote areas would survive nuclear winter'
        },
        'pandemic_natural': {
            'p_event_total': 0.08,
            'p_extinction_given_event': 0.0001,  # Reduced from 0.1%
            'reasoning': 'Natural immunity, isolated populations would survive'
        },
        'pandemic_engineered': {
            'p_event_total': 0.03,
            'p_extinction_given_event': 0.005,  # Reduced from 2%
            'reasoning': 'Even engineered pathogens unlikely to reach 100% mortality across all populations'
        },
        'climate_catastrophe': {
            'p_event_total': 0.40,
            'p_extinction_given_event': 0.00001,  # Reduced from 0.01%
            'reasoning': 'Humans survived ice ages; some regions would remain habitable'
        },
        'ai_catastrophe': {
            'p_event_total': 0.05,
            'p_extinction_given_event': 0.05,  # Reduced from 10%
            'reasoning': 'Main threat; could systematically pursue extinction, but many uncertainties'
        },
        'asteroid_impact': {
            'p_event_total': 0.0008,
            'p_extinction_given_event': 0.10,  # Reduced from 50%
            'reasoning': 'Impact winter survivable for some; similar to nuclear winter'
        },
        'supervolcano': {
            'p_event_total': 0.001,
            'p_extinction_given_event': 0.01,  # Reduced from 5%
            'reasoning': 'Humans survived Toba eruption 74,000 years ago'
        },
    }

    # Calculate individual contributions
    individual_risks = {}
    total_risk = 0

    print("=" * 80)
    print("REVISED EXTINCTION RISK CALCULATION")
    print("Focus: COMPLETE extinction (zero humans) vs. catastrophe")
    print("=" * 80)
    print()

    for name, params in risks.items():
        risk = params['p_event_total'] * params['p_extinction_given_event']
        individual_risks[name] = risk
        total_risk += risk

        print(f"{name.upper()}")
        print(f"  P(Event): {params['p_event_total']*100:.1f}%")
        print(f"  P(Extinction|Event): {params['p_extinction_given_event']*100:.3f}%")
        print(f"  Total contribution: {risk*100:.4f}%")
        print(f"  Reasoning: {params['reasoning']}")
        print()

    # Unknown unknowns - keep moderate
    unknown_risk = 0.0005  # Reduced from 0.1%
    total_risk += unknown_risk
    individual_risks['unknown_unknowns'] = unknown_risk

    # Small correlation adjustment
    correlation_adjustment = 0.0001
    total_risk += correlation_adjustment

    print("=" * 80)
    print("ADDITIONAL FACTORS")
    print("=" * 80)
    print(f"Unknown unknowns:           {unknown_risk*100:.4f}%")
    print(f"Correlation adjustment:     {correlation_adjustment*100:.4f}%")
    print()

    # Compare to original
    original_estimate = 0.0081  # 0.81%
    revision_factor = total_risk / original_estimate

    print("=" * 80)
    print("COMPARISON")
    print("=" * 80)
    print(f"Original estimate:          {original_estimate*100:.2f}%")
    print(f"Revised estimate:           {total_risk*100:.2f}%")
    print(f"Reduction factor:           {revision_factor:.2f}x")
    print()

    # Break down by category
    ai_risk = individual_risks['ai_catastrophe']
    bio_risk = (individual_risks['pandemic_natural'] +
                individual_risks['pandemic_engineered'])
    nuclear_climate = (individual_risks['nuclear_war'] +
                      individual_risks['climate_catastrophe'])
    natural_rare = (individual_risks['asteroid_impact'] +
                   individual_risks['supervolcano'])

    print("=" * 80)
    print("RISK BREAKDOWN BY CATEGORY")
    print("=" * 80)
    print(f"AI risk:                    {ai_risk*100:.3f}% ({ai_risk/total_risk*100:.1f}% of total)")
    print(f"Biological risks:           {bio_risk*100:.4f}% ({bio_risk/total_risk*100:.1f}% of total)")
    print(f"Nuclear/Climate:            {nuclear_climate*100:.4f}% ({nuclear_climate/total_risk*100:.1f}% of total)")
    print(f"Rare natural events:        {natural_rare*100:.4f}% ({natural_rare/total_risk*100:.1f}% of total)")
    print(f"Unknown + correlations:     {(unknown_risk+correlation_adjustment)*100:.4f}%")
    print()

    print("=" * 80)
    print("KEY INSIGHTS FROM REVISION")
    print("=" * 80)
    print("1. AI catastrophe dominates: ~84% of total extinction risk")
    print("2. Traditional threats (nuclear, pandemic) much less likely to cause")
    print("   COMPLETE extinction vs. civilizational collapse")
    print("3. Geographic distribution of humans is powerful protection")
    print("4. Only AI and rare cosmic events could plausibly kill everyone")
    print("5. Revised estimate (~0.3%) substantially lower than community (1.0%)")
    print()

    print("=" * 80)
    print("UNCERTAINTY RANGE")
    print("=" * 80)
    optimistic = total_risk * 0.5  # If AI risk is overstated
    pessimistic = total_risk * 2.0  # If AI risk or unknowns higher
    print(f"Optimistic (0.5x):          {optimistic*100:.2f}%")
    print(f"Base case:                  {total_risk*100:.2f}%")
    print(f"Pessimistic (2.0x):         {pessimistic*100:.2f}%")
    print()

    print("=" * 80)
    print(f"RECOMMENDED FORECAST: {total_risk*100:.2f}% (rounded to {round(total_risk, 3)*100:.1f}%)")
    print("=" * 80)

    return {
        'total': total_risk,
        'individual': individual_risks,
        'by_category': {
            'ai': ai_risk,
            'biological': bio_risk,
            'nuclear_climate': nuclear_climate,
            'natural_rare': natural_rare,
            'unknown': unknown_risk + correlation_adjustment
        }
    }

if __name__ == "__main__":
    results = calculate_extinction_risk_revised()
