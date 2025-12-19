"""
Betting analysis and visualization.

Generates comprehensive reports and visualizations of betting performance.
"""

from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
import json

from .models import BettingResult, PortfolioSnapshot


class BettingAnalyzer:
    """Analyze betting results and generate reports."""

    def __init__(self):
        pass

    def analyze_results(
        self,
        results: List[BettingResult],
        portfolio_metrics: Dict[str, Any],
        output_dir: Path
    ) -> Dict[str, Any]:
        """
        Generate comprehensive betting analysis.

        Args:
            results: List of betting results
            portfolio_metrics: Portfolio performance metrics
            output_dir: Directory to save outputs

        Returns:
            Dict with analysis metrics
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Calculate metrics
        metrics = self._calculate_metrics(results, portfolio_metrics)

        # Generate markdown report
        self._create_report(metrics, results, output_dir / "BETTING_REPORT.md")

        # Save detailed results as JSON
        self._save_detailed_results(results, metrics, output_dir / "betting_results.json")

        return metrics

    def _calculate_metrics(
        self,
        results: List[BettingResult],
        portfolio_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive betting metrics.

        Args:
            results: List of betting results
            portfolio_metrics: Portfolio-level metrics

        Returns:
            Dict with all metrics
        """
        if not results:
            return {
                'total_bets': 0,
                'total_profit': 0.0,
                'roi_pct': 0.0,
                'win_rate': 0.0,
                'avg_profit_per_bet': 0.0,
                'num_wins': 0,
                'num_losses': 0,
                'largest_win': 0.0,
                'largest_loss': 0.0,
                'max_drawdown': 0.0,
                'total_amount_bet': 0.0,
                'final_bankroll': portfolio_metrics.get('final_bankroll', 0.0),
                'stopped_out': portfolio_metrics.get('stopped_out', False),
                'exit_reasons': {},
                'direction_breakdown': {}
            }

        # Basic metrics
        total_bets = len(results)
        num_wins = sum(1 for r in results if r.winning_trade)
        num_losses = total_bets - num_wins

        total_profit = sum(r.profit for r in results)
        total_amount_bet = sum(r.decision.position_size for r in results)

        wins = [r for r in results if r.winning_trade]
        losses = [r for r in results if not r.winning_trade]

        largest_win = max((r.profit for r in wins), default=0.0)
        largest_loss = min((r.profit for r in losses), default=0.0)

        # Exit reason breakdown
        exit_reasons = {}
        for r in results:
            reason = r.exit_reason
            if reason not in exit_reasons:
                exit_reasons[reason] = {'count': 0, 'total_profit': 0.0}
            exit_reasons[reason]['count'] += 1
            exit_reasons[reason]['total_profit'] += r.profit

        # Direction breakdown
        direction_breakdown = {}
        for r in results:
            direction = r.decision.direction
            if direction not in direction_breakdown:
                direction_breakdown[direction] = {
                    'count': 0,
                    'wins': 0,
                    'total_profit': 0.0
                }
            direction_breakdown[direction]['count'] += 1
            if r.winning_trade:
                direction_breakdown[direction]['wins'] += 1
            direction_breakdown[direction]['total_profit'] += r.profit

        # Calculate win rates
        for direction, data in direction_breakdown.items():
            data['win_rate'] = (data['wins'] / data['count'] * 100) if data['count'] > 0 else 0.0

        return {
            'total_bets': total_bets,
            'total_profit': total_profit,
            'roi_pct': portfolio_metrics.get('roi_pct', 0.0),
            'win_rate': (num_wins / total_bets * 100) if total_bets > 0 else 0.0,
            'avg_profit_per_bet': total_profit / total_bets if total_bets > 0 else 0.0,
            'num_wins': num_wins,
            'num_losses': num_losses,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'max_drawdown': portfolio_metrics.get('max_drawdown', 0.0),
            'total_amount_bet': total_amount_bet,
            'final_bankroll': portfolio_metrics.get('final_bankroll', 0.0),
            'stopped_out': portfolio_metrics.get('stopped_out', False),
            'exit_reasons': exit_reasons,
            'direction_breakdown': direction_breakdown
        }

    def _create_report(
        self,
        metrics: Dict[str, Any],
        results: List[BettingResult],
        output_path: Path
    ):
        """
        Generate markdown betting report.

        Args:
            metrics: Calculated metrics
            results: Betting results
            output_path: Path to save report
        """
        report = []
        report.append("# Betting Performance Report")
        report.append("")
        report.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        report.append("---")
        report.append("")

        # Financial Summary
        report.append("## Financial Summary")
        report.append("")
        report.append(f"- **Total Profit/Loss**: ${metrics['total_profit']:.2f}")
        report.append(f"- **Total Amount Bet**: ${metrics['total_amount_bet']:.2f}")
        report.append(f"- **Return on Investment**: {metrics['roi_pct']:.1f}%")
        report.append(f"- **Final Bankroll**: ${metrics['final_bankroll']:.2f}")
        report.append(f"- **Maximum Drawdown**: {metrics['max_drawdown']:.1%}")
        report.append(f"- **Average Profit per Bet**: ${metrics['avg_profit_per_bet']:.2f}")
        report.append("")

        # Performance Metrics
        report.append("## Performance Metrics")
        report.append("")
        report.append(f"- **Total Bets**: {metrics['total_bets']}")
        report.append(f"- **Wins**: {metrics['num_wins']}")
        report.append(f"- **Losses**: {metrics['num_losses']}")
        report.append(f"- **Win Rate**: {metrics['win_rate']:.1f}%")
        report.append(f"- **Largest Win**: ${metrics['largest_win']:.2f}")
        report.append(f"- **Largest Loss**: ${metrics['largest_loss']:.2f}")
        report.append(f"- **Stopped Out**: {'Yes' if metrics['stopped_out'] else 'No'}")
        report.append("")

        # Exit Reason Breakdown
        report.append("## Exit Reason Breakdown")
        report.append("")
        report.append("| Reason | Count | Total Profit |")
        report.append("|--------|-------|--------------|")
        for reason, data in metrics['exit_reasons'].items():
            report.append(f"| {reason} | {data['count']} | ${data['total_profit']:.2f} |")
        report.append("")

        # Direction Breakdown
        report.append("## Direction Breakdown")
        report.append("")
        report.append("| Direction | Bets | Wins | Win Rate | Total Profit |")
        report.append("|-----------|------|------|----------|--------------|")
        for direction, data in metrics['direction_breakdown'].items():
            report.append(f"| {direction} | {data['count']} | {data['wins']} | {data['win_rate']:.1f}% | ${data['total_profit']:.2f} |")
        report.append("")

        # Individual Bet Details
        if results:
            report.append("## Bet Details")
            report.append("")
            report.append("| Connection Group | Direction | Entry | Exit | Reason | Profit | ROI |")
            report.append("|------------------|-----------|-------|------|--------|--------|-----|")
            for r in results:
                sign = "+" if r.profit >= 0 else ""
                report.append(
                    f"| {r.decision.connection_group} | {r.decision.direction} | "
                    f"${r.decision.entry_price:.2f} | ${r.exit_price:.2f} | "
                    f"{r.exit_reason} | {sign}${r.profit:.2f} | {r.roi_pct:.1f}% |"
                )
            report.append("")

        # Recommendations
        report.append("## Recommendations")
        report.append("")
        report.append(self._generate_recommendations(metrics, results))
        report.append("")

        # Write report
        with open(output_path, 'w') as f:
            f.write('\n'.join(report))

    def _generate_recommendations(
        self,
        metrics: Dict[str, Any],
        results: List[BettingResult]
    ) -> str:
        """
        Generate recommendations based on results.

        Args:
            metrics: Performance metrics
            results: Betting results

        Returns:
            Markdown-formatted recommendations
        """
        recommendations = []

        # Win rate analysis
        if metrics['win_rate'] < 50:
            recommendations.append(
                f"- **Low Win Rate ({metrics['win_rate']:.1f}%)**: "
                "Consider improving forecast accuracy or being more selective with bets."
            )
        elif metrics['win_rate'] > 70:
            recommendations.append(
                f"- **High Win Rate ({metrics['win_rate']:.1f}%)**: "
                "Good performance! Consider whether you're missing opportunities by being too conservative."
            )

        # Profit analysis
        if metrics['total_profit'] < 0:
            recommendations.append(
                f"- **Net Loss (${metrics['total_profit']:.2f})**: "
                "Review limit settings. Are stop-losses too tight? Are take-profit targets realistic?"
            )

        # Direction bias
        direction_breakdown = metrics.get('direction_breakdown', {})
        if len(direction_breakdown) == 2:
            long_count = direction_breakdown.get('LONG', {}).get('count', 0)
            short_count = direction_breakdown.get('SHORT', {}).get('count', 0)
            total = long_count + short_count
            if total > 0:
                long_pct = long_count / total * 100
                if long_pct > 70:
                    recommendations.append(
                        f"- **Long Bias ({long_pct:.1f}%)**: "
                        "System is heavily biased toward LONG positions. Ensure forecasts are well-calibrated."
                    )
                elif long_pct < 30:
                    recommendations.append(
                        f"- **Short Bias ({100-long_pct:.1f}%)**: "
                        "System is heavily biased toward SHORT positions. Ensure forecasts are well-calibrated."
                    )

        # Exit reason analysis
        exit_reasons = metrics.get('exit_reasons', {})
        stop_loss_count = exit_reasons.get('STOP_LOSS', {}).get('count', 0)
        take_profit_count = exit_reasons.get('TAKE_PROFIT', {}).get('count', 0)
        total_exits = stop_loss_count + take_profit_count

        if total_exits > 0:
            sl_pct = stop_loss_count / total_exits * 100
            if sl_pct > 60:
                recommendations.append(
                    f"- **Frequent Stop-Losses ({sl_pct:.1f}%)**: "
                    "Stop-loss limits are triggering frequently. Consider:\n"
                    "  - Widening stop-loss limits\n"
                    "  - Improving low forecast accuracy\n"
                    "  - Reducing position sizes"
                )

        if not recommendations:
            recommendations.append("- **Good Performance**: Continue with current strategy.")

        return '\n'.join(recommendations)

    def _save_detailed_results(
        self,
        results: List[BettingResult],
        metrics: Dict[str, Any],
        output_path: Path
    ):
        """
        Save detailed results as JSON.

        Args:
            results: Betting results
            metrics: Calculated metrics
            output_path: Path to save JSON
        """
        detailed = {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'bets': []
        }

        for r in results:
            detailed['bets'].append({
                'connection_group': r.decision.connection_group,
                'question_id': r.decision.question_id,
                'direction': r.decision.direction,
                'entry_price': r.decision.entry_price,
                'entry_time': r.decision.entry_time.isoformat(),
                'exit_price': r.exit_price,
                'exit_time': r.exit_time.isoformat() if r.exit_time else None,
                'exit_reason': r.exit_reason,
                'position_size': r.decision.position_size,
                'shares': r.decision.shares,
                'profit': r.profit,
                'roi_pct': r.roi_pct,
                'winning_trade': r.winning_trade,
                'forecasts': {
                    'binary': r.decision.binary_forecast,
                    'high': r.decision.high_forecast,
                    'low': r.decision.low_forecast
                },
                'kelly_edge': r.decision.kelly_edge,
                'candlesticks_checked': r.candlesticks_checked,
                'bankroll_after': r.bankroll_after,
                'stopped_out': r.stopped_out
            })

        with open(output_path, 'w') as f:
            json.dump(detailed, f, indent=2)
