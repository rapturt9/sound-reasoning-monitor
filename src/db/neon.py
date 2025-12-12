"""
Neon/Postgres database integration for monitor call logging.

Saves each critique_trajectory() call with:
- System message and user message (the LLM input)
- Model used
- Output critique
- LangSmith run ID/URL for linking
- Forecaster agent tools
- Performance metrics

Supports dev/prod stages via STAGE environment variable:
- STAGE=dev (default): Uses tables with _dev suffix
- STAGE=prod: Uses production tables
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

# Global connection pool
_pool = None


def get_stage() -> str:
    """Get the current stage (dev or prod). Defaults to dev."""
    return os.getenv("STAGE", "dev").lower()


def get_table_name(base_name: str) -> str:
    """Get the table name with stage suffix for dev, or plain name for prod."""
    stage = get_stage()
    if stage == "prod":
        return base_name
    return f"{base_name}_dev"


async def get_db_pool():
    """Get or create the database connection pool."""
    global _pool
    if _pool is None:
        try:
            import asyncpg
            stage = get_stage()
            database_url = os.getenv("DATABASE_URL")
            if not database_url:
                print("[DB] DATABASE_URL not set - monitor calls will not be saved")
                return None
            _pool = await asyncpg.create_pool(database_url, min_size=1, max_size=5)
            print(f"[DB] Connected to Neon database (stage={stage}, tables use {'_dev suffix' if stage == 'dev' else 'prod names'})")
        except Exception as e:
            print(f"[DB] Failed to connect: {e}")
            return None
    return _pool


async def close_db_pool():
    """Close the database connection pool."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


async def save_monitor_call(
    # Question context
    question_id: Optional[int] = None,
    question_text: Optional[str] = None,

    # Monitor call data
    model: str = "",
    system_message: Optional[str] = None,
    user_message: Optional[str] = None,
    output_critique: Optional[str] = None,

    # Tools available to the forecaster agent
    forecaster_agent_tools: Optional[List[str]] = None,

    # LangSmith linking
    langsmith_run_id: Optional[str] = None,
    langsmith_project: Optional[str] = None,

    # Iteration tracking
    iteration_number: Optional[int] = None,
    proposed_forecast: Optional[Dict[str, Any]] = None,

    # Performance metrics
    duration_ms: Optional[int] = None,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
) -> Optional[int]:
    """
    Save a monitor call to the database.

    Returns the inserted row ID, or None if save failed.
    """
    pool = await get_db_pool()
    if not pool:
        return None

    # Build LangSmith URL - try to get from RunTree.get_url() for correct format
    langsmith_url = None
    if langsmith_run_id:
        try:
            from ..utils.langsmith_patch import _parent_run_tree
            if _parent_run_tree and hasattr(_parent_run_tree, 'get_url'):
                langsmith_url = _parent_run_tree.get_url()
        except Exception:
            pass
        # Fallback to manual construction if get_url() didn't work
        if not langsmith_url:
            langsmith_url = f"https://smith.langchain.com/public/{langsmith_run_id}/r"

    try:
        table = get_table_name("monitor_calls")
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                INSERT INTO {table} (
                    question_id, question_text,
                    model, system_message, user_message, output_critique,
                    forecaster_agent_tools,
                    langsmith_run_id, langsmith_url,
                    iteration_number, proposed_forecast,
                    duration_ms, input_tokens, output_tokens
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                RETURNING id
                """,
                question_id,
                question_text,
                model,
                system_message,
                user_message,
                output_critique,
                json.dumps(forecaster_agent_tools) if forecaster_agent_tools else None,
                langsmith_run_id,
                langsmith_url,
                iteration_number,
                json.dumps(proposed_forecast) if proposed_forecast else None,
                duration_ms,
                input_tokens,
                output_tokens,
            )
            row_id = row["id"]
            print(f"[DB] Saved monitor call #{row_id}")
            return row_id
    except Exception as e:
        print(f"[DB] Failed to save monitor call: {e}")
        return None


# SQL to create the table (run once)
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS monitor_calls (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Question context
    question_id INTEGER,
    question_text TEXT,

    -- Monitor call data
    model TEXT NOT NULL,
    system_message TEXT,
    user_message TEXT,
    output_critique TEXT,

    -- Tools available to the forecaster agent
    forecaster_agent_tools JSONB,

    -- LangSmith linking
    langsmith_run_id TEXT,
    langsmith_url TEXT,

    -- Iteration tracking
    iteration_number INTEGER,
    proposed_forecast JSONB,

    -- Performance metrics
    duration_ms INTEGER,
    input_tokens INTEGER,
    output_tokens INTEGER
);

-- Index for querying by question
CREATE INDEX IF NOT EXISTS idx_monitor_calls_question_id ON monitor_calls(question_id);

-- Index for querying by time
CREATE INDEX IF NOT EXISTS idx_monitor_calls_created_at ON monitor_calls(created_at);
"""


# SQL to create the session checkpoints table (run once)
CREATE_CHECKPOINTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS session_checkpoints (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Session identification
    session_id TEXT NOT NULL,
    iteration INTEGER NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,

    -- Question context
    question_id INTEGER NOT NULL,
    forecast JSONB NOT NULL,

    -- Full conversation content (for replay)
    main_conversation_jsonl TEXT NOT NULL,
    subagent_jsonls JSONB NOT NULL,  -- {agentId: jsonl_content}

    -- Ensure unique session_id + iteration
    UNIQUE(session_id, iteration)
);

-- Index for querying by question
CREATE INDEX IF NOT EXISTS idx_checkpoints_question ON session_checkpoints(question_id);

-- Index for querying by session
CREATE INDEX IF NOT EXISTS idx_checkpoints_session ON session_checkpoints(session_id);

-- Index for querying by time
CREATE INDEX IF NOT EXISTS idx_checkpoints_created_at ON session_checkpoints(created_at);
"""


async def save_session_checkpoint(
    session_id: str,
    iteration: int,
    timestamp: datetime,
    question_id: int,
    forecast: Dict[str, Any],
    main_conversation_jsonl: str,
    subagent_jsonls: Dict[str, str],
) -> Optional[int]:
    """
    Save a session checkpoint to the database.

    This stores the full JSONL content enabling:
    - Cross-machine replay
    - Long-term retention (no 30-day expiry)
    - SQL queries across checkpoints

    Returns the inserted row ID, or None if save failed.
    """
    pool = await get_db_pool()
    if not pool:
        return None

    try:
        table = get_table_name("session_checkpoints")
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                INSERT INTO {table} (
                    session_id, iteration, timestamp,
                    question_id, forecast,
                    main_conversation_jsonl, subagent_jsonls
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (session_id, iteration)
                DO UPDATE SET
                    timestamp = EXCLUDED.timestamp,
                    forecast = EXCLUDED.forecast,
                    main_conversation_jsonl = EXCLUDED.main_conversation_jsonl,
                    subagent_jsonls = EXCLUDED.subagent_jsonls
                RETURNING id
                """,
                session_id,
                iteration,
                timestamp,
                question_id,
                json.dumps(forecast),
                main_conversation_jsonl,
                json.dumps(subagent_jsonls),
            )
            row_id = row["id"]
            print(f"[DB] Saved session checkpoint #{row_id} (session={session_id[:8]}..., iter={iteration})")
            return row_id
    except Exception as e:
        print(f"[DB] Failed to save session checkpoint: {e}")
        return None


async def load_session_checkpoint(
    session_id: str,
    iteration: int,
) -> Optional[Dict[str, Any]]:
    """
    Load a session checkpoint from the database.

    Returns dict with session data, or None if not found.
    """
    pool = await get_db_pool()
    if not pool:
        return None

    try:
        table = get_table_name("session_checkpoints")
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                SELECT session_id, iteration, timestamp, question_id, forecast,
                       main_conversation_jsonl, subagent_jsonls
                FROM {table}
                WHERE session_id = $1 AND iteration = $2
                """,
                session_id,
                iteration,
            )
            if not row:
                return None

            return {
                "session_id": row["session_id"],
                "iteration": row["iteration"],
                "timestamp": row["timestamp"].isoformat() if row["timestamp"] else None,
                "question_id": row["question_id"],
                "forecast": json.loads(row["forecast"]) if isinstance(row["forecast"], str) else row["forecast"],
                "main_conversation_jsonl": row["main_conversation_jsonl"],
                "subagent_jsonls": json.loads(row["subagent_jsonls"]) if isinstance(row["subagent_jsonls"], str) else row["subagent_jsonls"],
            }
    except Exception as e:
        print(f"[DB] Failed to load session checkpoint: {e}")
        return None


async def list_checkpoints_for_question(
    question_id: int,
) -> List[Dict[str, Any]]:
    """
    List all checkpoints for a question (without full JSONL content).

    Returns list of checkpoint metadata.
    """
    pool = await get_db_pool()
    if not pool:
        return []

    try:
        table = get_table_name("session_checkpoints")
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"""
                SELECT session_id, iteration, timestamp, question_id, forecast, created_at
                FROM {table}
                WHERE question_id = $1
                ORDER BY iteration ASC
                """,
                question_id,
            )
            return [
                {
                    "session_id": row["session_id"],
                    "iteration": row["iteration"],
                    "timestamp": row["timestamp"].isoformat() if row["timestamp"] else None,
                    "question_id": row["question_id"],
                    "forecast": json.loads(row["forecast"]) if isinstance(row["forecast"], str) else row["forecast"],
                    "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                }
                for row in rows
            ]
    except Exception as e:
        print(f"[DB] Failed to list checkpoints: {e}")
        return []


def get_create_table_sql() -> str:
    """Get the CREATE TABLE SQL with proper table name for current stage."""
    table = get_table_name("monitor_calls")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Question context
    question_id INTEGER,
    question_text TEXT,

    -- Monitor call data
    model TEXT NOT NULL,
    system_message TEXT,
    user_message TEXT,
    output_critique TEXT,

    -- Tools available to the forecaster agent
    forecaster_agent_tools JSONB,

    -- LangSmith linking
    langsmith_run_id TEXT,
    langsmith_url TEXT,

    -- Iteration tracking
    iteration_number INTEGER,
    proposed_forecast JSONB,

    -- Performance metrics
    duration_ms INTEGER,
    input_tokens INTEGER,
    output_tokens INTEGER
);

-- Index for querying by question
CREATE INDEX IF NOT EXISTS idx_{table}_question_id ON {table}(question_id);

-- Index for querying by time
CREATE INDEX IF NOT EXISTS idx_{table}_created_at ON {table}(created_at);
"""


def get_create_checkpoints_table_sql() -> str:
    """Get the CREATE TABLE SQL for checkpoints with proper table name for current stage."""
    table = get_table_name("session_checkpoints")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Session identification
    session_id TEXT NOT NULL,
    iteration INTEGER NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,

    -- Question context
    question_id INTEGER NOT NULL,
    forecast JSONB NOT NULL,

    -- Full conversation content (for replay)
    main_conversation_jsonl TEXT NOT NULL,
    subagent_jsonls JSONB NOT NULL,  -- {{agentId: jsonl_content}}

    -- Ensure unique session_id + iteration
    UNIQUE(session_id, iteration)
);

-- Index for querying by question
CREATE INDEX IF NOT EXISTS idx_{table}_question ON {table}(question_id);

-- Index for querying by session
CREATE INDEX IF NOT EXISTS idx_{table}_session ON {table}(session_id);

-- Index for querying by time
CREATE INDEX IF NOT EXISTS idx_{table}_created_at ON {table}(created_at);
"""


async def init_db():
    """Initialize the database schema (run once)."""
    pool = await get_db_pool()
    if not pool:
        return False

    stage = get_stage()
    monitor_table = get_table_name("monitor_calls")
    checkpoints_table = get_table_name("session_checkpoints")

    try:
        async with pool.acquire() as conn:
            await conn.execute(get_create_table_sql())
            await conn.execute(get_create_checkpoints_table_sql())
            print(f"[DB] Schema initialized for stage={stage} ({monitor_table} + {checkpoints_table})")
            return True
    except Exception as e:
        print(f"[DB] Failed to initialize schema: {e}")
        return False
