#!/usr/bin/env python3
"""
MPC Stock Price Forecast Analysis
Question: Will MPC's close price on 2025-12-20 be higher than its close on 2025-12-08?

Current Status (Dec 8, 2025):
- Current price: ~$190.05
- Need to forecast probability price will be > $190.05 on Dec 20
- Timeframe: 8 trading days
"""

import numpy as np
from scipy import stats

# Current market data
current_price = 190.05
dec1_price = 196.14
dec2_price = 192.70
dec3_price = 189.43
dec4_price = 190.15

# Technical levels
ma_50 = 191.51
ma_200 = 178.60
ytd_return = 0.396  # 39.6% YTD

# Calculate recent volatility
recent_prices = [196.14, 192.70, 189.43, 190.15, 190.05]
returns = [np.log(recent_prices[i]/recent_prices[i-1]) for i in range(1, len(recent_prices))]
daily_volatility = np.std(returns)
annual_volatility = daily_volatility * np.sqrt(252)

print("=" * 80)
print("MPC STOCK FORECAST ANALYSIS")
print("=" * 80)
print(f"\nCurrent Price (Dec 8): ${current_price:.2f}")
print(f"Target Date: Dec 20, 2025 (8 trading days)")
print(f"Question: Will Dec 20 close > ${current_price:.2f}?")

print("\n" + "=" * 80)
print("RECENT PRICE ACTION")
print("=" * 80)
print(f"Dec 1: ${dec1_price:.2f}")
print(f"Dec 2: ${dec2_price:.2f}")
print(f"Dec 3: ${dec3_price:.2f}")
print(f"Dec 4: ${dec4_price:.2f}")
print(f"Dec 8: ${current_price:.2f}")
print(f"\nChange from Dec 1 high: {((current_price/dec1_price - 1) * 100):.2f}%")
print(f"Daily Volatility (recent): {daily_volatility:.4f} ({daily_volatility*100:.2f}%)")
print(f"Annualized Volatility: {annual_volatility:.2f} ({annual_volatility*100:.1f}%)")

print("\n" + "=" * 80)
print("SCENARIO ANALYSIS")
print("=" * 80)

# Define scenarios with probabilities and expected price changes
scenarios = {
    "Strong Rally": {
        "probability": 0.15,
        "expected_return": 0.030,  # +3.0% move
        "description": "Fed cut + seasonal strength + technical breakout"
    },
    "Moderate Gain": {
        "probability": 0.30,
        "expected_return": 0.015,  # +1.5% move
        "description": "Gradual recovery toward 50-day MA"
    },
    "Sideways/Small Gain": {
        "probability": 0.25,
        "expected_return": 0.005,  # +0.5% move
        "description": "Range-bound trading, slight positive bias"
    },
    "Sideways/Small Loss": {
        "probability": 0.20,
        "expected_return": -0.005,  # -0.5% move
        "description": "Consolidation continues, minor weakness"
    },
    "Moderate Decline": {
        "probability": 0.08,
        "expected_return": -0.020,  # -2.0% move
        "description": "Oil concerns or broader market weakness"
    },
    "Sharp Decline": {
        "probability": 0.02,
        "expected_return": -0.040,  # -4.0% move
        "description": "Major negative catalyst or market shock"
    }
}

total_prob = sum(s["probability"] for s in scenarios.values())
print(f"Total scenario probability: {total_prob:.2f}\n")

expected_value = 0
prob_higher = 0

for name, scenario in scenarios.items():
    expected_price = current_price * (1 + scenario["expected_return"])
    expected_value += scenario["probability"] * scenario["expected_return"]
    
    print(f"{name}:")
    print(f"  Probability: {scenario['probability']*100:.1f}%")
    print(f"  Expected Return: {scenario['expected_return']*100:+.2f}%")
    print(f"  Expected Price: ${expected_price:.2f}")
    print(f"  Description: {scenario['description']}")
    
    # Count probability of being higher
    if scenario["expected_return"] > 0:
        prob_higher += scenario["probability"]
    
    print()

print("=" * 80)
print("PROBABILITY CALCULATION")
print("=" * 80)
print(f"\nScenario-based probability (price > ${current_price:.2f}): {prob_higher*100:.1f}%")
print(f"Expected return over 8 days: {expected_value*100:+.2f}%")
print(f"Expected price on Dec 20: ${current_price * (1 + expected_value):.2f}")

# Monte Carlo simulation approach
print("\n" + "=" * 80)
print("MONTE CARLO SIMULATION")
print("=" * 80)

# Parameters for simulation
n_simulations = 10000
n_days = 8
drift = 0.001  # Slight positive bias from seasonality and momentum
volatility = daily_volatility

# Run simulations
np.random.seed(42)
final_prices = []

for _ in range(n_simulations):
    price = current_price
    for day in range(n_days):
        daily_return = np.random.normal(drift, volatility)
        price *= (1 + daily_return)
    final_prices.append(price)

final_prices = np.array(final_prices)
prob_mc = (final_prices > current_price).mean()

print(f"Number of simulations: {n_simulations:,}")
print(f"Trading days: {n_days}")
print(f"Daily drift: {drift*100:.2f}%")
print(f"Daily volatility: {volatility*100:.2f}%")
print(f"\nMonte Carlo probability (price > ${current_price:.2f}): {prob_mc*100:.1f}%")
print(f"Mean simulated price: ${final_prices.mean():.2f}")
print(f"Median simulated price: ${np.median(final_prices):.2f}")
print(f"Std dev of final prices: ${final_prices.std():.2f}")
print(f"\nPercentiles:")
print(f"  10th: ${np.percentile(final_prices, 10):.2f}")
print(f"  25th: ${np.percentile(final_prices, 25):.2f}")
print(f"  50th: ${np.percentile(final_prices, 50):.2f}")
print(f"  75th: ${np.percentile(final_prices, 75):.2f}")
print(f"  90th: ${np.percentile(final_prices, 90):.2f}")

print("\n" + "=" * 80)
print("FACTOR-BASED ADJUSTMENT")
print("=" * 80)

# Adjust base probability based on specific factors
factors = {
    "Recent momentum (down from high)": -0.05,
    "Below 50-day MA": -0.05,
    "Strong YTD performance (+39.6%)": +0.03,
    "December seasonality (mid-month)": +0.08,
    "Fed rate cut expected": +0.04,
    "Oil oversupply concerns": -0.03,
    "Refining margins still supportive": +0.02,
    "Short timeframe (8 days)": -0.02,
    "High institutional ownership": +0.02,
    "Analyst targets above current": +0.03,
}

print("\nStarting probability (neutral): 50.0%")
adjusted_prob = 0.50

for factor, adjustment in factors.items():
    adjusted_prob += adjustment
    print(f"{factor:40s}: {adjustment:+.2f} → {adjusted_prob*100:.1f}%")

print("\n" + "=" * 80)
print("FINAL PROBABILITY ESTIMATE")
print("=" * 80)

# Weight different methods
scenario_weight = 0.40
mc_weight = 0.30
factor_weight = 0.30

final_prob = (scenario_weight * prob_higher + 
              mc_weight * prob_mc + 
              factor_weight * adjusted_prob)

print(f"\nScenario-based: {prob_higher*100:.1f}% (weight: {scenario_weight*100:.0f}%)")
print(f"Monte Carlo:    {prob_mc*100:.1f}% (weight: {mc_weight*100:.0f}%)")
print(f"Factor-based:   {adjusted_prob*100:.1f}% (weight: {factor_weight*100:.0f}%)")
print(f"\n{'='*80}")
print(f"WEIGHTED AVERAGE PROBABILITY: {final_prob*100:.1f}%")
print(f"{'='*80}")

# Confidence assessment
confidence_factors = {
    "Strong": ["Clear trend", "High conviction", "Low uncertainty"],
    "Medium": ["Mixed signals", "Moderate uncertainty", "Multiple scenarios plausible"],
    "Low": ["High uncertainty", "Many unknown variables", "Contradictory signals"]
}

print("\n" + "=" * 80)
print("CONFIDENCE ASSESSMENT")
print("=" * 80)
print("\nRating: MEDIUM")
print("\nReasons:")
print("  • Recent downtrend conflicts with seasonal strength")
print("  • Fed decision outcome highly expected (low surprise potential)")
print("  • Short 8-day timeframe limits trend development")
print("  • Oil market uncertainty adds volatility")
print("  • Strong YTD performance could mean momentum or profit-taking")
print("  • Historical seasonality supports upside but not guaranteed")
print("  • Technical position mixed (below 50MA, above 200MA)")

print("\n" + "=" * 80)
print("KEY RISKS TO FORECAST")
print("=" * 80)
print("\nUpside Risks (could push probability higher):")
print("  • Stronger than expected seasonal rally")
print("  • Positive surprise from Fed policy or guidance")
print("  • Oil supply disruption from geopolitics")
print("  • Positive sector-specific news")
print("  • Year-end momentum acceleration")

print("\nDownside Risks (could push probability lower):")
print("  • Continued selling pressure from recent high")
print("  • Negative oil market reports")
print("  • Broader market weakness")
print("  • Profit-taking after strong 2025")
print("  • Hawkish Fed surprise")

print("\n" + "=" * 80)
print("RECOMMENDATION")
print("=" * 80)
print(f"\nFinal Probability: {final_prob:.2%}")
print(f"Confidence Level: MEDIUM")
print(f"\nReasoning: The probability slightly favors a higher price by Dec 20 due to")
print(f"favorable December seasonality and expected Fed rate cut, but recent weakness")
print(f"and mixed technical signals create uncertainty. The short 8-day timeframe limits")
print(f"confidence in a strong directional move. Probability sits in a range where")
print(f"either outcome is plausible, with a modest edge to the upside.")

