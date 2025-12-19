"""
Simple database logger for benchmark runs.

Wraps database operations with error handling so benchmarks continue if DB unavailable.
"""

import subprocess
from typing import Optional
from pathlib import Path


# Global run_id for current benchmark
_current_run_id: Optional[str] = None


def get_git_commit() -> Optional[str]:
    """Get current git commit hash."""
    try:
        result = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            return result.stdout.strip()[:8]  # Short hash
    except Exception:
        pass
    return None


async def log_benchmark_start(
    benchmark_file: str,
    model: str,
    monitor_model: str,
    max_turns: Optional[int] = None,
    monitor_max_iterations: Optional[int] = None,
    question_limit: Optional[int] = None,
    cli_command: Optional[str] = None,
    commit_hash: Optional[str] = None,
    config_dict: Optional[dict] = None,
) -> Optional[str]:
    """
    Log benchmark run start to database.

    Returns run_id if successful, None otherwise.
    Gracefully continues if DB unavailable.
    """
    global _current_run_id

    try:
        from .evaluation import create_benchmark_run

        # Use provided commit_hash or fallback to get_git_commit()
        if commit_hash is None:
            commit_hash = get_git_commit()

        run_id = await create_benchmark_run(
            benchmark_file=benchmark_file,
            model=model,
            monitor_model=monitor_model,
            max_turns=max_turns,
            monitor_max_iterations=monitor_max_iterations,
            question_limit=question_limit,
            cli_command=cli_command,
            commit_hash=commit_hash,
            config=config_dict,
        )

        _current_run_id = run_id
        return run_id
    except Exception as e:
        print(f"[DB] Could not log benchmark start: {e}")
        return None


async def log_benchmark_end(
    run_id: Optional[str],
    num_questions: int,
    num_completed: int,
    num_failed: int,
    avg_score: float,
    total_cost_usd: float,
    total_duration_seconds: float,
    output_dir: Optional[Path] = None,
    status: str = 'completed',
    error_message: Optional[str] = None,
) -> bool:
    """
    Log benchmark run completion.

    Args:
        status: Run status ('completed', 'failed', 'cancelled')
        error_message: Error message if status is 'failed'

    Gracefully continues if DB unavailable.
    """
    if not run_id:
        return False

    try:
        from .evaluation import update_benchmark_run

        await update_benchmark_run(
            run_id=run_id,
            status=status,
            num_questions=num_questions,
            num_completed=num_completed,
            num_failed=num_failed,
            avg_score=avg_score,
            total_cost_usd=total_cost_usd,
            total_duration_seconds=total_duration_seconds,
            output_dir=str(output_dir) if output_dir else None,
            error_message=error_message,
        )
        return True
    except Exception as e:
        print(f"[DB] Could not log benchmark end: {e}")
        return False


def get_current_run_id() -> Optional[str]:
    """Get the current benchmark run ID."""
    return _current_run_id
