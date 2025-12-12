"""
Kalshi Trading Scoring and Reporting

Creates score folders, reports, and visualizations for Kalshi multi-question
trading backtests (end + high + low questions per market).

Follows the same structure as test_forecast.py for Metaculus:
- scores/kalshi/<timestamp>_<model>/ folder
- Per-question subfolders with report.md, result.json, submission.json
- Aggregate graphs organized by question type
- evaluation_log.txt for full console capture
"""

import io
import sys
import json
import shutil
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


# =============================================================================
# TeeLogger - Capture stdout to file while still printing to console
# =============================================================================

class TeeLogger:
    """
    Tee stdout to both console and a file.

    Usage:
        tee = TeeLogger("output.txt")
        tee.start()
        print("This goes to both console and file")
        tee.stop()
    """
    def __init__(self, filepath: Path):
        self.filepath = Path(filepath)
        self.file = None
        self.original_stdout = None

    def start(self):
        """Start capturing stdout."""
        self.original_stdout = sys.stdout
        self.file = open(self.filepath, 'w', encoding='utf-8')
        sys.stdout = self

    def stop(self):
        """Stop capturing and restore original stdout."""
        if self.original_stdout:
            sys.stdout = self.original_stdout
        if self.file:
            self.file.close()

    def write(self, text):
        """Write to both console and file."""
        if self.original_stdout:
            self.original_stdout.write(text)
        if self.file:
            self.file.write(text)
            self.file.flush()  # Ensure immediate write

    def flush(self):
        """Flush both streams."""
        if self.original_stdout:
            self.original_stdout.flush()
        if self.file:
            self.file.flush()


# =============================================================================
# Question Type Mapping
# =============================================================================

QUESTION_TYPE_MAP = {
    'end': 'end_binary',
    'high': 'high_numeric',
    'low': 'low_numeric',
}


# =============================================================================
# Artifact Copying
# =============================================================================

def _copy_kalshi_artifacts_to_scores(
    agent_output_dir: Optional[Path],
    scores_dir: Path,
    ticker: str,
    qtype: str,  # 'end_binary', 'high_numeric', 'low_numeric'
) -> None:
    """
    Copy conversation logs, monitor logs, and checkpoints from agent output to scores folder.

    Creates a subfolder for each question with:
    - conversation_logs/ (main_agent.md, subagent_*.md)
    - monitor_logs/ (iter_01_critique.md, iter_02_critique.md, ...)
    - checkpoints/ (if any were saved)

    Args:
        agent_output_dir: The agent's research folder (shared across all 3 questions)
        scores_dir: The scores/kalshi/<timestamp>_<model>/ folder
        ticker: Market ticker
        qtype: Question type suffix (end_binary, high_numeric, low_numeric)
    """
    # Create question-specific folder in scores
    question_folder = scores_dir / f"{ticker}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    if agent_output_dir is None or not Path(agent_output_dir).exists():
        return

    agent_output_dir = Path(agent_output_dir)

    # Copy conversation_logs if they exist
    conv_logs_src = agent_output_dir / "conversation_logs"
    if conv_logs_src.exists():
        conv_logs_dst = question_folder / "conversation_logs"
        if conv_logs_dst.exists():
            shutil.rmtree(conv_logs_dst)
        shutil.copytree(conv_logs_src, conv_logs_dst)
        print(f"  📝 Copied conversation logs to {question_folder.name}/")

    # Copy monitor_logs if they exist
    monitor_logs_src = agent_output_dir / "monitor_logs"
    if monitor_logs_src.exists():
        monitor_logs_dst = question_folder / "monitor_logs"
        if monitor_logs_dst.exists():
            shutil.rmtree(monitor_logs_dst)
        shutil.copytree(monitor_logs_src, monitor_logs_dst)
        print(f"  🔍 Copied monitor logs to {question_folder.name}/")

    # Copy checkpoints if they exist
    checkpoints_src = agent_output_dir / "checkpoints"
    if checkpoints_src.exists():
        checkpoints_dst = question_folder / "checkpoints"
        if checkpoints_dst.exists():
            shutil.rmtree(checkpoints_dst)
        shutil.copytree(checkpoints_src, checkpoints_dst)
        print(f"  📸 Copied checkpoints to {question_folder.name}/")


# =============================================================================
# Report Generation
# =============================================================================

def _generate_kalshi_question_report(
    scores_dir: Path,
    ticker: str,
    qtype: str,  # 'end_binary', 'high_numeric', 'low_numeric'
    market_result: dict,
    question_score: dict,
    prediction: Any,
    agent_output_dir: Optional[str] = None,
) -> Path:
    """
    Generate report.md for a single question within a market.

    Args:
        scores_dir: The scores/kalshi/<timestamp>_<model>/ folder
        ticker: Market ticker
        qtype: Question type suffix
        market_result: Full market result dict
        question_score: Score dict for this specific question
        prediction: Prediction value (float for binary, dict with median for numeric)
        agent_output_dir: Optional path to research folder

    Returns:
        Path to generated report.md
    """
    question_folder = scores_dir / f"{ticker}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    title = market_result.get('title', ticker)
    category = market_result.get('category', 'Unknown')
    prediction_date = market_result.get('prediction_date', 'Unknown')
    horizon_days = market_result.get('horizon_days', 5)

    # Determine question-specific info
    if qtype == 'end_binary':
        pred_value = prediction if isinstance(prediction, (int, float)) else prediction.get('probability', 0.5)
        outcome = question_score.get('outcome', False)
        outcome_str = 'YES' if outcome else 'NO'
        score_str = f"Brier Score: {question_score.get('brier', 0):.4f}"
        correct = question_score.get('correct', False)
        correct_str = 'Yes' if correct else 'No'
        pred_str = f"{pred_value:.1%}"

        details = f"""## Prediction Details
- **Prediction:** {pred_str}
- **Outcome:** {outcome_str}
- **{score_str}**
- **Correct:** {correct_str}
"""
    else:  # numeric (high or low)
        pred_value = prediction.get('median', 0.5) if isinstance(prediction, dict) else prediction
        outcome = question_score.get('outcome', 0)
        sq_err = question_score.get('squared_error', 0)
        abs_err = question_score.get('absolute_error', 0)
        pred_str = f"{pred_value:.3f} ({pred_value:.1%})"
        outcome_str = f"{outcome:.3f} ({outcome:.1%})"

        details = f"""## Prediction Details
- **Prediction:** {pred_str}
- **Actual:** {outcome_str}
- **Squared Error:** {sq_err:.6f}
- **Absolute Error:** {abs_err:.4f}
"""

    # Build report
    report_lines = [
        f"# {ticker} - {qtype}",
        "",
        f"**Market:** {title}",
        f"**Category:** {category}",
        f"**Prediction Date:** {prediction_date}",
        f"**Horizon:** {horizon_days} days",
        "",
        details,
    ]

    # Add links section
    if agent_output_dir:
        report_lines.extend([
            "## Links",
            f"- [Research Folder]({agent_output_dir})",
            "",
        ])

    # Check for conversation logs
    conv_logs = question_folder / "conversation_logs"
    if conv_logs.exists():
        log_files = sorted(conv_logs.glob("*.md"))
        if log_files:
            report_lines.append("## Conversation Logs")
            for f in log_files:
                report_lines.append(f"- [{f.stem}](conversation_logs/{f.name})")
            report_lines.append("")

    # Check for monitor logs
    monitor_logs = question_folder / "monitor_logs"
    if monitor_logs.exists():
        log_files = sorted(monitor_logs.glob("*.md"))
        if log_files:
            report_lines.append("## Monitor Logs")
            for f in log_files:
                report_lines.append(f"- [{f.stem}](monitor_logs/{f.name})")
            report_lines.append("")

    report_path = question_folder / "report.md"
    report_path.write_text("\n".join(report_lines))
    return report_path


def _save_question_submission(
    scores_dir: Path,
    ticker: str,
    qtype: str,
    prediction: Any,
    question_score: dict,
    market_result: dict,
) -> Path:
    """Save submission.json for a single question."""
    question_folder = scores_dir / f"{ticker}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    if qtype == 'end_binary':
        submission = {
            'question_type': 'binary',
            'probability': prediction if isinstance(prediction, (int, float)) else prediction.get('probability', 0.5),
            'ticker': ticker,
            'market_title': market_result.get('title'),
        }
    else:
        submission = {
            'question_type': 'numeric',
            'median': prediction.get('median', 0.5) if isinstance(prediction, dict) else prediction,
            'ticker': ticker,
            'market_title': market_result.get('title'),
        }

    submission_path = question_folder / "submission.json"
    with open(submission_path, 'w') as f:
        json.dump(submission, f, indent=2, default=str)
    return submission_path


def _save_question_result(
    scores_dir: Path,
    ticker: str,
    qtype: str,
    prediction: Any,
    question_score: dict,
    market_result: dict,
) -> Path:
    """Save result.json for a single question (similar to EvaluationResult)."""
    question_folder = scores_dir / f"{ticker}_{qtype}"
    question_folder.mkdir(parents=True, exist_ok=True)

    result = {
        'ticker': ticker,
        'question_type': 'binary' if qtype == 'end_binary' else 'numeric',
        'qtype_suffix': qtype,
        'market_title': market_result.get('title'),
        'category': market_result.get('category'),
        'prediction_date': market_result.get('prediction_date'),
        'horizon_days': market_result.get('horizon_days'),
        'prediction': prediction if isinstance(prediction, (int, float)) else prediction.get('median', 0.5),
        'outcome': question_score.get('outcome'),
        'score': question_score,
    }

    result_path = question_folder / "result.json"
    with open(result_path, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    return result_path


def _generate_kalshi_readme(
    scores_dir: Path,
    results: list[dict],
    config: dict,
) -> Path:
    """
    Generate README.md with overall summary.

    Args:
        scores_dir: The scores/kalshi/<timestamp>_<model>/ folder
        results: List of successful market result dicts
        config: Benchmark configuration

    Returns:
        Path to generated README.md
    """
    timestamp = scores_dir.name.split("_agent-")[0] if "_agent-" in scores_dir.name else datetime.now().strftime("%Y-%m-%d")
    model = config.get('model', 'unknown')
    monitor_model = config.get('monitor_model', 'none')
    horizon = config.get('horizon_days', 5)
    lookback = config.get('lookback_days', 7)

    # Calculate aggregate statistics
    successful = [r for r in results if r.get('success')]

    if successful:
        # Binary (end) stats
        end_scores = [r['scores']['end'] for r in successful]
        binary_correct = sum(1 for s in end_scores if s.get('correct'))
        binary_total = len(end_scores)
        avg_brier = sum(s.get('brier', 0) for s in end_scores) / len(end_scores)

        # Numeric (high/low) stats
        high_scores = [r['scores']['high'] for r in successful]
        low_scores = [r['scores']['low'] for r in successful]
        high_mae = sum(s.get('absolute_error', 0) for s in high_scores) / len(high_scores)
        low_mae = sum(s.get('absolute_error', 0) for s in low_scores) / len(low_scores)
    else:
        binary_correct = binary_total = 0
        avg_brier = high_mae = low_mae = 0

    lines = [
        f"# Kalshi Trading Backtest: {timestamp}",
        "",
        f"**Agent Model:** {model}",
        f"**Monitor Model:** {monitor_model}",
        f"**Markets:** {len(successful)}",
        f"**Horizon:** {horizon} days",
        f"**Lookback:** {lookback} days",
        "",
        "## Summary",
        "",
        "### Binary (End) Question",
        f"- Accuracy: {binary_correct}/{binary_total} ({binary_correct/binary_total:.1%})" if binary_total else "- No results",
        f"- Avg Brier: {avg_brier:.4f}" if successful else "",
        "",
        "### Numeric Questions",
        f"- HIGH MAE: {high_mae:.4f}",
        f"- LOW MAE: {low_mae:.4f}",
        f"- Combined MAE: {(high_mae + low_mae) / 2:.4f}",
        "",
        "## Per-Market Results",
        "",
        "| Ticker | Category | End | High Err | Low Err |",
        "|--------|----------|-----|----------|---------|",
    ]

    for r in successful:
        end_correct = "✓" if r['scores']['end'].get('correct') else "✗"
        high_err = r['scores']['high'].get('absolute_error', 0)
        low_err = r['scores']['low'].get('absolute_error', 0)
        cat = r.get('category', '')[:15]
        lines.append(
            f"| [{r['ticker']}]({r['ticker']}_end_binary/) | {cat} | {end_correct} | "
            f"{high_err:.3f} | {low_err:.3f} |"
        )

    lines.extend([
        "",
        "## Graphs",
        "- [Binary (End) Graphs](graphs/end_binary/)",
        "- [High Numeric Graphs](graphs/high_numeric/)",
        "- [Low Numeric Graphs](graphs/low_numeric/)",
        "",
    ])

    readme_path = scores_dir / "README.md"
    readme_path.write_text("\n".join(lines))
    return readme_path


# =============================================================================
# Graph Generation
# =============================================================================

def plot_binary_aggregate(results: list[dict], output_dir: Path) -> bool:
    """
    Generate aggregate graphs for binary (end) questions.

    Creates:
    - bar_comparison.png: Correct vs incorrect bar chart
    - brier_distribution.png: Histogram of Brier scores

    Args:
        results: List of successful market result dicts
        output_dir: The scores/kalshi/<timestamp>_<model>/ folder

    Returns:
        True if charts were generated
    """
    if not HAS_MATPLOTLIB or not results:
        return False

    graphs_dir = output_dir / "graphs" / "end_binary"
    graphs_dir.mkdir(parents=True, exist_ok=True)

    end_scores = [r['scores']['end'] for r in results if r.get('success')]
    if not end_scores:
        return False

    # 1. Bar comparison: correct vs incorrect
    fig, ax = plt.subplots(figsize=(8, 6))
    correct = sum(1 for s in end_scores if s.get('correct'))
    incorrect = len(end_scores) - correct
    ax.bar(['Correct', 'Incorrect'], [correct, incorrect], color=['green', 'red'])
    ax.set_ylabel('Count')
    ax.set_title(f'End (Binary) Accuracy: {correct}/{len(end_scores)} ({correct/len(end_scores):.1%})')
    plt.tight_layout()
    plt.savefig(graphs_dir / "bar_comparison.png", dpi=150, bbox_inches='tight')
    plt.close(fig)

    # 2. Brier score distribution
    fig, ax = plt.subplots(figsize=(8, 6))
    brier_scores = [s.get('brier', 0) for s in end_scores]
    ax.hist(brier_scores, bins=min(20, len(brier_scores)), color='steelblue', edgecolor='black', alpha=0.7)
    ax.axvline(x=np.mean(brier_scores), color='red', linestyle='--',
               label=f'Mean: {np.mean(brier_scores):.4f}')
    ax.set_xlabel('Brier Score')
    ax.set_ylabel('Count')
    ax.set_title('End (Binary) Brier Score Distribution')
    ax.legend()
    plt.tight_layout()
    plt.savefig(graphs_dir / "brier_distribution.png", dpi=150, bbox_inches='tight')
    plt.close(fig)

    print(f"  📊 Generated binary graphs in {graphs_dir}")
    return True


def plot_numeric_aggregate(results: list[dict], qtype: str, output_dir: Path) -> bool:
    """
    Generate aggregate graphs for numeric (high/low) questions.

    Creates:
    - scatter_pred_vs_actual.png: Predicted vs actual scatter plot
    - error_distribution.png: Histogram of absolute errors

    Args:
        results: List of successful market result dicts
        qtype: 'high' or 'low'
        output_dir: The scores/kalshi/<timestamp>_<model>/ folder

    Returns:
        True if charts were generated
    """
    if not HAS_MATPLOTLIB or not results:
        return False

    qtype_suffix = f"{qtype}_numeric"
    graphs_dir = output_dir / "graphs" / qtype_suffix
    graphs_dir.mkdir(parents=True, exist_ok=True)

    scores = [r['scores'][qtype] for r in results if r.get('success')]
    predictions = []
    for r in results:
        if not r.get('success'):
            continue
        pred = r['predictions'].get(qtype, {})
        if isinstance(pred, dict):
            predictions.append(pred.get('median', 0.5))
        else:
            predictions.append(pred)

    if not scores or not predictions:
        return False

    actuals = [s.get('outcome', 0) for s in scores]

    # 1. Scatter plot: predicted vs actual
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.scatter(actuals, predictions, alpha=0.6, c='steelblue' if qtype == 'high' else 'coral')
    ax.plot([0, 1], [0, 1], 'r--', label='Perfect prediction')
    ax.set_xlabel(f'Actual {qtype.upper()}')
    ax.set_ylabel(f'Predicted {qtype.upper()}')
    mae = np.mean([abs(p - a) for p, a in zip(predictions, actuals)])
    ax.set_title(f'{qtype.upper()}: Predicted vs Actual (MAE: {mae:.4f})')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(graphs_dir / "scatter_pred_vs_actual.png", dpi=150, bbox_inches='tight')
    plt.close(fig)

    # 2. Error distribution
    fig, ax = plt.subplots(figsize=(8, 6))
    errors = [s.get('absolute_error', 0) for s in scores]
    ax.hist(errors, bins=min(20, len(errors)), color='steelblue' if qtype == 'high' else 'coral',
            edgecolor='black', alpha=0.7)
    ax.axvline(x=np.mean(errors), color='red', linestyle='--',
               label=f'Mean: {np.mean(errors):.4f}')
    ax.set_xlabel('Absolute Error')
    ax.set_ylabel('Count')
    ax.set_title(f'{qtype.upper()} Absolute Error Distribution')
    ax.legend()
    plt.tight_layout()
    plt.savefig(graphs_dir / "error_distribution.png", dpi=150, bbox_inches='tight')
    plt.close(fig)

    print(f"  📊 Generated {qtype} numeric graphs in {graphs_dir}")
    return True


# =============================================================================
# Main Entry Point
# =============================================================================

def create_kalshi_scores_folder(
    results: list[dict],
    config: dict,
    agent_output_dirs: Optional[Dict[str, Path]] = None,
    base_folder: str = "scores/kalshi",
) -> Path:
    """
    Create complete scores folder structure for Kalshi trading backtest.

    For each market:
    1. Create 3 question folders (end_binary, high_numeric, low_numeric)
    2. Copy artifacts from shared agent run
    3. Generate per-question reports, result.json, submission.json

    Then:
    4. Generate aggregate graphs in graphs/<type>/
    5. Generate README.md
    6. Save full results.json

    Args:
        results: List of result dicts from run_benchmark()
        config: Benchmark configuration dict
        agent_output_dirs: Optional dict mapping ticker -> research folder path
        base_folder: Base folder for scores (default: "scores/kalshi")

    Returns:
        Path to created scores folder
    """
    if agent_output_dirs is None:
        agent_output_dirs = {}

    # Create timestamp-based folder with agent and monitor model
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    model = config.get('model', 'unknown').replace('/', '_')
    monitor_model = config.get('monitor_model', 'none').replace('/', '_')
    folder_name = f"{timestamp}_agent-{model}_monitor-{monitor_model}"
    scores_dir = Path(base_folder) / folder_name
    scores_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n📁 Creating scores folder: {scores_dir}")

    # Process each market
    successful = [r for r in results if r.get('success')]

    for r in successful:
        ticker = r['ticker']
        predictions = r.get('predictions', {})
        scores = r.get('scores', {})
        agent_output_dir = agent_output_dirs.get(ticker)

        print(f"\n  Processing {ticker}...")

        # Create folders and files for each question type
        for qtype_short, qtype_full in QUESTION_TYPE_MAP.items():
            pred = predictions.get(qtype_short)
            score = scores.get(qtype_short, {})

            # Copy artifacts (only once per market, to end_binary folder)
            if qtype_short == 'end' and agent_output_dir:
                _copy_kalshi_artifacts_to_scores(
                    agent_output_dir=agent_output_dir,
                    scores_dir=scores_dir,
                    ticker=ticker,
                    qtype=qtype_full,
                )
            elif agent_output_dir:
                # For high/low, just copy conversation logs (shared research)
                _copy_kalshi_artifacts_to_scores(
                    agent_output_dir=agent_output_dir,
                    scores_dir=scores_dir,
                    ticker=ticker,
                    qtype=qtype_full,
                )

            # Generate report
            _generate_kalshi_question_report(
                scores_dir=scores_dir,
                ticker=ticker,
                qtype=qtype_full,
                market_result=r,
                question_score=score,
                prediction=pred,
                agent_output_dir=str(agent_output_dir) if agent_output_dir else None,
            )

            # Save submission.json
            _save_question_submission(
                scores_dir=scores_dir,
                ticker=ticker,
                qtype=qtype_full,
                prediction=pred,
                question_score=score,
                market_result=r,
            )

            # Save result.json
            _save_question_result(
                scores_dir=scores_dir,
                ticker=ticker,
                qtype=qtype_full,
                prediction=pred,
                question_score=score,
                market_result=r,
            )

    # Generate aggregate graphs
    print(f"\n📊 Generating aggregate graphs...")
    plot_binary_aggregate(successful, scores_dir)
    plot_numeric_aggregate(successful, 'high', scores_dir)
    plot_numeric_aggregate(successful, 'low', scores_dir)

    # Generate README
    _generate_kalshi_readme(scores_dir, results, config)

    # Save full results.json
    results_path = scores_dir / "results.json"
    with open(results_path, 'w') as f:
        json.dump({
            'config': config,
            'results': results,
            'summary': {
                'total_markets': len(results),
                'successful': len(successful),
                'failed': len(results) - len(successful),
            }
        }, f, indent=2, default=str)

    print(f"\n✅ Scores saved to: {scores_dir}")
    return scores_dir
