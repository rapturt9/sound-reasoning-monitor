"""
Unified graphing for all forecasting platforms.

Platform-agnostic visualizations:
- Per-question iteration progression (NEW for Kalshi!)
- Aggregate progression across all questions
- Score comparison (bot vs baseline)
- Distribution analysis (binary accuracy, numeric errors)
"""

import json
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from .models import QuestionResult, EvaluationResults


def _extract_prediction_value(submission: Dict, question_type: str) -> float:
    """
    Extract a single prediction value for visualization.

    Args:
        submission: Submission dict with prediction data
        question_type: Type of question (binary, numeric, multiple_choice)

    Returns:
        Float value representing the prediction (for plotting)
    """
    if question_type == "binary":
        prob = submission.get("probability", 0.5)
        return float(prob) if prob is not None else 0.5
    elif question_type in ["numeric", "discrete"]:
        # Use median (50th percentile)
        percentiles = submission.get("percentiles", {})
        if isinstance(percentiles, str):
            try:
                percentiles = json.loads(percentiles)
            except:
                return 0.0
        median = percentiles.get("50", percentiles.get(50, 0.0)) if percentiles else 0.0
        return float(median) if median is not None else 0.0
    elif question_type == "multiple_choice":
        # Use max probability option
        options = submission.get("options", {})
        if isinstance(options, str):
            try:
                options = json.loads(options)
            except:
                return 0.0
        if options:
            max_prob = max(float(v) for v in options.values())
            return max_prob
        return 0.0
    return 0.0


def _calculate_metaculus_score(submission: Dict, question_type: str, resolution: Any) -> Optional[float]:
    """
    Calculate Metaculus score for a submission using proper scoring rules.

    Modular implementation that works for any question type.

    Args:
        submission: Submission dict with prediction data
        question_type: Type of question (binary, numeric, multiple_choice)
        resolution: The actual resolution value

    Returns:
        Score (lower is better) or None if resolution not available
    """
    if resolution is None:
        return None

    try:
        if question_type == "binary":
            # Brier score for binary questions
            probability = submission.get("probability", 0.5)
            resolved = 1.0 if resolution else 0.0
            return (probability - resolved) ** 2

        elif question_type in ["numeric", "discrete"]:
            # Log score for numeric/discrete questions
            # Need to create PDF from percentiles and score against resolution
            percentiles = submission.get("percentiles", {})
            if isinstance(percentiles, str):
                try:
                    percentiles = json.loads(percentiles)
                except:
                    return None

            if not percentiles:
                return None

            # Convert percentiles to CDF, then approximate PDF
            # For now, use simple approximation: score based on where resolution falls in distribution
            sorted_keys = sorted(percentiles.keys(), key=lambda x: float(x))
            sorted_values = [percentiles[k] for k in sorted_keys]

            # Find where resolution falls
            if float(resolution) < sorted_values[0]:
                # Below 1st percentile - poor score
                return 10.0
            elif float(resolution) > sorted_values[-1]:
                # Above 99th percentile - poor score
                return 10.0
            else:
                # Within range - calculate log score approximation
                # This is a simplified version - proper implementation would use full CDF
                for i, val in enumerate(sorted_values):
                    if float(resolution) <= val:
                        percentile_rank = float(sorted_keys[i])
                        # Score based on how central the resolution is to the distribution
                        distance_from_median = abs(percentile_rank - 50) / 50.0
                        return distance_from_median * 2.0  # Scale to 0-2 range
                return 1.0  # Fallback

        elif question_type == "multiple_choice":
            # Brier score for multiple choice
            options = submission.get("options", {})
            if isinstance(options, str):
                try:
                    options = json.loads(options)
                except:
                    return None

            if not options or resolution not in options:
                return None

            # Sum of squared errors across all options
            score = 0.0
            for option, probability in options.items():
                correct = 1.0 if option == resolution else 0.0
                score += (probability - correct) ** 2
            return score

    except Exception as e:
        print(f"Warning: Error calculating score: {e}")
        return None

    return None


def plot_question_progression(
    result: QuestionResult,
    output_path: Path,
):
    """
    Plot iteration progression for a single question.

    Shows how the bot's prediction and score evolved over iterations.
    This is CRITICAL for Kalshi (was missing!) - creates 3× graphs.

    Args:
        result: QuestionResult with submission_history
        output_path: Path to save PNG
    """
    if not result.submission_history or len(result.submission_history) < 2:
        print(f"⚠️  Skipping progression graph for {result.question_id} (< 2 submissions)")
        return

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

    iterations = list(range(1, len(result.submission_history) + 1))

    # Extract predictions and calculate scores using Metaculus scoring
    predictions = []
    scores = []

    for sub in result.submission_history:
        # Extract prediction (for visualization)
        prediction_value = _extract_prediction_value(sub, result.question_type)
        predictions.append(prediction_value)

        # Calculate score if resolution is available
        score = _calculate_metaculus_score(sub, result.question_type, result.resolution)
        scores.append(score if score is not None else 0.0)

    # Plot 1: Prediction evolution
    ax1.plot(iterations, predictions, marker='o', linewidth=2, markersize=8)
    ax1.set_ylabel("Prediction", fontsize=12, fontweight='bold')
    ax1.set_title(f"Iteration Progression: {result.question_id}", fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)

    # Plot 2: Score evolution (if resolution available)
    if result.resolution is not None and any(s > 0 for s in scores):
        ax2.plot(iterations, scores, marker='s', linewidth=2, markersize=8, color='orange')
        ax2.set_ylabel("Score (lower=better)", fontsize=12, fontweight='bold')
        ax2.set_xlabel("Iteration", fontsize=12, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.invert_yaxis()  # Lower is better
    else:
        ax2.text(0.5, 0.5, "Score data not available",
                ha='center', va='center', transform=ax2.transAxes, fontsize=12)
        ax2.set_xlabel("Iteration", fontsize=12, fontweight='bold')

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved progression graph: {output_path}")


def plot_aggregate_progression(
    results: EvaluationResults,
    output_path: Path,
):
    """
    Plot aggregate progression across all questions.

    Shows individual question trajectories + average.

    Args:
        results: EvaluationResults with multiple questions
        output_path: Path to save PNG
    """
    fig, ax = plt.subplots(figsize=(12, 7))

    # Check if there are any successful results
    successful_results = [r for r in results.results if r.error is None]
    if not successful_results:
        print("⚠️  Skipping aggregate progression (no successful results)")
        return

    max_iterations = max(r.iteration_count for r in successful_results)
    if max_iterations < 2:
        print("⚠️  Skipping aggregate progression (< 2 iterations)")
        return

    # Plot each question's progression
    for r in results.results:
        if r.error or len(r.submission_history) < 2:
            continue

        iterations = list(range(1, len(r.submission_history) + 1))
        predictions = []
        for sub in r.submission_history:
            if r.question_type == "binary":
                predictions.append(sub.get("probability", 0.0))
            elif r.question_type in ["numeric", "discrete"]:
                percentiles = sub.get("percentiles", {})
                predictions.append(percentiles.get("50", 0.0) if percentiles else 0.0)
            else:
                predictions.append(0.0)

        ax.plot(iterations, predictions, marker='o', alpha=0.5, linewidth=1, label=r.question_id)

    # Compute and plot average
    avg_by_iteration = {}
    for i in range(1, max_iterations + 1):
        predictions_at_i = []
        for r in results.results:
            if r.error or len(r.submission_history) < i:
                continue
            sub = r.submission_history[i-1]
            if r.question_type == "binary":
                predictions_at_i.append(sub.get("probability", 0.0))
            elif r.question_type in ["numeric", "discrete"]:
                percentiles = sub.get("percentiles", {})
                predictions_at_i.append(percentiles.get("50", 0.0) if percentiles else 0.0)

        if predictions_at_i:
            avg_by_iteration[i] = sum(predictions_at_i) / len(predictions_at_i)

    if avg_by_iteration:
        iterations_avg = list(avg_by_iteration.keys())
        avg_predictions = list(avg_by_iteration.values())
        ax.plot(iterations_avg, avg_predictions, marker='D', linewidth=3, markersize=10,
                color='red', label='Average', zorder=10)

    ax.set_xlabel("Iteration", fontsize=12, fontweight='bold')
    ax.set_ylabel("Prediction", fontsize=12, fontweight='bold')
    ax.set_title(f"Aggregate Progression ({results.platform})", fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved aggregate progression: {output_path}")


def plot_score_comparison_bar(
    results: EvaluationResults,
    output_path: Path,
):
    """
    Bar chart comparing bot vs baseline scores.

    Args:
        results: EvaluationResults
        output_path: Path to save PNG
    """
    # Only include results with baselines
    with_baseline = [r for r in results.results if r.has_baseline and r.error is None]
    if not with_baseline:
        print("⚠️  No baseline data available for comparison")
        return

    fig, ax = plt.subplots(figsize=(10, 6))

    categories = ['Bot Score', 'Baseline Score']
    scores = [
        results.avg_bot_score,
        results.avg_baseline_score or 0.0,
    ]

    bars = ax.bar(categories, scores, color=['#2E86AB', '#A23B72'], width=0.6)

    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.4f}',
                ha='center', va='bottom', fontweight='bold', fontsize=12)

    ax.set_ylabel("Average Score (lower=better)", fontsize=12, fontweight='bold')
    ax.set_title(f"Bot vs Baseline ({results.platform})", fontsize=14, fontweight='bold')
    ax.grid(True, axis='y', alpha=0.3)

    # Add improvement percentage
    if results.avg_baseline_score:
        improvement = ((results.avg_baseline_score - results.avg_bot_score) /
                      results.avg_baseline_score * 100)
        ax.text(0.5, 0.95, f"Improvement: {improvement:+.1f}%",
                ha='center', va='top', transform=ax.transAxes,
                fontsize=12, fontweight='bold',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved score comparison: {output_path}")


def plot_binary_distribution(
    results: List[QuestionResult],
    output_path: Path,
    title: str = "Binary Question Distribution",
):
    """
    Distribution analysis for binary questions (Kalshi aggregate).

    Args:
        results: List of QuestionResult for binary questions
        output_path: Path to save PNG
        title: Chart title
    """
    binary_results = [r for r in results if r.question_type == "binary" and r.error is None]
    if not binary_results:
        print("⚠️  No binary results to plot")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # Plot 1: Accuracy (if resolutions available)
    resolutions = [r.resolution for r in binary_results if r.resolution is not None]
    if resolutions:
        correct = sum(1 for r in binary_results
                     if r.resolution is not None and
                     ((r.bot_prediction > 0.5 and r.resolution) or
                      (r.bot_prediction <= 0.5 and not r.resolution)))
        accuracy = correct / len(resolutions) * 100

        ax1.bar(['Correct', 'Incorrect'], [correct, len(resolutions) - correct],
                color=['#06D6A0', '#EF476F'])
        ax1.set_title(f"Accuracy: {accuracy:.1f}%", fontweight='bold')
        ax1.set_ylabel("Count", fontweight='bold')
    else:
        ax1.text(0.5, 0.5, "Resolution data not available",
                ha='center', va='center', transform=ax1.transAxes, fontsize=12)
        ax1.set_title("Accuracy", fontweight='bold')

    # Plot 2: Brier score distribution
    scores = [r.bot_score for r in binary_results if r.bot_score < float('inf')]
    if scores:
        ax2.hist(scores, bins=20, color='#2E86AB', alpha=0.7, edgecolor='black')
        ax2.axvline(sum(scores)/len(scores), color='red', linestyle='--', linewidth=2,
                   label=f'Avg: {sum(scores)/len(scores):.4f}')
        ax2.set_xlabel("Brier Score", fontweight='bold')
        ax2.set_ylabel("Count", fontweight='bold')
        ax2.set_title("Brier Score Distribution", fontweight='bold')
        ax2.legend()
    else:
        ax2.text(0.5, 0.5, "Score data not available",
                ha='center', va='center', transform=ax2.transAxes, fontsize=12)

    fig.suptitle(title, fontsize=16, fontweight='bold')
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved binary distribution: {output_path}")


def plot_numeric_distribution(
    results: List[QuestionResult],
    question_type_label: str,
    output_path: Path,
    title: str = "Numeric Question Distribution",
):
    """
    Distribution analysis for numeric questions (Kalshi aggregate).

    Args:
        results: List of QuestionResult for numeric questions
        question_type_label: Label for this numeric type (e.g., "high", "low")
        output_path: Path to save PNG
        title: Chart title
    """
    numeric_results = [r for r in results
                      if r.question_type in ["numeric", "discrete"] and r.error is None]
    if not numeric_results:
        print(f"⚠️  No numeric results to plot for {question_type_label}")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # Plot 1: Prediction vs Actual (if resolutions available)
    predictions = []
    actuals = []
    for r in numeric_results:
        if r.resolution is not None and isinstance(r.bot_prediction, dict):
            predictions.append(r.bot_prediction.get("50", 0.0))  # Median
            actuals.append(float(r.resolution))

    if predictions and actuals:
        ax1.scatter(actuals, predictions, alpha=0.6, s=100)
        ax1.plot([min(actuals), max(actuals)], [min(actuals), max(actuals)],
                'r--', linewidth=2, label='Perfect prediction')
        ax1.set_xlabel("Actual Value", fontweight='bold')
        ax1.set_ylabel("Predicted Value (median)", fontweight='bold')
        ax1.set_title("Predictions vs Actuals", fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
    else:
        ax1.text(0.5, 0.5, "Resolution data not available",
                ha='center', va='center', transform=ax1.transAxes, fontsize=12)
        ax1.set_title("Predictions vs Actuals", fontweight='bold')

    # Plot 2: Error distribution
    errors = []
    for r in numeric_results:
        if r.resolution is not None and isinstance(r.bot_prediction, dict):
            predicted = r.bot_prediction.get("50", 0.0)
            actual = float(r.resolution)
            errors.append(abs(predicted - actual))

    if errors:
        ax2.hist(errors, bins=20, color='#F18F01', alpha=0.7, edgecolor='black')
        ax2.axvline(sum(errors)/len(errors), color='red', linestyle='--', linewidth=2,
                   label=f'Avg Error: {sum(errors)/len(errors):.2f}')
        ax2.set_xlabel("Absolute Error", fontweight='bold')
        ax2.set_ylabel("Count", fontweight='bold')
        ax2.set_title("Error Distribution", fontweight='bold')
        ax2.legend()
    else:
        ax2.text(0.5, 0.5, "Error data not available",
                ha='center', va='center', transform=ax2.transAxes, fontsize=12)

    fig.suptitle(f"{title} ({question_type_label})", fontsize=16, fontweight='bold')
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved numeric distribution ({question_type_label}): {output_path}")
