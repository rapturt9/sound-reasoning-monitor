#!/usr/bin/env python3
"""
Final balanced analysis addressing critical feedback:
- Return to more defensible median around 3.80%
- Properly calibrate skewness
- Ensure internal consistency
- Account for market pricing
"""

import numpy as np
import json
from scipy import stats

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
}

def final_analysis():
    """Balanced final analysis"""

    values = np.array(list(recent_data.values()))
    current_value = 3.90

    print("=" * 70)
    print("FINAL BALANCED 7-YEAR TREASURY YIELD FORECAST")
    print("=" * 70)
    print("\nKey insight: Fed cut is 87% priced in")
    print("→ Expected 25bp cut should have LIMITED impact on yields")
    print("→ Main driver is GUIDANCE, not the cut itself")
    print("→ Market has already moved ~22bp lower from year ago")

    # Balanced central estimate
    print("\n" + "=" * 70)
    print("CENTRAL ESTIMATE")
    print("=" * 70)

    # Consider multiple anchors
    current = 3.90
    recent_mean_30d = 3.854
    ffc_dec_estimate = 3.77  # Monthly average, not point estimate
    trading_econ_q4 = 3.79

    print(f"\nAnchoring points:")
    print(f"  Current (Dec 5):           {current:.4f}%")
    print(f"  30-day mean:               {recent_mean_30d:.4f}%")
    print(f"  FFC Dec estimate:          {ffc_dec_estimate:.4f}% (monthly avg)")
    print(f"  Trading Economics Q4:      {trading_econ_q4:.4f}%")

    # Balanced approach: modest move from current, towards consensus
    # If cut is priced in, expect small decline (5-10bp) to consensus area
    central_estimate = 3.80  # Between current and forecasts

    print(f"\n→ Central estimate: {central_estimate:.4f}%")
    print(f"  (Modest 10bp decline from current, recognizing cut is priced in)")

    # Scenarios with realistic magnitudes
    print("\n" + "=" * 70)
    print("REALISTIC SCENARIO ANALYSIS")
    print("=" * 70)

    scenarios = {
        'very_dovish': {
            'prob': 0.10,
            'value': central_estimate - 0.15,
            'description': 'Aggressive dovish surprise (3+ cuts signaled)'
        },
        'dovish': {
            'prob': 0.40,
            'value': central_estimate - 0.06,
            'description': '25bp cut + dovish guidance as expected'
        },
        'neutral': {
            'prob': 0.35,
            'value': central_estimate + 0.02,
            'description': '25bp cut + neutral guidance'
        },
        'hawkish': {
            'prob': 0.15,
            'value': central_estimate + 0.12,
            'description': 'Hawkish cut or no cut'
        }
    }

    print("\nScenario probabilities (must sum to 100%):")
    total_prob = sum(s['prob'] for s in scenarios.values())
    print(f"Total: {total_prob*100:.0f}%")

    for name, s in scenarios.items():
        print(f"\n{name.upper()}: {s['prob']*100:.0f}%")
        print(f"  Yield: {s['value']:.4f}%")
        print(f"  {s['description']}")

    # Scenario-weighted mean
    scenario_mean = sum(s['prob'] * s['value'] for s in scenarios.values())
    print(f"\nScenario-weighted mean: {scenario_mean:.4f}%")

    # Uncertainty calibration
    print("\n" + "=" * 70)
    print("UNCERTAINTY CALIBRATION")
    print("=" * 70)

    # Scenario spread gives us natural uncertainty
    scenario_std = np.std([s['value'] for s in scenarios.values()])

    # Base volatility from data
    daily_vol = 0.039
    days = 10
    base_std = daily_vol * np.sqrt(days)

    # Fed meeting adds uncertainty (but cut is priced in, so moderate multiplier)
    fed_multiplier = 1.4  # Reduced from 1.8
    adjusted_std = base_std * fed_multiplier

    # Combine with scenario spread
    total_std = np.sqrt(adjusted_std**2 + scenario_std**2)

    print(f"Daily volatility:          {daily_vol:.4f}")
    print(f"Base 10-day std:           {base_std:.4f}")
    print(f"Fed multiplier:            {fed_multiplier}x (moderate, cut priced in)")
    print(f"Adjusted std:              {adjusted_std:.4f}")
    print(f"Scenario spread:           {scenario_std:.4f}")
    print(f"Combined std:              {total_std:.4f}")

    # Very modest negative skew (not extreme)
    skew = -0.08  # Very mild downside bias
    print(f"Skewness:                  {skew:.2f} (very mild downside bias)")

    # Generate percentiles
    print("\n" + "=" * 70)
    print("PERCENTILE DISTRIBUTION")
    print("=" * 70)

    from scipy.stats import skewnorm

    percentiles_list = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
    percentile_values = {}

    # Use scenario_mean as the median (this ensures consistency)
    median = scenario_mean

    # Convert skew for skewnorm
    a = skew * 3

    print(f"Using median: {median:.4f}%")
    print(f"Using std: {total_std:.4f}%")
    print(f"Skew parameter: {a:.2f}")

    print("\nPercentile values:")
    for p in percentiles_list:
        z = skewnorm.ppf(p / 100, a)
        value = median + z * total_std
        percentile_values[str(p)] = round(value, 5)
        print(f"  {p:2d}th: {value:.4f}%")

    # Validation checks
    print("\n" + "=" * 70)
    print("VALIDATION CHECKS")
    print("=" * 70)

    print(f"\n1. Median vs Current:")
    print(f"   Median: {percentile_values['50']:.4f}%")
    print(f"   Current: {current:.4f}%")
    print(f"   Difference: {float(percentile_values['50']) - current:.4f}% ({(float(percentile_values['50']) - current)*100:.1f}bp)")

    print(f"\n2. Tail coverage:")
    print(f"   95th percentile: {percentile_values['95']:.4f}%")
    print(f"   Is 95th > current? {float(percentile_values['95']) > current}")
    print(f"   (Should be True to allow for hawkish scenarios)")

    print(f"\n3. Internal consistency:")
    print(f"   Scenario mean: {scenario_mean:.4f}%")
    print(f"   Median (50th): {percentile_values['50']:.4f}%")
    print(f"   Difference: {abs(scenario_mean - float(percentile_values['50'])):.4f}% ({abs(scenario_mean - float(percentile_values['50']))*100:.1f}bp)")
    print(f"   (Should be small due to mild skew)")

    print(f"\n4. Range check:")
    print(f"   10-90 range: {percentile_values['10']:.4f}% to {percentile_values['90']:.4f}%")
    print(f"   Spread: {float(percentile_values['90']) - float(percentile_values['10']):.4f}%")

    print(f"\n5. Bounds check:")
    print(f"   Question bounds: [3.18291, 5.33623]")
    print(f"   Our 1-99 range: [{percentile_values['1']}, {percentile_values['99']}]")
    print(f"   Within bounds: {float(percentile_values['1']) > 3.18 and float(percentile_values['99']) < 5.34}")

    # Save results
    output = {
        'analysis_date': '2025-12-09',
        'target_date': '2025-12-19',
        'version': 'final_balanced',
        'current_value': float(current_value),
        'central_estimate': float(central_estimate),
        'scenario_mean': float(scenario_mean),
        'scenarios': {k: {'prob': v['prob'], 'value': float(v['value']), 'desc': v['description']}
                     for k, v in scenarios.items()},
        'uncertainty': {
            'daily_volatility': float(daily_vol),
            'fed_multiplier': float(fed_multiplier),
            'base_std': float(base_std),
            'adjusted_std': float(adjusted_std),
            'scenario_std': float(scenario_std),
            'total_std': float(total_std),
            'skew': float(skew),
        },
        'percentiles': percentile_values,
    }

    with open('final_balanced_analysis.json', 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n{'=' * 70}")
    print("Final balanced analysis complete!")
    print(f"{'=' * 70}")

    return output

if __name__ == "__main__":
    final_analysis()
