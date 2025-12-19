"""Integration layer for betting simulation after forecast evaluation."""

from pathlib import Path
from typing import Optional
import json

from ..betting import (
    run_betting_simulation,
    PortfolioManager,
    KellyPositionSizer,
    BettingAnalyzer,
)


def should_run_betting(platform: str, results_json_path: Path) -> bool:
    """Determine if betting should run for this benchmark."""
    # Skip Metaculus (no candlestick data)
    if platform == "metaculus":
        return False

    # Check if any questions have connection groups
    try:
        with open(results_json_path) as f:
            data = json.load(f)
            has_connections = any(
                q.get('metadata', {}).get('connection_group') is not None
                for q in data.get('questions', [])
            )
            return has_connections
    except Exception:
        return False


def run_betting_analysis(
    results_json_path: Path,
    output_dir: Path,
    platform: str,
    initial_bankroll: float = 10000.0,
    kelly_fraction: float = 0.25,
    min_edge: float = 0.05,
) -> Optional[dict]:
    """
    Run betting simulation and generate analysis.

    Returns:
        Betting metrics dict or None if betting skipped/failed
    """
    if not should_run_betting(platform, results_json_path):
        return None

    # Initialize portfolio and position sizer
    portfolio = PortfolioManager(
        initial_bankroll=initial_bankroll,
        max_drawdown=0.20,
        max_loss_per_bet=0.05
    )

    position_sizer = KellyPositionSizer(
        kelly_fraction=kelly_fraction,
        base_bet_size=1000.0
    )

    # Run betting simulation
    try:
        betting_results = run_betting_simulation(
            evaluation_results_path=results_json_path,
            portfolio=portfolio,
            position_sizer=position_sizer,
            min_edge=min_edge
        )

        # Get portfolio metrics
        portfolio_metrics = portfolio.get_performance_metrics()

        # Generate betting analysis
        analyzer = BettingAnalyzer()
        analyzer.analyze_results(betting_results, portfolio_metrics, output_dir)

        return portfolio_metrics

    except Exception as e:
        print(f"⚠️  Betting simulation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def append_betting_to_readme(output_dir: Path, betting_metrics: dict):
    """Append betting performance section to README.md."""
    readme_path = output_dir / "README.md"

    with open(readme_path, 'a') as f:
        f.write("\n\n---\n\n")
        f.write("# Betting Performance\n\n")
        f.write(f"**Total Bets**: {betting_metrics['num_bets']}\n")
        f.write(f"**Win Rate**: {betting_metrics['win_rate']:.1f}%\n")
        f.write(f"**Total Profit**: ${betting_metrics['total_profit']:+,.2f}\n")
        f.write(f"**ROI**: {betting_metrics['roi_pct']:+.1f}%\n")
        f.write(f"**Final Bankroll**: ${betting_metrics['final_bankroll']:,.2f}\n")
        f.write(f"**Max Drawdown**: {betting_metrics['max_drawdown']:.1%}\n")
        f.write(f"**Stopped Out**: {'Yes' if betting_metrics['stopped_out'] else 'No'}\n\n")
        f.write("See [BETTING_REPORT.md](BETTING_REPORT.md) for detailed betting analysis.\n")
