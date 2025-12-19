"""
Test betting system with sample forecast data.

This script creates mock forecast results that match the Kalshi format
and runs the betting simulation to verify it works end-to-end.
"""

import json
from pathlib import Path
from src.betting import (
    run_betting_simulation,
    PortfolioManager,
    KellyPositionSizer,
    BettingAnalyzer
)

# Create mock evaluation results matching the Kalshi format
mock_results = {
    "benchmark_name": "kalshi_v3_test",
    "questions": [
        {
            "question_id": "kalshi_spy_june2025_binary",
            "question_type": "binary",
            "question": """SPY ETF Price Forecast: As of May 31, 2025, SPY closed at $535.20. The ETF has gained +8.2% year-to-date and is trading near all-time highs following strong Q1 earnings. Market volatility (VIX) is at 14.5, indicating calm conditions. Will SPY close above $550.00 on June 30, 2025? This represents a required gain of +2.8% over the next 30 days.

Previous 4-week candlesticks:
- Week of May 05: Open $559.36, High $567.06, Low $552.87, Close $561.12 (+0.3%)
- Week of May 12: Open $578.15, High $591.11, Low $573.75, Close $590.81 (+2.2%)
- Week of May 19: Open $584.75, High $592.14, Low $572.32, Close $575.81 (-1.5%)
- Week of May 26: Open $582.73, High $589.82, Low $575.13, Close $586.03 (+0.6%)

Future candlesticks (actual outcomes):
- Week of Jun 02: Open $586.20, High $577.50, Low $539.00, Close $565.30 (-3.5%)
- Week of Jun 09: Open $565.50, High $572.10, Low $541.20, Close $548.90 (-2.9%)
- Week of Jun 16: Open $549.00, High $571.25, Low $545.80, Close $567.15 (+3.3%)
- Week of Jun 23: Open $567.50, High $575.40, Low $551.60, Close $558.20 (-1.6%)""",
            "resolution": 1.0,
            "close_time": "2025-06-01T00:00:00Z",
            "bot_prediction": 0.72,  # Forecast: 72% chance SPY closes > $550
            "metadata": {
                "connection_group": "kalshi_spy_june2025"
            }
        },
        {
            "question_id": "kalshi_spy_june2025_high",
            "question_type": "numeric",
            "question": "What will be the highest price that SPY reaches by 2025-06-30T20:00:00Z?",
            "resolution": 577.5,
            "close_time": "2025-06-01T00:00:00Z",
            "bot_prediction": 575.0,  # Take-profit target
            "metadata": {
                "connection_group": "kalshi_spy_june2025"
            }
        },
        {
            "question_id": "kalshi_spy_june2025_low",
            "question_type": "numeric",
            "question": "What will be the lowest price that SPY reaches by 2025-06-30T20:00:00Z?",
            "resolution": 539.0,
            "close_time": "2025-06-01T00:00:00Z",
            "bot_prediction": 540.0,  # Stop-loss level
            "metadata": {
                "connection_group": "kalshi_spy_june2025"
            }
        }
    ]
}

def main():
    """Run betting simulation test."""

    print("Testing betting system...\n")

    # Save mock results to temporary file
    temp_results_path = Path("/tmp/test_betting_results.json")
    with open(temp_results_path, 'w') as f:
        json.dump(mock_results, f, indent=2)

    print(f"Created mock results: {temp_results_path}\n")

    # Initialize portfolio
    portfolio = PortfolioManager(
        initial_bankroll=10000.0,
        max_drawdown=0.20,
        max_loss_per_bet=0.05
    )

    print(f"Initial Portfolio:")
    print(f"  Bankroll: ${portfolio.current_bankroll:,.2f}")
    print(f"  Max Drawdown: {portfolio.max_drawdown:.1%}")
    print(f"  Max Loss Per Bet: {portfolio.max_loss_per_bet:.1%}\n")

    # Initialize position sizer
    position_sizer = KellyPositionSizer(
        kelly_fraction=0.25,
        base_bet_size=1000.0
    )

    print(f"Position Sizing:")
    print(f"  Kelly Fraction: {position_sizer.kelly_fraction}")
    print(f"  Base Bet: ${position_sizer.base_bet_size:,.2f}\n")

    # Run betting simulation
    print("Running betting simulation...")
    try:
        results = run_betting_simulation(
            evaluation_results_path=temp_results_path,
            portfolio=portfolio,
            position_sizer=position_sizer,
            min_edge=0.05
        )

        print(f"✓ Simulation completed: {len(results)} bets placed\n")

        # Print results
        print("="*80)
        print("BETTING RESULTS")
        print("="*80)

        for i, result in enumerate(results, 1):
            print(f"\nBet #{i}: {result.decision.connection_group}")
            print(f"  Direction: {result.decision.direction}")
            print(f"  Entry Price: ${result.decision.entry_price:.2f}")
            print(f"  Exit Price: ${result.exit_price:.2f}")
            print(f"  Exit Reason: {result.exit_reason}")
            print(f"  Position Size: ${result.decision.position_size:.2f}")
            print(f"  Shares: {result.decision.shares:.4f}")
            print(f"  Profit/Loss: ${result.profit:+.2f}")
            print(f"  ROI: {result.roi_pct:+.1f}%")
            print(f"  Bankroll After: ${result.bankroll_after:,.2f}")

        # Get portfolio metrics
        metrics = portfolio.get_performance_metrics()

        print("\n" + "="*80)
        print("PORTFOLIO SUMMARY")
        print("="*80)
        print(f"Total Bets: {metrics['num_bets']}")
        print(f"Wins: {metrics['num_wins']}")
        print(f"Win Rate: {metrics['win_rate']:.1f}%")
        print(f"Total Profit: ${metrics['total_profit']:+,.2f}")
        print(f"ROI: {metrics['roi_pct']:+.1f}%")
        print(f"Max Drawdown: {metrics['max_drawdown']:.1%}")
        print(f"Final Bankroll: ${metrics['final_bankroll']:,.2f}")
        print(f"Stopped Out: {'Yes' if metrics['stopped_out'] else 'No'}")

        # Generate analysis report
        output_dir = Path("/tmp/betting_test_output")
        analyzer = BettingAnalyzer()
        analyzer.analyze_results(results, metrics, output_dir)

        print(f"\n✓ Analysis report generated: {output_dir}/BETTING_REPORT.md")
        print(f"✓ Detailed results saved: {output_dir}/betting_results.json")

        print("\n✅ BETTING SYSTEM TEST PASSED!")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
