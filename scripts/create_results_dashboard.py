#!/usr/bin/env python3
"""
Create comprehensive results dashboard showing:
1. All benchmark results with trajectories
2. Money made/lost based on forecasts
3. Decisions that would have been made
4. Comparison across models and datasets
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Any
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def load_all_benchmark_results(scores_dir: Path) -> List[Dict[str, Any]]:
    """Load all results.json files from scores directory."""
    results = []

    for bench_dir in scores_dir.glob("*"):
        if not bench_dir.is_dir():
            continue

        # Look for results.json
        results_file = bench_dir / "results.json"
        if results_file.exists():
            try:
                data = json.loads(results_file.read_text())
                data['benchmark_dir'] = bench_dir.name
                data['benchmark_path'] = bench_dir
                results.append(data)
            except Exception as e:
                print(f"Warning: Failed to load {results_file}: {e}")

    return results


def calculate_trading_profit(forecast_prob: float, actual_outcome: float,
                             bet_size: float = 1000.0) -> Dict[str, Any]:
    """
    Calculate profit/loss from a binary forecast.

    Simple Kelly-style betting:
    - Bet proportion based on edge: (prob * odds) - 1
    - Assume market odds at 50% (2.0 decimal odds)
    """
    # Assume fair market odds of 2.0 (50/50)
    market_odds = 2.0

    # Calculate edge
    if forecast_prob > 0.5:
        # Bet on YES
        edge = forecast_prob - 0.5
        bet_amount = bet_size * min(edge * 2, 0.25)  # Cap at 25% of bankroll

        if actual_outcome == 1.0:
            profit = bet_amount * (market_odds - 1)
        else:
            profit = -bet_amount

        decision = f"BET YES ${bet_amount:.2f}"
    elif forecast_prob < 0.5:
        # Bet on NO
        edge = 0.5 - forecast_prob
        bet_amount = bet_size * min(edge * 2, 0.25)

        if actual_outcome == 0.0:
            profit = bet_amount * (market_odds - 1)
        else:
            profit = -bet_amount

        decision = f"BET NO ${bet_amount:.2f}"
    else:
        profit = 0
        bet_amount = 0
        decision = "NO BET (50/50)"

    return {
        'decision': decision,
        'bet_amount': bet_amount,
        'profit': profit,
        'roi_pct': (profit / bet_amount * 100) if bet_amount > 0 else 0
    }


def analyze_forecast_performance(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze forecast performance and calculate financial outcomes."""
    total_questions = 0
    total_profit = 0
    total_bet = 0
    decisions = []

    for result in results:
        summary = result.get('summary', {})
        questions = result.get('questions', [])

        for q in questions:
            if q.get('resolution') is None or q.get('question_type') != 'binary':
                continue

            total_questions += 1
            prob = q.get('bot_prediction', 0.5)
            actual = q.get('resolution', 0.5)

            trading_result = calculate_trading_profit(prob, actual)
            total_profit += trading_result['profit']
            total_bet += trading_result['bet_amount']

            decisions.append({
                'question_id': q.get('question_id', 'unknown'),
                'platform': q.get('platform', 'unknown'),
                'forecast': prob,
                'actual': actual,
                'correct': (prob >= 0.5 and actual == 1.0) or (prob < 0.5 and actual == 0.0),
                **trading_result
            })

    return {
        'total_questions': total_questions,
        'total_profit': total_profit,
        'total_bet': total_bet,
        'roi_pct': (total_profit / total_bet * 100) if total_bet > 0 else 0,
        'avg_profit_per_question': total_profit / total_questions if total_questions > 0 else 0,
        'decisions': decisions,
        'num_correct': sum(1 for d in decisions if d['correct']),
        'accuracy_pct': sum(1 for d in decisions if d['correct']) / len(decisions) * 100 if decisions else 0
    }


def create_results_dashboard(results_dir: Path):
    """Create comprehensive results dashboard."""
    # Load all results
    scores_dir = results_dir.parent / "scores"
    if not scores_dir.exists():
        print(f"No scores directory found at {scores_dir}")
        return

    results = load_all_benchmark_results(scores_dir)
    if not results:
        print("No benchmark results found")
        return

    print(f"Found {len(results)} benchmark results")

    # Analyze performance
    analysis = analyze_forecast_performance(results)

    # Create results directory
    results_dir.mkdir(exist_ok=True, parents=True)

    # Generate summary report
    report_path = results_dir / "RESULTS_SUMMARY.md"
    with open(report_path, 'w') as f:
        f.write("# Forecasting Results Dashboard\n\n")
        f.write(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        f.write("## Financial Performance\n\n")
        f.write(f"- **Total Profit/Loss**: ${analysis['total_profit']:.2f}\n")
        f.write(f"- **Total Amount Bet**: ${analysis['total_bet']:.2f}\n")
        f.write(f"- **Return on Investment**: {analysis['roi_pct']:.1f}%\n")
        f.write(f"- **Average Profit per Question**: ${analysis['avg_profit_per_question']:.2f}\n\n")

        f.write("## Forecast Accuracy\n\n")
        f.write(f"- **Total Questions**: {analysis['total_questions']}\n")
        f.write(f"- **Correct Predictions**: {analysis['num_correct']}\n")
        f.write(f"- **Accuracy**: {analysis['accuracy_pct']:.1f}%\n\n")

        f.write("## Decisions Made\n\n")
        f.write("| Question ID | Platform | Forecast | Actual | Decision | Profit | ROI |\n")
        f.write("|-------------|----------|----------|--------|----------|--------|-----|\n")

        for decision in analysis['decisions']:
            f.write(f"| {decision['question_id']} | ")
            f.write(f"{decision['platform']} | ")
            f.write(f"{decision['forecast']:.2%} | ")
            f.write(f"{decision['actual']:.0f} | ")
            f.write(f"{decision['decision']} | ")
            f.write(f"${decision['profit']:.2f} | ")
            f.write(f"{decision['roi_pct']:.1f}% |\n")

        f.write("\n---\n\n")
        f.write("## Benchmark Details\n\n")

        for result in results:
            summary = result.get('summary', {})
            f.write(f"### {result['benchmark_dir']}\n\n")
            f.write(f"- **Platform**: {summary.get('platform', 'unknown')}\n")
            f.write(f"- **Model**: {summary.get('model', 'unknown')}\n")
            f.write(f"- **Monitor Model**: {summary.get('monitor_model', 'unknown')}\n")
            f.write(f"- **Questions**: {summary.get('num_questions', 0)}\n")
            f.write(f"- **Avg Score**: {summary.get('scoring', {}).get('avg_bot_score', 0):.2f}\n")
            f.write(f"- **Total Cost**: ${summary.get('tokens', {}).get('total_cost_usd', 0):.4f}\n")
            f.write(f"- **Path**: `{result['benchmark_path']}`\n\n")

    print(f"\n✅ Results dashboard created at: {report_path}")
    print(f"\n📊 Financial Summary:")
    print(f"   Total Profit: ${analysis['total_profit']:.2f}")
    print(f"   ROI: {analysis['roi_pct']:.1f}%")
    print(f"   Accuracy: {analysis['accuracy_pct']:.1f}%")

    # Create visualizations
    create_profit_chart(analysis, results_dir)
    create_accuracy_chart(analysis, results_dir)

    return analysis


def create_profit_chart(analysis: Dict[str, Any], output_dir: Path):
    """Create profit/loss visualization."""
    decisions = analysis['decisions']

    if not decisions:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # Cumulative profit over time
    cumulative_profit = []
    total = 0
    for d in decisions:
        total += d['profit']
        cumulative_profit.append(total)

    ax1.plot(range(1, len(cumulative_profit) + 1), cumulative_profit,
             marker='o', linewidth=2, markersize=6, color='#2E86AB')
    ax1.axhline(y=0, color='r', linestyle='--', alpha=0.5)
    ax1.set_xlabel('Question Number', fontsize=12)
    ax1.set_ylabel('Cumulative Profit ($)', fontsize=12)
    ax1.set_title('Cumulative Profit/Loss Over Time', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)

    # Profit distribution
    profits = [d['profit'] for d in decisions]
    colors = ['green' if p > 0 else 'red' for p in profits]
    ax2.bar(range(1, len(profits) + 1), profits, color=colors, alpha=0.7)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.set_xlabel('Question Number', fontsize=12)
    ax2.set_ylabel('Profit ($)', fontsize=12)
    ax2.set_title('Per-Question Profit/Loss', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    output_path = output_dir / 'profit_analysis.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"   Created profit chart: {output_path}")


def create_accuracy_chart(analysis: Dict[str, Any], output_dir: Path):
    """Create accuracy visualization."""
    decisions = analysis['decisions']

    if not decisions:
        return

    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    # Group by platform
    platforms = {}
    for d in decisions:
        platform = d['platform']
        if platform not in platforms:
            platforms[platform] = {'correct': 0, 'total': 0}
        platforms[platform]['total'] += 1
        if d['correct']:
            platforms[platform]['correct'] += 1

    platform_names = list(platforms.keys())
    accuracies = [platforms[p]['correct'] / platforms[p]['total'] * 100
                  for p in platform_names]
    counts = [platforms[p]['total'] for p in platform_names]

    bars = ax.bar(platform_names, accuracies, alpha=0.7, color='#A23B72')
    ax.axhline(y=50, color='red', linestyle='--', alpha=0.5, label='Random Baseline (50%)')
    ax.set_ylabel('Accuracy (%)', fontsize=12)
    ax.set_title('Forecast Accuracy by Platform', fontsize=14, fontweight='bold')
    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    # Add count labels on bars
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 2,
                f'n={count}', ha='center', va='bottom', fontsize=10)

    plt.tight_layout()
    output_path = output_dir / 'accuracy_by_platform.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"   Created accuracy chart: {output_path}")


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    results_dir = project_root / "results"

    print("=" * 80)
    print("CREATING RESULTS DASHBOARD")
    print("=" * 80)

    analysis = create_results_dashboard(results_dir)

    print("\n" + "=" * 80)
    print("DASHBOARD COMPLETE")
    print("=" * 80)
    print(f"\nView results at: {results_dir / 'RESULTS_SUMMARY.md'}")
