"""
Shared utilities for backtesting framework.

Includes:
- TeeLogger: stdout capture with dual output
- Metadata extraction from ForecastResult
- File copying helpers
"""

import sys
import shutil
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class TeeLogger:
    """
    Capture stdout to file while still printing to console.

    Consolidated from 3 duplicate implementations across test files.

    Usage:
        with TeeLogger(output_file):
            print("This goes to both console and file")
    """

    def __init__(self, output_file: Path):
        self.output_file = output_file
        self.terminal = sys.stdout
        self.log = None

    def __enter__(self):
        """Start capturing stdout."""
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        self.log = open(self.output_file, 'w')
        sys.stdout = self
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop capturing stdout."""
        sys.stdout = self.terminal
        if self.log:
            self.log.close()

    def write(self, message):
        """Write to both terminal and file."""
        self.terminal.write(message)
        if self.log:
            self.log.write(message)

    def flush(self):
        """Flush both streams."""
        self.terminal.flush()
        if self.log:
            self.log.flush()


def extract_metadata_from_result(
    result,  # ForecastResult type hint would create circular import
    question_id: str,
) -> Dict[str, Any]:
    """
    Extract metadata from ForecastResult for a specific question.

    In multi-question mode, filters submission_history to this question only.

    Args:
        result: ForecastResult from agent.run()
        question_id: Question ID to filter for (e.g., "default", "end", "high", "low")

    Returns:
        Dict with iteration_count, submission_history, tokens, costs, URLs
    """
    metadata = getattr(result, 'metadata', {}) or {}
    submission_history = metadata.get("submission_history", [])

    # Filter to this question's submissions (for multi-question mode)
    if submission_history:
        # Check if submissions have question_id field (multi-question)
        if any("question_id" in s for s in submission_history):
            question_submissions = [
                s for s in submission_history
                if s.get("question_id") == question_id
            ]
        else:
            # Single-question mode - use all submissions
            question_submissions = submission_history
    else:
        question_submissions = []

    return {
        "iteration_count": len(question_submissions),
        "submission_history": question_submissions,
        "monitor_input_tokens": metadata.get("monitor_input_tokens", 0),
        "monitor_output_tokens": metadata.get("monitor_output_tokens", 0),
        "monitor_cost_usd": metadata.get("monitor_cost_usd", 0.0),
        "agent_input_tokens": metadata.get("agent_input_tokens", 0),
        "agent_output_tokens": metadata.get("agent_output_tokens", 0),
        "agent_cost_usd": metadata.get("agent_cost_usd", 0.0),
        "langsmith_url": metadata.get("langsmith_url"),
        "agent_output_dir": metadata.get("output_dir"),
    }


def copy_agent_artifacts(
    agent_output_dir: Path,
    dest_dir: Path,
    question_id: str,
) -> None:
    """
    Copy agent artifacts (logs, checkpoints) to evaluation directory.

    Args:
        agent_output_dir: Agent's output directory (e.g., research/questions/slug/timestamp/)
        dest_dir: Destination directory for evaluation results
        question_id: Question ID for naming (e.g., "default", "end", "high")
    """
    if not agent_output_dir or not agent_output_dir.exists():
        return

    dest_dir.mkdir(parents=True, exist_ok=True)

    # Copy conversation log if exists
    conv_log = agent_output_dir / "conversation.txt"
    if conv_log.exists():
        shutil.copy2(conv_log, dest_dir / f"conversation_{question_id}.txt")

    # Copy monitor log if exists
    monitor_log = agent_output_dir / "monitor.log"
    if monitor_log.exists():
        shutil.copy2(monitor_log, dest_dir / f"monitor_{question_id}.log")

    # Copy checkpoints if exist
    checkpoint_dir = agent_output_dir / "checkpoints"
    if checkpoint_dir.exists():
        dest_checkpoint_dir = dest_dir / f"checkpoints_{question_id}"
        shutil.copytree(checkpoint_dir, dest_checkpoint_dir, dirs_exist_ok=True)

    # Copy submission files
    submission_files = list(agent_output_dir.glob("submission*.json"))
    for sub_file in submission_files:
        shutil.copy2(sub_file, dest_dir / f"{sub_file.stem}_{question_id}.json")


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def format_cost(usd: float) -> str:
    """Format cost in human-readable format."""
    if usd < 0.01:
        return f"${usd*1000:.2f}¢"
    else:
        return f"${usd:.2f}"


def safe_percentage(numerator: Optional[float], denominator: Optional[float]) -> str:
    """Safely compute and format percentage."""
    if numerator is None or denominator is None or denominator == 0:
        return "N/A"
    return f"{(numerator / denominator) * 100:.1f}%"
