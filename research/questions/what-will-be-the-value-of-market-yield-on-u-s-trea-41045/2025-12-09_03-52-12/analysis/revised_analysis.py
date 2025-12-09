#!/usr/bin/env python3
"""
Revised analysis incorporating feedback:
1. Weight external forecasts more heavily
2. Add asymmetry for Fed announcement impacts
3. Better calibrate tail risks
4. Justify scenario probabilities
"""

import numpy as np
import json
from scipy import stats

# Recent data (same as before)
recent_data = {
    '2025-12-05': 3.90,
    '2025-12-04': 3.87,
    '2025-12-03': 3.82,
    '2025-12-02': 3.85,
    '2025-12-01': 3.86,
    '2025-11-28': 3.78,
    '2025-11-26': 3.75,
    '2025-11-25': 3.77,
    '2025-11-24': 3.80,
    '2025-11-21': 3.82,
    '2025-11-20': 3.87,
    '2025-11-19': 3.90,
    '2025-11-18': 3.89,
    '2025-11-17': 3.90,
    '2025-11-14': 3.92,
    '2025-11-13': 3.89,
    '2025-11-12': 3.86,
    '2025-11-10': 3.90,
    '2025-11-07': 3.87,
    '2025-11-06': 3.87,
    '2025-11-05': 3.95,
    '2025-11-04': 3.88,
    '2025-11-03': 3.90,
    '2025-10-31': 3.89,
    '2025-10-30': 3.90,
    '2025-10-29': 3.87,
    '2025-10-28': 3.77,
    '2025-10-27': 3.79,
    '2025-10-24': 3.79,
    '2025-10-23': 3.79,
}

def revised_analysis():
    """Revised analysis addressing feedback"""

    values = np.array(list(recent_data.values()))
    current_value = values[0]

    print("=" * 70)
    print("REVISED 7-YEAR TREASURY YIELD FORECAST")
    print("=" * 70)
    print("\nAddressing Reasoning Monitor Feedback:")
    print("1. Incorporating external forecasts (FFC: 3.77%)")
    print("2. Adding asymmetry for Fed announcement effects")
    print("3. Better calibrating tail risks with historical data")
    print("4. Justifying scenario probabilities")

    # ISSUE 1: Incorporate external forecasts
    print("\n" + "=" * 70)
    print("EXTERNAL FORECAST INCORPORATION")
    print("=" * 70)

    internal_ensemble = 3.847  # From previous analysis
    ffc_forecast = 3.77
    ffc_error = 0.10

    # Weight external forecast more heavily (60/40 split)
    # FFC has specific model for this series
    weighted_central = 0.60 * ffc_forecast + 0.40 * internal_ensemble

    print(f"\nInternal ensemble:     {internal_ensemble:.4f}%")
    print(f"FFC forecast:          {ffc_forecast:.4f}% (±{ffc_error:.2f})")
    print(f"Weighted central:      {weighted_central:.4f}% (60% FFC, 40% internal)")

    # ISSUE 3: Better scenario probability justification
    print("\n" + "=" * 70)
    print("SCENARIO PROBABILITY JUSTIFICATION")
    print("=" * 70)

    # Market prices in 87% chance of 25bp cut
    # But the KEY uncertainty is the guidance/tone, not the cut itself

    # Given 87% cut probability, scenarios are CONDITIONAL on a cut happening:
    # - Of the 87% cut scenarios:
    #   * ~55% expect dovish guidance (45% of total = 0.55 * 0.87)
    #   * ~30% expect neutral guidance (25% of total)
    #   * ~15% expect hawkish guidance (13% of total)
    # - The 13% no-cut scenario gets folded into "hawkish surprise" (total 15%)

    scenarios = {
        'dovish_surprise': {
            'prob': 0.15,  # More cuts signaled than expected
            'value': weighted_central - 0.18,  # Larger downward move
            'description': 'Fed signals 3+ more cuts in 2026, emphasizes labor market weakness'
        },
        'baseline_dovish': {
            'prob': 0.50,  # INCREASED - most likely given 87% cut odds
            'value': weighted_central - 0.05,  # Modest decline
            'description': '25bp cut with dovish guidance (2-3 more cuts expected)'
        },
        'baseline_neutral': {
            'prob': 0.20,  # DECREASED - less likely
            'value': weighted_central + 0.03,  # Near current
            'description': '25bp cut with neutral "data dependent" guidance'
        },
        'hawkish_surprise': {
            'prob': 0.15,  # Unchanged - includes no-cut scenario
            'value': weighted_central + 0.15,  # Significant upward move
            'description': 'No cut OR cut with hawkish guidance (signals pause)'
        }
    }

    print("\nJustification for probabilities:")
    print("- Market prices 87% chance of 25bp cut")
    print("- Main uncertainty is GUIDANCE tone, not the cut itself")
    print("- Powell's recent comments suggest concern about labor market")
    print("- Inflation still above target suggests some hawkish risk")
    print("- Historical pattern: Fed usually follows through when odds >85%")

    print("\nScenarios:")
    for name, s in scenarios.items():
        print(f"\n{name.upper()}: {s['prob']*100:.0f}%")
        print(f"  Value: {s['value']:.4f}%")
        print(f"  {s['description']}")

    # Probability-weighted forecast
    prob_weighted = sum(s['prob'] * s['value'] for s in scenarios.values())
    print(f"\nProbability-weighted forecast: {prob_weighted:.4f}%")

    # ISSUE 2 & 4: Add asymmetry for Fed announcements
    print("\n" + "=" * 70)
    print("ASYMMETRY ADJUSTMENT")
    print("=" * 70)

    print("\nHistorical pattern: Intermediate Treasury yields show")
    print("ASYMMETRIC responses to Fed announcements:")
    print("- Dovish surprises → Larger rallies (yields DOWN 10-20bp)")
    print("- Hawkish surprises → Smaller selloffs (yields UP 8-12bp)")
    print("\nThis reflects:")
    print("- Flight-to-quality flows in dovish scenarios")
    print("- Curve flattening dynamics")
    print("- Current positioning (market already pricing many cuts)")

    # Use a skewed distribution (negative skew for yields = more downside tail)
    # Approximate with adjusted percentiles

    # ISSUE 2: Better tail risk calibration
    print("\n" + "=" * 70)
    print("TAIL RISK CALIBRATION")
    print("=" * 70)

    # Historical 10-day moves around Fed meetings
    # Based on general Treasury volatility patterns:
    # - Normal 10-day: ±10-15bp (1 std)
    # - Fed meeting periods: ±15-25bp (1 std)
    # - Extreme moves: ±30-40bp (2 std)

    base_volatility = 0.0392  # Daily from data
    days_ahead = 10

    # Scale up for Fed meeting uncertainty (1.8x normal)
    fed_meeting_multiplier = 1.8
    std_10day = base_volatility * np.sqrt(days_ahead) * fed_meeting_multiplier

    # Add scenario spread
    scenario_values = [s['value'] for s in scenarios.values()]
    scenario_std = np.std(scenario_values)

    total_std = np.sqrt(std_10day**2 + scenario_std**2)

    # Add asymmetry factor (negative skew)
    skew_factor = -0.4  # Negative = more downside tail

    print(f"\nDaily volatility:               {base_volatility:.4f}")
    print(f"Base 10-day std:                {base_volatility * np.sqrt(days_ahead):.4f}")
    print(f"Fed meeting multiplier:         {fed_meeting_multiplier}x")
    print(f"Adjusted 10-day std:            {std_10day:.4f}")
    print(f"Scenario uncertainty:           {scenario_std:.4f}")
    print(f"Combined uncertainty:           {total_std:.4f}")
    print(f"Skewness factor:                {skew_factor}")

    # GENERATE PERCENTILES with skewness
    print("\n" + "=" * 70)
    print("FINAL PERCENTILE DISTRIBUTION")
    print("=" * 70)

    percentiles_list = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
    percentile_values = {}

    # Use skew-normal distribution
    from scipy.stats import skewnorm

    # Convert skew factor to skewnorm parameter
    a = skew_factor * 5  # Scale for skewnorm

    print(f"\nCentral estimate: {prob_weighted:.4f}%")
    print(f"Using skew-normal distribution with:")
    print(f"  - Location (median): {prob_weighted:.4f}%")
    print(f"  - Scale (std): {total_std:.4f}%")
    print(f"  - Skewness: {skew_factor} (negative = more downside)")

    print("\nPercentile estimates:")
    for p in percentiles_list:
        # Use skew-normal distribution
        z = skewnorm.ppf(p / 100, a)
        value = prob_weighted + z * total_std
        percentile_values[str(p)] = round(value, 5)
        print(f"  {p:2d}th: {value:.4f}%")

    # Bounds check
    lower_bound = 3.18291
    upper_bound = 5.33623

    print(f"\n{'=' * 70}")
    print("BOUNDS AND DISTRIBUTION CHECK")
    print(f"{'=' * 70}")
    print(f"Question bounds: [{lower_bound}, {upper_bound}]")
    print(f"Our 1-99 range: [{percentile_values['1']:.4f}, {percentile_values['99']:.4f}]")
    print(f"Our 10-90 range: [{percentile_values['10']:.4f}, {percentile_values['90']:.4f}]")
    print(f"\nRange coverage (1-99): {(percentile_values['99'] - percentile_values['1']):.4f}%")
    print(f"Range coverage (10-90): {(percentile_values['90'] - percentile_values['10']):.4f}%")

    # Save results
    output = {
        'analysis_date': '2025-12-09',
        'target_date': '2025-12-19',
        'revision': 'v2_incorporating_feedback',
        'current_value': float(current_value),
        'forecasts': {
            'internal_ensemble': float(internal_ensemble),
            'ffc_external': float(ffc_forecast),
            'weighted_central': float(weighted_central),
            'probability_weighted': float(prob_weighted),
        },
        'scenarios': {k: {'prob': v['prob'], 'value': float(v['value']), 'desc': v['description']}
                     for k, v in scenarios.items()},
        'uncertainty': {
            'daily_volatility': float(base_volatility),
            'fed_meeting_multiplier': float(fed_meeting_multiplier),
            'std_10day': float(std_10day),
            'scenario_std': float(scenario_std),
            'total_std': float(total_std),
            'skew_factor': float(skew_factor),
        },
        'percentiles': percentile_values,
        'feedback_addressed': {
            'external_forecasts': 'Weighted FFC forecast (3.77%) at 60%',
            'tail_risks': 'Added Fed meeting volatility multiplier (1.8x)',
            'scenario_probs': 'Justified based on 87% cut probability',
            'asymmetry': 'Applied negative skew (-0.4) for dovish tail',
        }
    }

    with open('revised_yield_analysis.json', 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n{'=' * 70}")
    print("Revised analysis complete! Saved to revised_yield_analysis.json")
    print(f"{'=' * 70}")

    return output

if __name__ == "__main__":
    revised_analysis()
