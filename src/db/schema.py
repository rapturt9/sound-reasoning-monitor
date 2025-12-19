"""
Database schema for reproducible forecasting experiments.

Design principles:
1. Immutable records - never UPDATE, always INSERT new versions
2. Store everything - all inputs, outputs, and intermediate states
3. Clear lineage - easy to trace what led to what
4. Easy querying - normalized tables, good indexes
5. No FK constraints - dev/prod compatibility

Schema:
┌─────────────┐
│  questions  │ ← Benchmark questions (from JSONL)
└─────────────┘
       ↑
       │
┌──────────────────┐
│ benchmark_runs   │ ← python benchmark_runner.py execution
└──────────────────┘
       ↑
       │
┌─────────────┐
│  forecasts  │ ← One row per question forecast (prediction + score)
└─────────────┘
       ↑
       │
┌────────────────────┐
│ forecast_sessions  │ ← Agent conversation trajectory (JSONL)
└────────────────────┘
       ↑
       │
┌───────────────────┐
│ monitor_critiques │ ← Monitor feedback iterations
└───────────────────┘
"""

from .neon import get_table_name


def get_create_questions_table_sql() -> str:
    """
    Benchmark questions from JSONL files.

    Immutable - inserted once when importing JSONL.

    Resolution encoding by question type:
    - Binary: 0.0 (false) or 1.0 (true)
    - Categorical: 0.0, 1.0, 2.0, ..., num_options - 1 (index into options array)
    - Numeric: actual float value
    """
    table = get_table_name("questions")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    question_id TEXT PRIMARY KEY,

    -- Benchmark info
    task TEXT NOT NULL,

    -- Question content
    question_text TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('binary', 'numeric', 'categorical')),

    -- Type-specific fields (all nullable)
    lower_bound FLOAT,
    upper_bound FLOAT,
    open_lower_bound BOOLEAN DEFAULT FALSE,
    open_upper_bound BOOLEAN DEFAULT FALSE,
    step_size FLOAT,
    options TEXT[],

    -- Ground truth (NULL if unresolved)
    resolution FLOAT,
    resolution_evidence TEXT,
    resolution_time TIMESTAMPTZ,

    -- Timing
    start_time TIMESTAMPTZ,

    -- Metadata (all additional JSONL fields)
    metadata JSONB NOT NULL DEFAULT '{{}}',

    -- Connections (for multi-question forecasting)
    connections JSONB DEFAULT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_{table}_task ON {table}(task);
CREATE INDEX IF NOT EXISTS idx_{table}_type ON {table}(question_type);
CREATE INDEX IF NOT EXISTS idx_{table}_resolution_time ON {table}(resolution_time);
CREATE INDEX IF NOT EXISTS idx_{table}_start_time ON {table}(start_time);
CREATE INDEX IF NOT EXISTS idx_{table}_connections ON {table} USING GIN (connections);
"""


def get_create_benchmark_runs_table_sql() -> str:
    """
    Tracks each `python benchmark_runner.py` execution.

    Immutable - one INSERT per benchmark run.
    """
    table = get_table_name("benchmark_runs")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- What was run
    benchmark_file TEXT NOT NULL,
    commit_hash TEXT,

    -- How it was configured
    model TEXT NOT NULL,
    monitor_model TEXT,
    max_turns INTEGER,
    monitor_max_iterations INTEGER,
    question_limit INTEGER,

    -- Full CLI command for reproducibility
    cli_command TEXT,
    config_json JSONB,

    -- Results summary
    num_questions INTEGER,
    num_completed INTEGER,
    num_failed INTEGER,
    avg_score FLOAT,

    -- Resource usage
    total_cost_usd FLOAT,
    total_duration_seconds FLOAT,

    -- Status
    status TEXT DEFAULT 'running',
    error_message TEXT,

    -- Output
    output_dir TEXT,

    -- Timestamps
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_{table}_file ON {table}(benchmark_file);
CREATE INDEX IF NOT EXISTS idx_{table}_commit ON {table}(commit_hash);
CREATE INDEX IF NOT EXISTS idx_{table}_model ON {table}(model);
CREATE INDEX IF NOT EXISTS idx_{table}_status ON {table}(status);
CREATE INDEX IF NOT EXISTS idx_{table}_started ON {table}(started_at DESC);
"""


def get_create_forecasts_table_sql() -> str:
    """
    Central table: one row per forecast attempt.

    Links question → prediction → score.
    Immutable - one INSERT per forecast.
    """
    table = get_table_name("forecasts")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    forecast_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- What question
    question_id UUID,  -- Optional: UUID reference to questions table
    question_task_id TEXT,  -- Primary identifier: JSONL question_id

    -- Which benchmark run
    benchmark_run_id UUID,

    -- The prediction
    prediction JSONB NOT NULL,
    prediction_type TEXT NOT NULL,

    -- The score (NULL if question unresolved)
    score FLOAT,
    scoring_method TEXT,

    -- Metadata
    model TEXT NOT NULL,
    commit_hash TEXT,

    -- Performance
    duration_seconds FLOAT,
    total_tokens INTEGER,
    cost_usd FLOAT,

    -- Status
    status TEXT DEFAULT 'completed',
    error_message TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_{table}_question ON {table}(question_id);
CREATE INDEX IF NOT EXISTS idx_{table}_run ON {table}(benchmark_run_id);
CREATE INDEX IF NOT EXISTS idx_{table}_task_id ON {table}(question_task_id);
CREATE INDEX IF NOT EXISTS idx_{table}_created ON {table}(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_{table}_score ON {table}(score) WHERE score IS NOT NULL;
"""


def get_create_forecast_sessions_table_sql() -> str:
    """
    Agent conversation trajectories.

    Stores full JSONL of agent session (for replay/analysis).
    Immutable - INSERT after session completes.
    """
    table = get_table_name("forecast_sessions")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    session_id TEXT PRIMARY KEY,

    -- Links
    forecast_id UUID,
    question_id UUID,
    benchmark_run_id UUID,

    -- Full conversation
    main_conversation_jsonl TEXT NOT NULL,
    subagent_jsonls JSONB,

    -- Summary stats
    num_iterations INTEGER,
    num_monitor_critiques INTEGER,
    final_prediction JSONB,

    -- Metadata
    model TEXT,
    monitor_model TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_{table}_forecast ON {table}(forecast_id);
CREATE INDEX IF NOT EXISTS idx_{table}_question ON {table}(question_id);
CREATE INDEX IF NOT EXISTS idx_{table}_run ON {table}(benchmark_run_id);
"""


def get_create_monitor_critiques_table_sql() -> str:
    """
    Monitor feedback iterations.

    Immutable - one INSERT per critique.
    """
    table = get_table_name("monitor_critiques")
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    critique_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Links
    session_id TEXT NOT NULL,
    forecast_id UUID,
    iteration INTEGER NOT NULL,

    -- The critique
    critique_text TEXT NOT NULL,
    proposed_forecast JSONB,
    action TEXT,

    -- Metadata
    model TEXT NOT NULL,
    duration_ms INTEGER,
    input_tokens INTEGER,
    output_tokens INTEGER,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(session_id, iteration)
);

CREATE INDEX IF NOT EXISTS idx_{table}_session ON {table}(session_id);
CREATE INDEX IF NOT EXISTS idx_{table}_forecast ON {table}(forecast_id);
CREATE INDEX IF NOT EXISTS idx_{table}_created ON {table}(created_at DESC);
"""


async def init_all_tables():
    """
    Initialize all tables for forecasting experiments.

    Safe to run multiple times (idempotent).
    """
    from .neon import get_db_pool, get_stage

    pool = await get_db_pool()
    if not pool:
        return False

    stage = get_stage()
    print(f"[DB] Initializing forecasting schema (stage={stage})")

    try:
        async with pool.acquire() as conn:
            await conn.execute(get_create_questions_table_sql())
            print(f"[DB] ✓ {get_table_name('questions')}")

            await conn.execute(get_create_benchmark_runs_table_sql())
            print(f"[DB] ✓ {get_table_name('benchmark_runs')}")

            await conn.execute(get_create_forecasts_table_sql())
            print(f"[DB] ✓ {get_table_name('forecasts')}")

            await conn.execute(get_create_forecast_sessions_table_sql())
            print(f"[DB] ✓ {get_table_name('forecast_sessions')}")

            await conn.execute(get_create_monitor_critiques_table_sql())
            print(f"[DB] ✓ {get_table_name('monitor_critiques')}")

        print(f"[DB] Schema initialized successfully")
        return True
    except Exception as e:
        print(f"[DB] Failed to initialize schema: {e}")
        import traceback
        traceback.print_exc()
        return False
