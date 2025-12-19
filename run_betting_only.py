"""
Run betting simulation only on existing forecast results with future candlesticks.
"""

from pathlib import Path
from src.betting.portfolio_manager import PortfolioManager
from src.betting.position_sizer import KellyPositionSizer
from src.betting.simulator import run_betting_simulation
from src.betting.analyzer import BettingAnalyzer


def main():
    # Paths
    results_path = Path("scores/kalshi_full_forecast_20251216/results_with_future_candles.json")
    output_dir = Path("scores/kalshi_full_forecast_20251216")

    # Initialize portfolio and position sizer
    portfolio = PortfolioManager(
        initial_bankroll=10000.0,
        max_drawdown=0.20,
        max_loss_per_bet=0.05
    )

    position_sizer = KellyPositionSizer(
        kelly_fraction=0.25,
        base_bet_size=1000.0
    )

    # Run betting simulation with LOWER min_edge (1% instead of 5%)
    print("Running betting simulation with min_edge=0.01 (1%)...")
    betting_results = run_betting_simulation(
        evaluation_results_path=results_path,
        portfolio=portfolio,
        position_sizer=position_sizer,
        min_edge=0.01  # MUCH LOWER than before (was 0.05)
    )

    print(f"\n✓ Betting simulation completed!")
    print(f"   Total bets placed: {len(betting_results)}")

    # Get portfolio metrics
    metrics = portfolio.get_performance_metrics()
    print(f"   Total profit: ${metrics['total_profit']:+,.2f}")
    print(f"   Win rate: {metrics['win_rate']:.1f}%")
    print(f"   ROI: {metrics['roi_pct']:+.1f}%")
    print(f"   Final bankroll: ${metrics['final_bankroll']:,.2f}")

    # Generate analysis
    analyzer = BettingAnalyzer()
    analyzer.analyze_results(betting_results, metrics, output_dir)

    print(f"\n✓ Reports generated:")
    print(f"   {output_dir / 'BETTING_REPORT.md'}")
    print(f"   {output_dir / 'betting_results.json'}")


if __name__ == '__main__':
    main()
