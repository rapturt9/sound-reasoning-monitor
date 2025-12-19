"""
Unified report generation for all forecasting platforms.

Platform-agnostic markdown reports:
- Per-question reports with iteration tables
- Evaluation summary READMEs
- Token usage and cost breakdowns
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any

from .models import QuestionResult, EvaluationResults
from .utils import format_duration, format_cost, safe_percentage


def generate_question_report(
    result: QuestionResult,
    output_dir: Path,
    critique_logs: Optional[List[Dict[str, Any]]] = None,
) -> Path:
    """
    Generate detailed markdown report for a single question.

    Args:
        result: QuestionResult
        output_dir: Directory to save report
        critique_logs: Optional list of critique/feedback logs

    Returns:
        Path to generated report
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"report_{result.question_id}.md"

    lines = []

    # Header
    lines.append(f"# Question Report: {result.question_id}")
    lines.append("")
    lines.append(f"**Platform**: {result.platform}")
    lines.append(f"**Type**: {result.question_type}")
    if result.question_text:
        lines.append(f"**Question**: {result.question_text}")
    lines.append("")

    # Results summary
    lines.append("## Results")
    lines.append("")
    if result.question_type == "binary":
        lines.append(f"- **Prediction**: {result.bot_prediction:.1%}")
    elif result.question_type in ["numeric", "discrete"] and isinstance(result.bot_prediction, dict):
        median = result.bot_prediction.get("50", "N/A")
        lines.append(f"- **Prediction (median)**: {median}")
    else:
        lines.append(f"- **Prediction**: {result.bot_prediction}")

    lines.append(f"- **Bot Score**: {result.bot_score:.4f}")

    if result.has_baseline:
        lines.append(f"- **Baseline Score**: {result.baseline_score:.4f}")
        improvement = ((result.baseline_score - result.bot_score) / result.baseline_score * 100)
        lines.append(f"- **Improvement**: {improvement:+.1f}%")

    if result.resolution is not None:
        lines.append(f"- **Resolution**: {result.resolution}")

    lines.append("")

    # Iteration history
    if result.submission_history:
        lines.append("## Iteration History")
        lines.append("")
        lines.append(f"**Total Iterations**: {result.iteration_count}")
        lines.append("")

        # Table header
        lines.append("| Iteration | Prediction | Reasoning Summary | Confidence |")
        lines.append("|-----------|------------|-------------------|------------|")

        for i, sub in enumerate(result.submission_history, 1):
            if result.question_type == "binary":
                pred = f"{sub.get('probability', 0.0):.1%}"
            elif result.question_type in ["numeric", "discrete"]:
                percentiles = sub.get("percentiles", {})
                # Parse JSON string if needed
                if isinstance(percentiles, str):
                    try:
                        import json
                        percentiles = json.loads(percentiles)
                    except json.JSONDecodeError:
                        percentiles = {}
                pred = f"{percentiles.get('50', 'N/A')}" if percentiles else "N/A"
            else:
                pred = "N/A"

            reasoning = sub.get("reasoning_summary", "")[:50] + "..." if len(sub.get("reasoning_summary", "")) > 50 else sub.get("reasoning_summary", "")
            confidence = sub.get("confidence", "N/A")

            lines.append(f"| {i} | {pred} | {reasoning} | {confidence} |")

        lines.append("")

    # Critique logs (if provided)
    if critique_logs:
        lines.append("## Monitor Feedback")
        lines.append("")
        for i, log in enumerate(critique_logs, 1):
            lines.append(f"### Iteration {i}")
            lines.append("")
            lines.append(f"**Feedback**: {log.get('feedback', 'N/A')}")
            lines.append("")

    # Token usage
    lines.append("## Resource Usage")
    lines.append("")
    lines.append(f"- **Forecast Time**: {format_duration(result.forecast_time_seconds)}")
    lines.append(f"- **Agent Tokens**: {result.agent_input_tokens:,} input + {result.agent_output_tokens:,} output = {result.agent_input_tokens + result.agent_output_tokens:,} total")
    lines.append(f"- **Monitor Tokens**: {result.monitor_input_tokens:,} input + {result.monitor_output_tokens:,} output = {result.monitor_input_tokens + result.monitor_output_tokens:,} total")
    lines.append(f"- **Total Cost**: {format_cost(result.total_cost_usd)}")
    lines.append("")

    # Metadata
    if result.langsmith_url:
        lines.append("## Links")
        lines.append("")
        lines.append(f"- [LangSmith Trace]({result.langsmith_url})")
        lines.append("")

    # Error (if any)
    if result.error:
        lines.append("## Error")
        lines.append("")
        lines.append(f"```")
        lines.append(result.error)
        lines.append(f"```")
        lines.append("")

    # Write report
    with open(report_path, 'w') as f:
        f.write('\n'.join(lines))

    print(f"✓ Generated report: {report_path}")
    return report_path


def generate_evaluation_readme(
    results: EvaluationResults,
    output_dir: Path,
) -> Path:
    """
    Generate evaluation summary README.

    Args:
        results: EvaluationResults
        output_dir: Directory to save README

    Returns:
        Path to generated README
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    readme_path = output_dir / "README.md"

    lines = []

    # Header
    lines.append(f"# Evaluation Results: {results.platform.title()}")
    lines.append("")
    lines.append(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Model**: {results.model}")
    if results.monitor_model:
        lines.append(f"**Monitor Model**: {results.monitor_model}")
    lines.append(f"**Questions Evaluated**: {results.num_questions}")
    lines.append("")

    # Summary stats
    lines.append("## Summary Statistics")
    lines.append("")
    lines.append(f"- **Average Bot Score**: {results.avg_bot_score:.4f}")
    lines.append(f"- **Median Bot Score**: {results.median_bot_score:.4f}")

    if results.avg_baseline_score is not None:
        lines.append(f"- **Average Baseline Score**: {results.avg_baseline_score:.4f}")
        lines.append(f"- **Median Baseline Score**: {results.median_baseline_score:.4f}")
        improvement = ((results.avg_baseline_score - results.avg_bot_score) /
                      results.avg_baseline_score * 100)
        lines.append(f"- **Improvement over Baseline**: {improvement:+.1f}%")
        lines.append(f"- **Beats Baseline**: {results.pct_beats_baseline:.1f}% of questions")

    lines.append("")

    # Timing
    lines.append("## Performance")
    lines.append("")
    lines.append(f"- **Total Time**: {format_duration(results.total_time_seconds)}")
    lines.append(f"- **Average Time per Question**: {format_duration(results.avg_time_per_question)}")
    lines.append("")

    # Token usage
    lines.append("## Resource Usage")
    lines.append("")
    lines.append(f"- **Total Agent Tokens**: {results.total_agent_tokens:,}")
    lines.append(f"- **Total Monitor Tokens**: {results.total_monitor_tokens:,}")
    lines.append(f"- **Total Tokens**: {results.total_agent_tokens + results.total_monitor_tokens:,}")
    lines.append(f"- **Total Cost**: {format_cost(results.total_cost_usd)}")
    lines.append(f"- **Average Cost per Question**: {format_cost(results.avg_cost_per_question)}")
    lines.append("")

    # Monitor stats
    lines.append("## Monitor Statistics")
    lines.append("")
    lines.append(f"- **Average Iterations**: {results.avg_iterations:.1f}")
    lines.append(f"- **Max Iterations**: {results.max_iterations}")
    lines.append("")

    # Question results table
    lines.append("## Question Results")
    lines.append("")
    lines.append("| Question ID | Type | Bot Score | Baseline | Improvement | Iterations |")
    lines.append("|-------------|------|-----------|----------|-------------|------------|")

    for r in results.results:
        if r.error:
            lines.append(f"| {r.question_id} | {r.question_type} | ERROR | - | - | - |")
        else:
            baseline_str = f"{r.baseline_score:.4f}" if r.baseline_score else "N/A"
            if r.has_baseline and r.baseline_score:
                improvement = ((r.baseline_score - r.bot_score) / r.baseline_score * 100)
                improvement_str = f"{improvement:+.1f}%"
            else:
                improvement_str = "N/A"

            lines.append(f"| {r.question_id} | {r.question_type} | {r.bot_score:.4f} | "
                        f"{baseline_str} | {improvement_str} | {r.iteration_count} |")

    lines.append("")

    # Errors (if any)
    if results.errors:
        lines.append("## Errors")
        lines.append("")
        for i, error in enumerate(results.errors, 1):
            lines.append(f"{i}. {error}")
        lines.append("")

    # Artifacts
    lines.append("## Artifacts")
    lines.append("")
    lines.append("- Individual question reports: `report_<question_id>.md`")
    lines.append("- Iteration progression graphs: `progression_<question_id>.png`")
    lines.append("- Aggregate graphs: `aggregate_progression.png`, `score_comparison.png`")
    lines.append("- Raw results: `results.json`")
    lines.append("")

    # Write README
    with open(readme_path, 'w') as f:
        f.write('\n'.join(lines))

    print(f"✓ Generated README: {readme_path}")
    return readme_path


def save_results_json(
    results: EvaluationResults,
    output_path: Path,
):
    """
    Save evaluation results as JSON.

    Args:
        results: EvaluationResults
        output_path: Path to save JSON
    """
    # Convert to dict
    data = {
        "summary": results.summary_dict(),
        "benchmark_name": results.platform,  # Add for betting compatibility
        "questions": [
            {
                "question_id": r.question_id,
                "platform": r.platform,
                "question_type": r.question_type,
                "question_text": r.question_text,
                "question": r.question_text,  # Alias for betting compatibility
                "bot_prediction": r.bot_prediction,
                "bot_score": r.bot_score,
                "baseline_prediction": r.community_prediction or r.market_price_at_prediction,
                "baseline_score": r.baseline_score,
                "resolution": r.resolution,
                "close_time": r.close_time,  # For betting
                "iteration_count": r.iteration_count,
                "forecast_time_seconds": r.forecast_time_seconds,
                "total_tokens": r.total_tokens,
                "total_cost_usd": r.total_cost_usd,
                "langsmith_url": r.langsmith_url,
                "error": r.error,
                "metadata": {  # Connection metadata for betting
                    "connection_group": r.connection_group,
                    "connection_type": r.connection_type,
                } if r.connection_group else {},
            }
            for r in results.results
        ]
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"✓ Saved results JSON: {output_path}")


def save_results_csv(
    results: EvaluationResults,
    output_path: Path,
):
    """
    Save evaluation results as CSV for easy inspection in spreadsheets.

    Args:
        results: EvaluationResults
        output_path: Path to save CSV
    """
    import csv

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', newline='') as f:
        writer = csv.writer(f)

        # Header
        writer.writerow([
            'question_id',
            'platform',
            'question_type',
            'question_text',
            'bot_prediction',
            'bot_score',
            'baseline_score',
            'resolution',
            'connection_group',
            'connection_type',
            'iteration_count',
            'forecast_time_seconds',
            'total_tokens',
            'total_cost_usd',
            'error'
        ])

        # Data rows
        for r in results.results:
            # Format prediction based on type
            if r.question_type == "binary":
                pred_str = f"{r.bot_prediction:.4f}" if isinstance(r.bot_prediction, float) else str(r.bot_prediction)
            elif isinstance(r.bot_prediction, dict):
                # For numeric questions, show median (50th percentile)
                pred_str = f"{r.bot_prediction.get('50', 'N/A')}"
            else:
                pred_str = str(r.bot_prediction)

            writer.writerow([
                r.question_id,
                r.platform,
                r.question_type,
                r.question_text or '',
                pred_str,
                f"{r.bot_score:.4f}",
                f"{r.baseline_score:.4f}" if r.baseline_score else '',
                r.resolution if r.resolution is not None else '',
                r.connection_group or '',
                r.connection_type or '',
                r.iteration_count,
                f"{r.forecast_time_seconds:.2f}",
                r.total_tokens,
                f"{r.total_cost_usd:.4f}",
                r.error or ''
            ])

    print(f"✓ Saved results CSV: {output_path}")
