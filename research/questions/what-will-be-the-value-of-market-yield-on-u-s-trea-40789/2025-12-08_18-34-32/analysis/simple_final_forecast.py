"""
SIMPLE, TRANSPARENT FORECAST
20-Year Treasury Yield on December 4, 2025
"""

import numpy as np
from scipy import stats

print("="*80)
print("FINAL FORECAST: 20-Year Treasury Yield (DGS20) on December 4, 2025")
print("Simple, Empirically-Grounded Approach")
print("="*80)
print()

# ANCHOR POINT
print("ANCHOR POINT")
print("-"*80)
print("November 20, 2025 DGS20 reading: 4.68% (confirmed from FRED)")
print()

# CORE EVIDENCE
print("CORE EVIDENCE (Ranked by Strength)")
print("-"*80)
print()

evidence = [
    {
        "rank": 1,
        "title": "CME FedWatch: December Cut Probability Collapsed",
        "data": [
            "Oct 29, 2025: 98.8% probability of rate cut by December",
            "Nov 6, 2025: 63.8% (after Powell hawkish comments)",
            "Nov 18, 2025: 46.4% (month low)",
            "Nov 24, 2025: 69% (recovery on weak unemployment)",
        ],
        "implication": "Market expectations REVERSED from easing-certainty to caution. This pushes yields UP relative to June-Aug levels.",
        "direction": "UP"
    },
    {
        "rank": 2,
        "title": "October 20-Year Auction Repricing",
        "data": [
            "Oct 22, 2025: 20-year bond auction at 4.506%",
            "Nov 20, 2025: Secondary market at 4.68%",
            "Change: +17.4 bps in 29 days",
        ],
        "implication": "Auction was very strong (low yield) but market quickly repriced higher. Signals expectations shifted to less easing.",
        "direction": "UP"
    },
    {
        "rank": 3,
        "title": "Fed Policy Division (November 19 Minutes)",
        "data": [
            "Some officials want NO cuts rest of 2025",
            "Others want December cut IF economy evolves as expected",
            "No consensus or preset path",
        ],
        "implication": "Fed is divided and cautious. Reduces probability of aggressive easing.",
        "direction": "UP"
    },
    {
        "rank": 4,
        "title": "Labor Market: Mixed",
        "data": [
            "Oct payroll: +119K (beat +51K, major revision up from -400K)",
            "Nov ADP: -11K (weak)",
            "Continuing claims: 1.974M (elevated)",
            "Unemployment: 4.4% (above 4.3% forecast)",
        ],
        "implication": "Mixed signals. October strength suggests some easing OK. But November weakness suggests more cuts likely.",
        "direction": "MIXED"
    },
    {
        "rank": 5,
        "title": "Political Risk & Term Premium",
        "data": [
            "CBO warns debt-to-GDP rising 100% → 118% by 2035",
            "Federal shutdown concerns and fiscal uncertainty",
            "Term premium support from risk",
        ],
        "implication": "Political uncertainty supports higher term premium, pushing long yields up 5-10 bps.",
        "direction": "UP"
    },
]

for e in evidence:
    print(f"EVIDENCE #{e['rank']}: {e['title']}")
    print(f"Direction: {e['direction']}")
    print("Data points:")
    for d in e['data']:
        print(f"  • {d}")
    print(f"Implication: {e['implication']}")
    print()

# WEIGHTED DIRECTION
print()
print("EVIDENCE SUMMARY")
print("-"*80)
up_count = sum(1 for e in evidence if e['direction'] == 'UP')
mixed_count = sum(1 for e in evidence if e['direction'] == 'MIXED')
print(f"Evidence pointing UP: {up_count}/5")
print(f"Evidence pointing MIXED: {mixed_count}/5")
print()
print("Conclusion: The weight of evidence suggests yields are more likely to be")
print("STABLE or SLIGHTLY HIGHER than Nov 20 levels, with limited downside risk.")
print()

# RECENT VOLATILITY
print()
print("RECENT VOLATILITY")
print("-"*80)
print("Oct 22 - Nov 20 period (most recent, most relevant):")
print("  • Change: +17.4 bps over 29 days")
print("  • Daily average: 0.6 bps/day")
print("  • 10-day projection: ~6 bps")
print()
print("However, this quiet recent period may not be representative if:")
print("  • Fed communications change expectations")
print("  • Inflation data surprises")
print("  • Labor market deteriorates sharply")
print()
print("Conservative volatility estimate for 10-day period: 20-25 bps")
print("(Accounts for potential Fed/data shocks while recognizing recent calm)")
print()

# SIMPLE FORECAST
print()
print("SIMPLE FORECAST MODEL")
print("-"*80)
print()
print("Starting point: 4.68% (Nov 20)")
print()
print("Most likely scenario (55% probability):")
print("  Yields stable in narrow range: 4.65% - 4.72%")
print("  Central: 4.68% (unchanged)")
print("  Reasoning: Fed cautious, market expects eventual cuts but not immediate")
print()
print("Higher yield scenario (35% probability):")
print("  Yields rise modestly: 4.72% - 4.85%")
print("  Central: 4.78% (+10 bps)")
print("  Reasoning: Fed signals 'higher for longer', political risks persist")
print()
print("Lower yield scenario (10% probability):")
print("  Yields fall: 4.55% - 4.68%")
print("  Central: 4.60% (-8 bps)")
print("  Reasoning: Labor data deteriorates sharply, panic easing")
print()

# WEIGHTED MEAN
weighted_central = 0.55 * 4.68 + 0.35 * 4.78 + 0.10 * 4.60
print(f"Scenario-weighted forecast: {weighted_central:.4f}%")
print()

# PERCENTILE DISTRIBUTION - SIMPLE APPROACH
print()
print("PERCENTILE DISTRIBUTION")
print("-"*80)
print()
print("Method: Normal distribution centered at 4.70% with σ = 0.0090 (90 bps 1-99 spread)")
print("This reflects:")
print("  • Recent quiet volatility (~6 bps 10-day)")
print("  • Potential for Fed/data shocks (~20-25 bps adjustment)")
print("  • Total reasonable 10-day range")
print()

# Generate distribution
central_est = 4.70
std_dev = 0.0045  # 45 bps std dev = ~90 bp spread 1-99

percentiles = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
distribution = {}

for p in percentiles:
    z_score = stats.norm.ppf(p / 100)
    value = central_est + (z_score * std_dev)
    distribution[str(p)] = round(value, 4)
    print(f"  {p:2d}th percentile: {value:.4f}%")

print()
print(f"Central estimate (50th): {distribution['50']:.4f}%")
print(f"10th-90th spread: {distribution['90']-distribution['10']:.4f}% ({(distribution['90']-distribution['10'])*100:.0f} bps)")
print(f"1st-99th spread: {distribution['99']-distribution['1']:.4f}% ({(distribution['99']-distribution['1'])*100:.0f} bps)")
print()

# FINAL OUTPUT
print()
print("="*80)
print("FINAL PERCENTILE DISTRIBUTION FOR SUBMISSION")
print("="*80)
print()

for p in sorted([int(k) for k in distribution.keys()]):
    val = distribution[str(p)]
    print(f'    "{p}": {val},')

print()
print(f"Central Estimate: {distribution['50']:.4f}%")
print(f"Confidence: LOW (due to Fed volatility, policy uncertainty, 10-day horizon)")
