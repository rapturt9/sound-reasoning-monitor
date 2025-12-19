"""
Database operations for evaluation tracking.

CRUD operations for:
- benchmark_runs: Track benchmark executions
- forecasts: Store predictions and scores
- forecast_sessions: Store agent trajectories
- monitor_critiques: Store monitor feedback
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from .neon import get_db_pool, get_table_name


async def create_benchmark_run(
    benchmark_file: str,
    model: str,
    commit_hash: Optional[str] = None,
    monitor_model: Optional[str] = None,
    max_turns: Optional[int] = None,
    monitor_max_iterations: Optional[int] = None,
    question_limit: Optional[int] = None,
    cli_command: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """
    Create a new benchmark run record.

    Returns run_id (UUID) if successful, None otherwise.
    """
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("benchmark_runs")
    run_id = str(uuid.uuid4())

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {table} (
                    run_id, benchmark_file, commit_hash,
                    model, monitor_model, max_turns, monitor_max_iterations, question_limit,
                    cli_command, config_json, status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                run_id,
                benchmark_file,
                commit_hash,
                model,
                monitor_model,
                max_turns,
                monitor_max_iterations,
                question_limit,
                cli_command,
                json.dumps(config) if config else None,
                'running',
            )
        print(f"[DB] Created benchmark run {run_id[:8]}...")
        return run_id
    except Exception as e:
        print(f"[DB] Failed to create benchmark run: {e}")
        return None


async def update_benchmark_run(
    run_id: str,
    status: Optional[str] = None,
    num_questions: Optional[int] = None,
    num_completed: Optional[int] = None,
    num_failed: Optional[int] = None,
    avg_score: Optional[float] = None,
    total_cost_usd: Optional[float] = None,
    total_duration_seconds: Optional[float] = None,
    output_dir: Optional[str] = None,
    error_message: Optional[str] = None,
) -> bool:
    """Update benchmark run with results."""
    pool = await get_db_pool()
    if not pool:
        return False

    table = get_table_name("benchmark_runs")

    # Build SET clause dynamically
    updates = []
    values = []
    param_num = 1

    if status is not None:
        updates.append(f"status = ${param_num}")
        values.append(status)
        param_num += 1

    if num_questions is not None:
        updates.append(f"num_questions = ${param_num}")
        values.append(num_questions)
        param_num += 1

    if num_completed is not None:
        updates.append(f"num_completed = ${param_num}")
        values.append(num_completed)
        param_num += 1

    if num_failed is not None:
        updates.append(f"num_failed = ${param_num}")
        values.append(num_failed)
        param_num += 1

    if avg_score is not None:
        updates.append(f"avg_score = ${param_num}")
        values.append(avg_score)
        param_num += 1

    if total_cost_usd is not None:
        updates.append(f"total_cost_usd = ${param_num}")
        values.append(total_cost_usd)
        param_num += 1

    if total_duration_seconds is not None:
        updates.append(f"total_duration_seconds = ${param_num}")
        values.append(total_duration_seconds)
        param_num += 1

    if output_dir is not None:
        updates.append(f"output_dir = ${param_num}")
        values.append(output_dir)
        param_num += 1

    if error_message is not None:
        updates.append(f"error_message = ${param_num}")
        values.append(error_message)
        param_num += 1

    if status in ('completed', 'failed', 'cancelled'):
        updates.append(f"completed_at = ${param_num}")
        values.append(datetime.utcnow())
        param_num += 1

    if not updates:
        return True  # Nothing to update

    values.append(run_id)
    set_clause = ", ".join(updates)

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"UPDATE {table} SET {set_clause} WHERE run_id = ${param_num}",
                *values,
            )
        return True
    except Exception as e:
        print(f"[DB] Failed to update benchmark run: {e}")
        return False


async def save_forecast(
    question_id: str,
    question_task_id: str,
    prediction: Dict[str, Any],
    prediction_type: str,
    model: str,
    benchmark_run_id: Optional[str] = None,
    score: Optional[float] = None,
    scoring_method: Optional[str] = None,
    commit_hash: Optional[str] = None,
    duration_seconds: Optional[float] = None,
    total_tokens: Optional[int] = None,
    cost_usd: Optional[float] = None,
    status: str = 'completed',
    error_message: Optional[str] = None,
) -> Optional[str]:
    """
    Save a forecast to the database.

    Returns forecast_id if successful, None otherwise.
    """
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("forecasts")
    forecast_id = str(uuid.uuid4())

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {table} (
                    forecast_id, question_id, question_task_id, benchmark_run_id,
                    prediction, prediction_type, score, scoring_method,
                    model, commit_hash,
                    duration_seconds, total_tokens, cost_usd,
                    status, error_message
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                """,
                forecast_id,
                question_id,
                question_task_id,
                benchmark_run_id,
                json.dumps(prediction),
                prediction_type,
                score,
                scoring_method,
                model,
                commit_hash,
                duration_seconds,
                total_tokens,
                cost_usd,
                status,
                error_message,
            )
        return forecast_id
    except Exception as e:
        print(f"[DB] Failed to save forecast: {e}")
        return None


async def save_forecast_session(
    session_id: str,
    main_conversation_jsonl: str,
    forecast_id: Optional[str] = None,
    question_id: Optional[str] = None,
    benchmark_run_id: Optional[str] = None,
    subagent_jsonls: Optional[Dict[str, str]] = None,
    num_iterations: Optional[int] = None,
    num_monitor_critiques: Optional[int] = None,
    final_prediction: Optional[Dict[str, Any]] = None,
    model: Optional[str] = None,
    monitor_model: Optional[str] = None,
) -> bool:
    """Save agent conversation trajectory."""
    pool = await get_db_pool()
    if not pool:
        return False

    table = get_table_name("forecast_sessions")

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {table} (
                    session_id, forecast_id, question_id, benchmark_run_id,
                    main_conversation_jsonl, subagent_jsonls,
                    num_iterations, num_monitor_critiques, final_prediction,
                    model, monitor_model
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (session_id) DO UPDATE SET
                    forecast_id = EXCLUDED.forecast_id,
                    question_id = EXCLUDED.question_id,
                    benchmark_run_id = EXCLUDED.benchmark_run_id,
                    main_conversation_jsonl = EXCLUDED.main_conversation_jsonl,
                    subagent_jsonls = EXCLUDED.subagent_jsonls,
                    num_iterations = EXCLUDED.num_iterations,
                    num_monitor_critiques = EXCLUDED.num_monitor_critiques,
                    final_prediction = EXCLUDED.final_prediction,
                    model = EXCLUDED.model,
                    monitor_model = EXCLUDED.monitor_model
                """,
                session_id,
                forecast_id,
                question_id,
                benchmark_run_id,
                main_conversation_jsonl,
                json.dumps(subagent_jsonls) if subagent_jsonls else None,
                num_iterations,
                num_monitor_critiques,
                json.dumps(final_prediction) if final_prediction else None,
                model,
                monitor_model,
            )
        return True
    except Exception as e:
        print(f"[DB] Failed to save forecast session: {e}")
        return False


async def save_monitor_critique(
    session_id: str,
    iteration: int,
    critique_text: str,
    model: str,
    forecast_id: Optional[str] = None,
    proposed_forecast: Optional[Dict[str, Any]] = None,
    action: Optional[str] = None,
    duration_ms: Optional[int] = None,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
) -> Optional[str]:
    """Save a monitor critique."""
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("monitor_critiques")
    critique_id = str(uuid.uuid4())

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {table} (
                    critique_id, session_id, forecast_id, iteration,
                    critique_text, proposed_forecast, action,
                    model, duration_ms, input_tokens, output_tokens
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                critique_id,
                session_id,
                forecast_id,
                iteration,
                critique_text,
                json.dumps(proposed_forecast) if proposed_forecast else None,
                action,
                model,
                duration_ms,
                input_tokens,
                output_tokens,
            )
        return critique_id
    except Exception as e:
        print(f"[DB] Failed to save monitor critique: {e}")
        return None


async def get_question_by_id(question_id: str) -> Optional[Dict[str, Any]]:
    """Get question from database by question_id."""
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("questions")

    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT * FROM {table} WHERE question_id = $1",
                question_id,
            )
            if row:
                return dict(row)
            return None
    except Exception as e:
        print(f"[DB] Failed to get question: {e}")
        return None


async def update_forecast_score(
    forecast_id: str,
    score: float,
    scoring_method: str,
) -> bool:
    """
    Update forecast with computed score.

    Called after scoring is computed in benchmark_runner.py.
    """
    pool = await get_db_pool()
    if not pool:
        return False

    table = get_table_name("forecasts")

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                f"UPDATE {table} SET score = $1, scoring_method = $2 WHERE forecast_id = $3",
                score,
                scoring_method,
                forecast_id,
            )
        return True
    except Exception as e:
        print(f"[DB] Failed to update forecast score: {e}")
        return False


async def get_forecast_by_question_task_id(
    question_task_id: str,
    benchmark_run_id: str,
) -> Optional[Dict[str, Any]]:
    """Get forecast by question_task_id and benchmark_run_id."""
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("forecasts")

    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""SELECT * FROM {table}
                    WHERE question_task_id = $1 AND benchmark_run_id = $2""",
                question_task_id,
                benchmark_run_id,
            )
            if row:
                return dict(row)
            return None
    except Exception as e:
        print(f"[DB] Failed to get forecast: {e}")
        return None


async def get_benchmark_run(run_id: str) -> Optional[Dict[str, Any]]:
    """Get benchmark run by ID."""
    pool = await get_db_pool()
    if not pool:
        return None

    table = get_table_name("benchmark_runs")

    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT * FROM {table} WHERE run_id = $1",
                run_id,
            )
            if row:
                return dict(row)
            return None
    except Exception as e:
        print(f"[DB] Failed to get benchmark run: {e}")
        return None
