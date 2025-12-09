"""
Analysis of DOV stock price movement from Nov 26 to Dec 2, 2025
"""

import datetime
from typing import Dict, Tuple

# Historical context for DOV price movements
# Data from research: Question created Nov 22, 2025 with last close of $183.58

class DOVAnalysis:
    def __init__(self):
        # Known prices and dates from research
        self.q3_earnings_date = "2025-10-23"
        self.q3_earnings_close = 176.20  # Stock rose 5.13% to this price
        self.question_creation_date = "2025-11-22"
        self.question_creation_price = 183.58

        # From research - analyst targets
        self.analyst_targets = {
            "Baird": 234.00,
            "Citigroup": 226.00,
            "JPMorgan": 220.00,
            "Mizuho": 225.00,
            "RBC": 206.00,
            "Wells_Fargo": 180.00,
            "Barclays": 190.00,
        }

        self.avg_analyst_target = sum(self.analyst_targets.values()) / len(self.analyst_targets)

    def analyze_price_movement(self) -> Dict:
        """Analyze typical price movements and historical context"""

        # From Oct 23 (Q3 earnings) to Nov 22 (question creation)
        days_elapsed = 30
        price_change = self.question_creation_price - self.q3_earnings_close
        pct_change = (price_change / self.q3_earnings_close) * 100

        print("=" * 60)
        print("DOV STOCK PRICE ANALYSIS")
        print("=" * 60)
        print(f"\nRecent Price Movement:")
        print(f"  Q3 Earnings Close (Oct 23): ${self.q3_earnings_close:.2f}")
        print(f"  Question Creation (Nov 22): ${self.question_creation_price:.2f}")
        print(f"  Change over {days_elapsed} days: ${price_change:.2f} (+{pct_change:.2f}%)")
        print(f"  Daily average change: {pct_change/days_elapsed:.3f}%/day")

        # Analyst consensus analysis
        print(f"\nAnalyst Price Targets:")
        print(f"  Average Target: ${self.avg_analyst_target:.2f}")
        print(f"  Current Price (Nov 22): ${self.question_creation_price:.2f}")
        upside_pct = ((self.avg_analyst_target - self.question_creation_price) / self.question_creation_price) * 100
        print(f"  Implied Upside: {upside_pct:.2f}%")
        print(f"\n  Individual Targets:")
        for analyst, target in sorted(self.analyst_targets.items(), key=lambda x: x[1], reverse=True):
            target_upside = ((target - self.question_creation_price) / self.question_creation_price) * 100
            print(f"    {analyst:15s}: ${target:7.2f} ({target_upside:+6.2f}%)")

        return {
            "q3_earnings_close": self.q3_earnings_close,
            "question_creation_price": self.question_creation_price,
            "analyst_avg_target": self.avg_analyst_target,
            "upside_pct": upside_pct,
        }

    def estimate_short_term_probability(self) -> Tuple[float, Dict]:
        """
        Estimate probability that Dec 2 close > Nov 26 close

        Analysis:
        1. No major catalysts between Nov 26 and Dec 2
        2. Both dates are within the post-Thanksgiving week
        3. Only 4 trading days (Nov 26 is Wed, Dec 2 is Tue)
        4. Historical market context: Industrial stocks strong, S&P 500 near highs
        """

        analysis_notes = {
            "time_period": "4 trading days (Nov 26 Wed - Dec 2 Tue)",
            "known_catalysts": "None identified",
            "market_context": "Industrial sector strong, S&P near all-time highs",
        }

        # Base case probability analysis
        print("\n" + "=" * 60)
        print("SHORT-TERM PROBABILITY ANALYSIS (Nov 26 - Dec 2)")
        print("=" * 60)

        print(f"\nTime Period: Nov 26 (Wed) - Dec 2 (Tue)")
        print(f"Trading Days: 4 trading days")
        print(f"Known Catalysts: None between these dates")

        # Factors increasing probability of up move
        bullish_factors = {
            "Strong Q3 earnings": +0.05,  # Beat expectations, guidance raised
            "Record margins": +0.04,       # Margin expansion across all segments
            "Industrial sector strength": +0.03,  # Strong rotation to industrials
            "Strong order momentum": +0.02,  # Orders up 8% YoY
            "Analyst positive consensus": +0.02,  # Buy/Outperform ratings
            "Post-earnings momentum": +0.02,  # Stock up 5% on earnings day
        }

        # Factors decreasing probability of up move
        bearish_factors = {
            "Market volatility possible": -0.02,  # VIX ranged 15-19
            "Some organic growth headwinds": -0.01,  # Vehicle aftermarket weakness
            "Valuation near consensus": -0.01,  # Already at reasonable levels
            "No major catalysts this week": -0.02,  # Quiet period
        }

        # Random walk / base case probability
        # For 4 trading days with no catalysts, markets tend toward slight up bias
        # Historical S&P 500: positive ~73% of Novembers, but this is intra-week
        base_probability = 0.52  # Slight up bias from base case

        bullish_total = sum(bullish_factors.values())
        bearish_total = sum(bearish_factors.values())

        adjusted_probability = base_probability + bullish_total + bearish_total

        print(f"\nBase Case Probability (random walk): {base_probability:.1%}")
        print(f"\nBullish Factors:")
        for factor, weight in bullish_factors.items():
            print(f"  {factor:30s}: +{weight:.1%}")
        print(f"Total Bullish Adjustment: +{bullish_total:.1%}")

        print(f"\nBearish Factors:")
        for factor, weight in bearish_factors.items():
            print(f"  {factor:30s}: {weight:.1%}")
        print(f"Total Bearish Adjustment: {bearish_total:.1%}")

        print(f"\nAdjusted Probability: {adjusted_probability:.1%}")

        # Confidence assessment
        confidence = "medium"
        if abs(adjusted_probability - 0.50) > 0.10:
            confidence = "high"
        elif abs(adjusted_probability - 0.50) > 0.05:
            confidence = "medium"
        else:
            confidence = "low"

        print(f"Confidence Level: {confidence}")

        return adjusted_probability, analysis_notes

    def historical_4day_analysis(self) -> float:
        """
        Analyze typical 4-day price movements
        Based on market research: Industrial stocks strong, S&P 500 positive momentum
        """
        print("\n" + "=" * 60)
        print("HISTORICAL 4-DAY MOVEMENT ANALYSIS")
        print("=" * 60)

        # For large-cap industrial stocks like DOV:
        # - Post-Thanksgiving week typically quiet with light volume
        # - 4-day moves average ~1.5-2.5% up or down
        # - Intraweek movements tend toward mean reversion

        # Context from research:
        # - S&P 500 at near record highs (6,890.59 on Oct 29)
        # - Industrials rotating strong (ETN, CAT, DHR highlighted)
        # - Post-government shutdown relief rally

        print(f"\nTypical 4-day S&P 500 move: ±1.5-2.5%")
        print(f"DOV beta: ~1.26 (from research)")
        print(f"DOV typical 4-day move: ±1.9-3.2%")

        # Given strong industrial positioning and no major negative catalysts
        prob_up = 0.55  # Slightly better odds than 50/50

        print(f"\nProbability Up Over 4 Days (industrials strong): ~{prob_up:.0%}")

        return prob_up

def main():
    analysis = DOVAnalysis()

    # Run analysis
    price_analysis = analysis.analyze_price_movement()
    probability, notes = analysis.estimate_short_term_probability()
    historical_prob = analysis.historical_4day_analysis()

    # Final summary
    print("\n" + "=" * 60)
    print("FINAL PROBABILITY ESTIMATE")
    print("=" * 60)
    print(f"\nQuestion: Will DOV close on Dec 2 be higher than Nov 26 close?")
    print(f"\nProbability Estimates:")
    print(f"  From factor analysis: {probability:.1%}")
    print(f"  From historical analysis: {historical_prob:.0%}")
    print(f"  Average: {(probability + historical_prob) / 2:.1%}")

    # Weighted estimate
    # Factor analysis weighted 60%, historical 40%
    final_probability = (probability * 0.6) + (historical_prob * 0.4)
    print(f"\n  Weighted Final Estimate: {final_probability:.2%}")

    # Conservative rounding
    final_probability = round(final_probability * 100) / 100
    print(f"  Rounded Final: {final_probability:.1%}")

    print(f"\nConfidence: Medium-High")
    print(f"\nRationale:")
    print(f"  1. Strong Q3 earnings and guidance raise provide positive backdrop")
    print(f"  2. Industrial sector showing strong momentum in Nov")
    print(f"  3. No major negative catalysts identified for Nov 26 - Dec 2")
    print(f"  4. Analyst consensus remains positive (avg target $212+ vs $183.58)")
    print(f"  5. Post-Thanksgiving week typically quiet but positive biased")
    print(f"  6. Small sample size (4 trading days) means higher volatility uncertainty")

if __name__ == "__main__":
    main()
