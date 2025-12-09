"""
Neon/Postgres database integration for monitor call logging.

Saves each critique_trajectory() call with:
- System message and user message (the LLM input)
- Model used
- Output critique
- LangSmith run ID/URL for linking
- Forecaster agent tools
- Performance metrics
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

# Global connection pool
_pool = None


async def get_db_pool():
    """Get or create the database connection pool."""
    global _pool
    if _pool is None:
        try:
            import asyncpg
            database_url = os.getenv("DATABASE_URL")
            if not database_url:
                print("[DB] DATABASE_URL not set - monitor calls will not be saved")
                return None
            _pool = await asyncpg.create_pool(database_url, min_size=1, max_size=5)
            print("[DB] Connected to Neon database")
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
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO monitor_calls (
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


async def init_db():
    """Initialize the database schema (run once)."""
    pool = await get_db_pool()
    if not pool:
        return False

    try:
        async with pool.acquire() as conn:
            await conn.execute(CREATE_TABLE_SQL)
            print("[DB] Schema initialized")
            return True
    except Exception as e:
        print(f"[DB] Failed to initialize schema: {e}")
        return False
