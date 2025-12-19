# Sound Reasoning Monitor - Database Architecture & Control Flow

## Executive Summary

This document defines a **modular, reproducible database architecture** for the sound-reasoning-monitor forecasting system that supports:

- ✅ **Dual Mode Operation**: Backtesting (known resolutions) + Production (unknown resolutions)
- ✅ **Full Reproducibility**: Track every experiment with commit hashes, configurations, and trajectories
- ✅ **Iterative Improvement**: Link evaluation runs to track changes and improvements over time
- ✅ **Memory System Integration**: Claude Agent SDK with CLAUDE.md memory loading
- ✅ **Scalable Storage**: Modular design for pruning and archival strategies
- ✅ **Connected Questions**: Support multi-question evaluations with unified scoring

**Sections:**

1. Database Schema Design
2. Control Flow Diagrams
3. Reproducibility & Experiment Tracking
4. Code Architecture
5. Migration Plan
6. Open Questions

---

## Current State Analysis

The sound-reasoning-monitor project currently uses **PostgreSQL (via Neon)** with async connection pooling. The existing system has 5 core tables plus 2 utility tables.

### Key Findings

✅ **No Question Duplication**: Questions have UNIQUE constraint on `task_id` and use `ON CONFLICT DO UPDATE` (upsert pattern), so rerunning benchmarks does NOT duplicate questions.

⚠️ **Partial Integration**: Only `benchmark_runs` start/end are logged. Individual forecasts, sessions, and monitor critiques have infrastructure but aren't called.

📊 **Current Tables**: 7 tables total (questions, benchmark_runs, forecasts, forecast_sessions, monitor_critiques, monitor_calls, session_checkpoints)

---

## Database Schema Design

### Design Goals

1. **Modularity**: Separate tables for questions, evaluations, runs, trajectories, and monitors
2. **Dual Mode Support**:
   - **Backtesting Mode**: Questions have known resolutions, scores computed immediately
   - **Production Mode**: Questions have NULL resolutions, scores computed later when resolved
3. **Reproducibility**: Every run tracked with git commit, config, memory files, and full trajectories
4. **Iterative Experimentation**: Link evaluation runs to track improvements over time
5. **Storage Efficiency**: Separate large data (trajectories) from metadata for easy pruning

### Schema Architecture Diagram

```
┌─────────────┐
│  questions  │ ← Simplified question storage
└─────────────┘
       ↑
       │ question_id
       │
┌──────────────────┐
│  evaluations     │ ← Evaluation definitions (which questions, memory config)
└──────────────────┘
       ↑
       │ evaluation_id
       │
┌──────────────────┐
│ evaluation_runs  │ ← Each evaluation execution (tracks score, changes)
└──────────────────┘
       ↑
       │ evaluation_run_id
       │
┌─────────────┐
│ trajectories │ ← Agent conversation + results (output, prediction, score)
└─────────────┘
       ↑
       │ trajectory_id
       │
┌─────────────┐
│  monitors   │ ← Reasoning monitor iterations
└─────────────┘
```

### New Table Definitions

#### 1. **questions** - Simplified Question Storage

**Purpose:** Store benchmark questions with minimal required fields.

**Schema:**

```sql
CREATE TABLE questions (
    question_id TEXT PRIMARY KEY,  -- From JSONL, used for duplicate checking

    -- Benchmark info
    task TEXT NOT NULL,  -- Benchmark name (e.g., "minibench", "kalshi_spy")

    -- Question content
    question_text TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('binary', 'numeric', 'categorical')),

    -- Type-specific fields (all nullable)
    lower_bound FLOAT,
    upper_bound FLOAT,
    open_lower_bound BOOLEAN DEFAULT FALSE,
    open_upper_bound BOOLEAN DEFAULT FALSE,
    step_size FLOAT,  -- For discrete numeric questions
    options TEXT[],  -- For categorical questions

    -- Ground truth (NULL if unresolved)
    resolution FLOAT,
    resolution_evidence TEXT,
    resolution_time TIMESTAMPTZ,

    -- Timing
    start_time TIMESTAMPTZ,  -- Backtesting cutoff - when agent should run

    -- Metadata (all additional JSONL fields)
    metadata JSONB NOT NULL DEFAULT '{}',

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_questions_task ON questions(task);
CREATE INDEX idx_questions_type ON questions(question_type);
CREATE INDEX idx_questions_resolution_time ON questions(resolution_time);
CREATE INDEX idx_questions_start_time ON questions(start_time);
```

**Key Design Decisions:**

- ✅ `question_id` from JSONL (TEXT PRIMARY KEY) - prevents duplicates on re-import
- ✅ `task` is the benchmark name (no longer tracking source_file, source_platform)
- ✅ Removed: `task_id`, `source_file`, `source_platform`, `resolved_at`, `published_time`, `close_time`, `source_url`
- ✅ All removed fields can be stored in `metadata` if needed
- ✅ Resolution encoding by type:
  - Binary: 0.0 (false) or 1.0 (true)
  - Categorical: 0.0, 1.0, 2.0, ..., num_options - 1 (index into options array)
  - Numeric: actual float value
- ✅ Discrete numeric questions use `step_size` field (not categorical)

**Key Changes from Current:**

- Removed: task_id, source_file, source_platform, bounds, options (moved to metadata)
- Added: resolution_evidence, connections
- Simplified: type field (3 types only)

---

#### 2. **evaluations** - Evaluation Definitions

**Purpose:** Define evaluation configurations (which questions, memory system version, starting point).

**Proposed Columns:**

- `evaluation_id` (UUID, PRIMARY KEY)
- `question_id` (TEXT, NOT NULL) - Which question(s) to evaluate
- `commit_hash` (TEXT, NOT NULL) - Git commit for reproducibility
- `version` (INTEGER, DEFAULT 0) - Memory system version (0 for now)
- `config` (JSONB) - Additional evaluation config
- `created_at` (TIMESTAMPTZ, DEFAULT NOW())

**Notes:**

- Uses commit_hash to decide what files to load
- Can specify which trajectory to continue from
- Part of task instructions can specify what memory files to load
- Enables continuing conversations or something similar

---

#### 3. **evaluation_runs** - Evaluation Executions

**Purpose:** Track each execution of an evaluation with results.

**Proposed Columns:**

- `evaluation_run_id` (UUID, PRIMARY KEY)
- `evaluation_id` (UUID, NOT NULL) - Links to evaluations table
- `prev_evaluation_run_id` (UUID) - Previous run (for iterative improvement)
- `changes_from_prev_evaluation` (TEXT) - Description of changes (optional, for automated experiments)
- `commit_hash` (TEXT, NOT NULL) - Git commit at execution time
- `score` (FLOAT) - Final score for this run
- `num_trajectories` (INTEGER) - Number of trajectories generated
- `total_cost_usd` (FLOAT) - Total cost
- `total_duration_seconds` (FLOAT) - Total time
- `status` (TEXT, DEFAULT 'running') - Status: running/completed/failed
- `started_at` (TIMESTAMPTZ, DEFAULT NOW())
- `completed_at` (TIMESTAMPTZ)

**Notes:**

- Replaces current benchmark_runs
- Supports iterative experimentation tracking
- Links runs in a chain for automated improvement

---

#### 4. **trajectories** - Agent Conversations + Results

**Purpose:** Store full agent trajectories with outputs and scoring.

**Proposed Columns:**

- `trajectory_id` (TEXT, PRIMARY KEY, UNIQUE) - Unique trajectory identifier
- `question_id` (TEXT, NOT NULL) - Which question was answered
- `evaluation_run_id` (UUID) - Links to evaluation_runs (NULL if standalone)
- `commit_hash` (TEXT, NOT NULL) - Git commit
- `full_trajectory` (TEXT, NOT NULL) - Complete conversation JSONL or JSON
- `output` (TEXT) - Final output from agent
- `summary` (TEXT) - Summary of trajectory (same as output for now, later use trajectory summarizer)
- `prediction` (JSONB) - Extracted prediction from output
- `score` (FLOAT) - Score from scoring against resolution (NULL if no resolution)
- `model` (TEXT, NOT NULL) - Model used
- `total_tokens` (INTEGER) - Total tokens used
- `cost_usd` (FLOAT) - Cost of generation
- `duration_seconds` (FLOAT) - Time taken
- `created_at` (TIMESTAMPTZ, DEFAULT NOW())

**Notes:**

- Replaces current forecasts + forecast_sessions
- full_trajectory saved using forking mechanism or JSON directly
- When trajectory generated: adds output, summary, prediction, score
- Combines conversation + results in one table

---

#### 5. **monitors** - Reasoning Monitor Iterations

**Purpose:** Track reasoning monitor feedback iterations.

**Proposed Columns:**

- `monitor_name` (TEXT, NOT NULL) - Monitor name (always "reasoning_monitor" for now)
- `monitor_iteration` (INTEGER, NOT NULL) - Iteration number (1, 2, 3...)
- `trajectory_id` (TEXT, NOT NULL) - Links to trajectories table
- `monitor_output` (TEXT, NOT NULL) - Monitor's critique/feedback
- `proposed_forecast` (JSONB) - Forecast proposed at this iteration
- `action` (TEXT) - Action taken (APPROVE/REJECT/etc.)
- `model` (TEXT, NOT NULL) - Model used for monitoring
- `duration_ms` (INTEGER) - Time to generate critique
- `input_tokens` (INTEGER) - Input tokens
- `output_tokens` (INTEGER) - Output tokens
- `created_at` (TIMESTAMPTZ, DEFAULT NOW())
- **UNIQUE (monitor_name, monitor_iteration, trajectory_id)** - Composite unique key

**Notes:**

- Replaces current monitor_critiques + monitor_calls
- Subagent monitor removed (only reasoning monitor)
- Composite key: (monitor_name, monitor_iteration, trajectory_id)

---

### Design Principles for New Schema

1. **Memory System Integration**: Support for Claude.md and Agent SDK memory features
2. **Shared Memory Saved to DB**: Agents cannot write to shared memory; only saved to PostgreSQL
3. **Connected Questions**: Questions with connections field run together
4. **Unified Scoring**: Use Metaculus scoring functions for all types
5. **Storage Optimization**: Trajectories/monitors can get big, plan for pruning and cheaper storage
6. **Migration Path**: Move from Neon (fast) to Aurora (cheaper) later

---

## Control Flow & System Architecture

### Dual Mode Operation

The system operates in two distinct modes:

#### Mode 1: Backtesting (Known Resolutions)

**Use Case**: Evaluate forecaster performance on historical questions with known outcomes

**Characteristics:**

- Questions imported with `resolution` field populated
- Scores computed immediately after prediction
- Used for model evaluation and improvement
- Typical scale: 10-1000 questions per run

**Flow:**

```
1. Import questions with resolutions (scripts/import_questions.py)
   → INSERT into questions table (resolution NOT NULL)

2. Create evaluation definition
   → INSERT into evaluations table (links to question_ids)

3. Run evaluation
   → INSERT into evaluation_runs (status='running')
   → For each question:
      a. Load memory files from commit_hash
      b. Run forecaster agent → generate prediction
      c. Save trajectory → INSERT into trajectories
      d. Save monitor iterations → INSERT into monitors
      e. Compute score using resolution → UPDATE trajectories.score
   → UPDATE evaluation_runs (status='completed', avg score, etc.)

4. Analyze results
   → Query trajectories joined with questions for analysis
```

#### Mode 2: Production Forecasting (Unknown Resolutions)

**Use Case**: Generate forecasts for new questions without known outcomes

**Characteristics:**

- Questions imported with `resolution` = NULL
- Scores remain NULL until question resolves
- Used for live forecasting and submission
- Typical scale: 1-100 questions per run

**Flow:**

```
1. Import questions without resolutions
   → INSERT into questions table (resolution NULL)

2. Create evaluation definition
   → INSERT into evaluations table

3. Run evaluation
   → INSERT into evaluation_runs (status='running')
   → For each question:
      a. Load memory files from commit_hash
      b. Run forecaster agent → generate prediction
      c. Save trajectory → INSERT into trajectories (score NULL)
      d. Save monitor iterations → INSERT into monitors
   → UPDATE evaluation_runs (status='completed', score NULL)

4. (Later) When question resolves:
   → UPDATE questions SET resolution = <value>
   → Compute scores for all trajectories:
      → UPDATE trajectories SET score = computed_score
         WHERE question_id = <resolved_question_id>
   → Recalculate evaluation_runs average scores
```

### Control Flow Diagram: Backtesting

```
┌─────────────────────────────────────────────────────────────┐
│ 1. SETUP: Import Questions + Create Evaluation             │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ questions table                     │
        │ - question_id, question, type       │
        │ - resolution ✓ (NOT NULL)          │
        │ - connections, metadata             │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ evaluations table                   │
        │ - evaluation_id                     │
        │ - question_ids (array or single)    │
        │ - commit_hash, version              │
        │ - memory_files, config              │
        └─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. EXECUTION: Run Evaluation                                │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ evaluation_runs table               │
        │ CREATE: status='running'            │
        │ Returns: evaluation_run_id          │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ FOR EACH QUESTION:                  │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ A. Load Memory System               │
        │ - Git checkout commit_hash          │
        │ - Load CLAUDE.md, skills, etc.      │
        │ - Agent SDK add_dirs()              │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ B. Run Forecaster Agent             │
        │ - Initialize Claude Agent SDK       │
        │ - Pass question + memory context    │
        │ - Generate prediction (JSONB)       │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ C. Monitor Iterations (if enabled)  │
        │ FOR iteration in 1..max_iterations: │
        │   - Critique trajectory             │
        │   - Save to monitors table          │
        │   - Refine prediction if needed     │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ monitors table                      │
        │ INSERT: (monitor_name,              │
        │          monitor_iteration,         │
        │          trajectory_id,             │
        │          monitor_output, ...)       │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ D. Save Trajectory + Compute Score  │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ trajectories table                  │
        │ INSERT:                             │
        │ - trajectory_id (UUID/session_id)   │
        │ - question_id                       │
        │ - evaluation_run_id                 │
        │ - full_trajectory (JSONL/JSON)      │
        │ - output, summary                   │
        │ - prediction (JSONB)                │
        │ - score ✓ (computed immediately)   │
        │ - model, tokens, cost, duration     │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ LOOP BACK for next question         │
        └─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. COMPLETION: Update Evaluation Run                        │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ evaluation_runs table               │
        │ UPDATE:                             │
        │ - status='completed'                │
        │ - score (avg across trajectories)   │
        │ - num_trajectories                  │
        │ - total_cost_usd, duration          │
        │ - completed_at timestamp            │
        └─────────────────────────────────────┘
```

### Control Flow Diagram: Production Forecasting

```
┌─────────────────────────────────────────────────────────────┐
│ 1. SETUP: Import Questions (resolution=NULL)                │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ questions table                     │
        │ - question_id, question, type       │
        │ - resolution = NULL ⚠️             │
        │ - connections, metadata             │
        └─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. EXECUTION: Same as Backtesting                           │
│    (but score = NULL in trajectories)                       │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ trajectories table                  │
        │ - prediction saved                  │
        │ - score = NULL ⚠️                  │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ evaluation_runs table               │
        │ - status='completed'                │
        │ - score = NULL (no avg possible)    │
        └─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. LATER: Question Resolves                                 │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ UPDATE questions                    │
        │ SET resolution = <value>            │
        │ WHERE question_id = <id>            │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ Scoring Job (automated or manual)   │
        │ - Find all trajectories for q_id   │
        │ - Compute scores                    │
        │ - Update trajectories               │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ UPDATE trajectories                 │
        │ SET score = compute_score(          │
        │   prediction, resolution, type)     │
        │ WHERE question_id = <id>            │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ Recalculate evaluation_runs scores  │
        │ UPDATE evaluation_runs              │
        │ SET score = AVG(trajectory scores)  │
        │ WHERE evaluation_run_id IN (...)    │
        └─────────────────────────────────────┘
```

### Connected Questions Flow

When questions have `connections` field linking multiple questions:

```
┌─────────────────────────────────────────────────────────────┐
│ Connected Questions Example:                                │
│                                                             │
│ Question A: "Will X happen?" → {pred_final: "qA"}          │
│ Question B: "If X, will Y?" → {pred_final: "qB",           │
│                                 depends_on: "qA"}           │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ Evaluation Setup:                   │
        │ - Group connected questions         │
        │ - Run in single agent session       │
        │ - OR run separately but link        │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ OPTION A: Single Trajectory         │
        │ - One trajectory answers both       │
        │ - prediction = {                    │
        │     "qA": {prob: 0.7},              │
        │     "qB": {prob: 0.5}               │
        │   }                                 │
        │ - score computed from connections   │
        └─────────────────────────────────────┘
                            ↓
        ┌─────────────────────────────────────┐
        │ OPTION B: Separate Trajectories     │
        │ - trajectory_1 (qA) → pred_A        │
        │ - trajectory_2 (qB) → pred_B        │
        │ - Link via connections in questions │
        │ - Aggregate score across both       │
        └─────────────────────────────────────┘
```

**TODO: Clarify with user which option for connected questions**

---

## Reproducibility & Experiment Tracking

### Full Reproducibility via Commit Hash

Every evaluation run is fully reproducible:

```python
# To reproduce evaluation_run_id = "abc-123":
run = get_evaluation_run("abc-123")
evaluation = get_evaluation(run.evaluation_id)

# 1. Restore code state
git checkout evaluation.commit_hash

# 2. Restore memory system
memory_files = evaluation.memory_files  # {"CLAUDE.md": "path/to/file", ...}
# Load these files into Agent SDK

# 3. Get questions
questions = get_questions(evaluation.question_ids)

# 4. Run evaluation
# Result should match original run (modulo model stochasticity)
```

### Iterative Improvement Tracking

Link evaluation runs to track changes over time:

```
Experiment Chain:

Run 1 (baseline):
  evaluation_run_id: run-001
  prev_evaluation_run_id: NULL
  changes_from_prev: "Baseline model"
  score: 0.65

Run 2 (improve prompts):
  evaluation_run_id: run-002
  prev_evaluation_run_id: run-001
  changes_from_prev: "Updated system prompt in CLAUDE.md"
  score: 0.68

Run 3 (add tool):
  evaluation_run_id: run-003
  prev_evaluation_run_id: run-002
  changes_from_prev: "Added web search tool"
  score: 0.72
```

**Query to trace improvement:**

```sql
WITH RECURSIVE experiment_chain AS (
  -- Start with latest run
  SELECT * FROM evaluation_runs WHERE evaluation_run_id = 'run-003'
  UNION ALL
  -- Recursively get previous runs
  SELECT er.*
  FROM evaluation_runs er
  JOIN experiment_chain ec ON er.evaluation_run_id = ec.prev_evaluation_run_id
)
SELECT evaluation_run_id, score, changes_from_prev, started_at
FROM experiment_chain
ORDER BY started_at;
```

### What Gets Tracked

**Per Evaluation Run:**

- ✅ Git commit hash (exact code state)
- ✅ Memory files configuration (what was loaded)
- ✅ Model configuration (which models, parameters)
- ✅ All trajectories (full agent conversations)
- ✅ All monitor iterations (reasoning feedback)
- ✅ Scores (for resolved questions)
- ✅ Costs and performance metrics
- ✅ Link to previous run (for tracking improvements)

**Per Trajectory:**

- ✅ Full conversation JSONL/JSON
- ✅ Final output and summary
- ✅ Prediction in structured format
- ✅ Score (NULL if unresolved)
- ✅ Model, tokens, cost, duration

**Per Monitor Iteration:**

- ✅ Monitor output/critique
- ✅ Proposed forecast
- ✅ Action taken
- ✅ Performance metrics

### Analysis Capabilities

**Compare Evaluation Runs:**

```sql
SELECT
  er.evaluation_run_id,
  er.score,
  er.total_cost_usd,
  er.total_duration_seconds,
  COUNT(t.trajectory_id) as num_predictions
FROM evaluation_runs er
LEFT JOIN trajectories t ON t.evaluation_run_id = er.evaluation_run_id
WHERE er.evaluation_id = '<eval_id>'
GROUP BY er.evaluation_run_id
ORDER BY er.started_at DESC;
```

**Find Best Performing Trajectories:**

```sql
SELECT
  t.trajectory_id,
  t.question_id,
  t.score,
  t.model,
  t.cost_usd,
  q.question
FROM trajectories t
JOIN questions q ON q.question_id = t.question_id
WHERE t.score IS NOT NULL
ORDER BY t.score DESC
LIMIT 10;
```

**Analyze Monitor Effectiveness:**

```sql
SELECT
  t.trajectory_id,
  t.score,
  COUNT(m.monitor_iteration) as num_critiques,
  STRING_AGG(m.action, ' → ' ORDER BY m.monitor_iteration) as actions
FROM trajectories t
LEFT JOIN monitors m ON m.trajectory_id = t.trajectory_id
WHERE t.evaluation_run_id = '<run_id>'
GROUP BY t.trajectory_id, t.score
ORDER BY num_critiques DESC;
```

---

## Code Architecture

### Modular File Structure

```
src/
├── db/
│   ├── schema_v2.py           # New table definitions
│   ├── evaluation_v2.py       # CRUD operations for new schema
│   ├── neon.py                # Connection pool (reuse existing)
│   └── migrations/
│       └── migrate_to_v2.py   # Migration script
│
├── evaluation/
│   ├── runner.py              # Main evaluation orchestrator
│   ├── scoring.py             # Unified scoring functions (Metaculus)
│   └── connections.py         # Handle connected questions
│
├── memory/
│   ├── loader.py              # Load memory files from commit
│   ├── system.py              # Memory system management
│   └── claude_md.py           # CLAUDE.md parsing
│
├── forecaster/
│   ├── agent.py               # Claude Agent SDK wrapper
│   └── tools.py               # Forecasting tools
│
├── monitors/
│   ├── reasoning_monitor.py   # Reasoning monitor (existing, update)
│   └── monitor_utils.py       # Monitor helpers
│
└── backtesting/
    ├── loader.py              # Load questions from JSONL (update)
    └── evaluator.py           # Evaluation logic (reuse/update)

scripts/
├── import_questions_v2.py     # Import questions to new schema
├── run_evaluation.py          # CLI for running evaluations
├── resolve_questions.py       # Update resolutions + compute scores
└── migrate_to_v2.py           # Migrate from old to new schema
```

### Key Modules

#### 1. `src/db/schema_v2.py`

```python
"""New database schema definitions."""

async def init_v2_tables():
    """Initialize all v2 tables."""
    await create_questions_v2()
    await create_evaluations()
    await create_evaluation_runs()
    await create_trajectories()
    await create_monitors()
```

#### 2. `src/db/evaluation_v2.py`

```python
"""CRUD operations for v2 schema."""

# Questions
async def import_question(question_data: dict) -> str:
    """Import question with connections, resolution_evidence."""

# Evaluations
async def create_evaluation(
    question_ids: list[str],
    commit_hash: str,
    memory_files: dict,
    version: int = 0,
    start_trajectory: str | None = None,
    config: dict | None = None
) -> str:
    """Create evaluation definition."""

async def get_evaluation(evaluation_id: str) -> dict:
    """Get evaluation definition."""

# Evaluation Runs
async def start_evaluation_run(
    evaluation_id: str,
    prev_run_id: str | None = None,
    changes: str | None = None
) -> str:
    """Start new evaluation run."""

async def complete_evaluation_run(
    run_id: str,
    score: float | None,
    num_trajectories: int,
    total_cost: float,
    total_duration: float
):
    """Mark evaluation run as completed."""

# Trajectories
async def save_trajectory(
    trajectory_id: str,
    question_id: str,
    evaluation_run_id: str,
    commit_hash: str,
    full_trajectory: str,
    output: str,
    prediction: dict,
    score: float | None,
    model: str,
    tokens: int,
    cost: float,
    duration: float
):
    """Save trajectory with results."""

# Monitors
async def save_monitor_iteration(
    monitor_name: str,
    iteration: int,
    trajectory_id: str,
    monitor_output: str,
    proposed_forecast: dict | None,
    action: str,
    model: str,
    duration_ms: int,
    input_tokens: int,
    output_tokens: int
):
    """Save monitor critique iteration."""

# Scoring
async def update_trajectory_score(trajectory_id: str, score: float):
    """Update trajectory score when question resolves."""

async def resolve_question_and_score(
    question_id: str,
    resolution: float,
    resolution_evidence: str | None = None
):
    """
    Resolve question and update all trajectory scores.

    1. UPDATE questions SET resolution = <value>
    2. Get all trajectories for question_id
    3. Compute scores for each trajectory
    4. UPDATE trajectories SET score = <computed>
    5. Recalculate evaluation_runs averages
    """
```

#### 3. `src/evaluation/runner.py`

```python
"""Main evaluation orchestrator."""

class EvaluationRunner:
    """
    Runs evaluations in both backtesting and production modes.

    Handles:
    - Memory system loading
    - Agent initialization
    - Trajectory saving
    - Monitor integration
    - Scoring (if resolution available)
    """

    async def run_evaluation(
        self,
        evaluation_id: str,
        prev_run_id: str | None = None,
        changes: str | None = None
    ) -> str:
        """
        Run evaluation and return evaluation_run_id.

        Flow:
        1. Get evaluation definition
        2. Load memory system from commit_hash
        3. Get questions
        4. Start evaluation_run
        5. For each question:
           a. Run forecaster agent
           b. Save trajectory
           c. Save monitor iterations
           d. Compute score (if resolution available)
        6. Complete evaluation_run
        """

    async def run_question(
        self,
        question: dict,
        evaluation_run_id: str,
        commit_hash: str,
        memory_files: dict
    ) -> dict:
        """
        Run forecaster on single question.

        Returns trajectory data.
        """
```

#### 4. `src/memory/loader.py`

```python
"""Load memory files from git commit."""

class MemoryLoader:
    """
    Loads memory system from git commit.

    Handles:
    - Git checkout of specific commit
    - Loading CLAUDE.md, skills, custom instructions
    - Passing to Agent SDK via add_dirs()
    """

    def load_memory(
        self,
        commit_hash: str,
        memory_files: dict
    ) -> dict:
        """
        Load memory files.

        Args:
            commit_hash: Git commit to checkout
            memory_files: {"CLAUDE.md": "path/...", ...}

        Returns:
            Loaded memory configuration for Agent SDK
        """
```

#### 5. `scripts/run_evaluation.py`

```python
"""CLI for running evaluations."""

# Example usage:
# python scripts/run_evaluation.py \
#   --questions benchmarks/metaculus/minibench.jsonl \
#   --model sonnet \
#   --memory-version 0 \
#   --monitor-iterations 3

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--questions', required=True)
    parser.add_argument('--model', default='sonnet')
    parser.add_argument('--memory-version', type=int, default=0)
    parser.add_argument('--monitor-iterations', type=int, default=0)
    parser.add_argument('--prev-run-id', help='Link to previous run')
    parser.add_argument('--changes', help='Description of changes')

    args = parser.parse_args()

    # 1. Import questions (if not already imported)
    question_ids = await import_questions_from_jsonl(args.questions)

    # 2. Create evaluation
    evaluation_id = await create_evaluation(
        question_ids=question_ids,
        commit_hash=get_git_commit(),
        memory_files=discover_memory_files(),  # Auto-discover
        version=args.memory_version
    )

    # 3. Run evaluation
    runner = EvaluationRunner(
        model=args.model,
        monitor_iterations=args.monitor_iterations
    )

    run_id = await runner.run_evaluation(
        evaluation_id=evaluation_id,
        prev_run_id=args.prev_run_id,
        changes=args.changes
    )

    print(f"Evaluation run completed: {run_id}")
```

#### 6. `scripts/resolve_questions.py`

```python
"""Resolve questions and compute scores."""

# Example usage:
# python scripts/resolve_questions.py \
#   --question-id q123 \
#   --resolution 1.0 \
#   --evidence "Market closed at $150"

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--question-id', required=True)
    parser.add_argument('--resolution', type=float, required=True)
    parser.add_argument('--evidence', help='Resolution evidence')

    args = parser.parse_args()

    # This will:
    # 1. UPDATE questions SET resolution = <value>
    # 2. Compute scores for all trajectories
    # 3. Update evaluation_runs averages
    await resolve_question_and_score(
        question_id=args.question_id,
        resolution=args.resolution,
        resolution_evidence=args.evidence
    )

    print(f"Question {args.question_id} resolved and scored")
```

---

## Current State Database Schema

### Current Architecture Diagram

```
┌─────────────┐
│  questions  │ ← Benchmark questions (from JSONL)
└─────────────┘
       ↑
       │ question_id
       │
┌──────────────────┐
│ benchmark_runs   │ ← python benchmark_runner.py execution
└──────────────────┘
       ↑
       │ benchmark_run_id
       │
┌─────────────┐
│  forecasts  │ ← One row per question forecast (prediction + score)
└─────────────┘
       ↑
       │ forecast_id
       │
┌────────────────────┐
│ forecast_sessions  │ ← Agent conversation trajectory (JSONL)
└────────────────────┘
       ↑
       │ session_id
       │
┌───────────────────┐
│ monitor_critiques │ ← Monitor feedback iterations
└───────────────────┘
```

### Table Details

#### 1. **questions** - Benchmark Questions

_Location: [src/db/schema.py:40-83](src/db/schema.py#L40-L83)_

**Purpose:** Store benchmark questions imported from JSONL files (immutable).

**Key Fields:**

- `question_id` (UUID) - Primary key
- `task_id` (TEXT, UNIQUE) - Source identifier
- `question_text` (TEXT) - The question
- `question_type` (TEXT) - 'binary', 'numeric', or 'categorical'
- `resolution` (FLOAT) - Ground truth (NULL if unresolved)
- `metadata` (JSONB) - All additional JSONL fields
- Type-specific: `lower_bound`, `upper_bound`, `options` (JSONB)

**Indexes:** task_id, source_file, source_platform, question_type

---

#### 2. **benchmark_runs** - Execution Tracking

_Location: [src/db/schema.py:86-139](src/db/schema.py#L86-L139)_

**Purpose:** Track each `python benchmark_runner.py` execution.

**Key Fields:**

- `run_id` (UUID) - Primary key
- `benchmark_file` (TEXT) - Path to JSONL file
- `commit_hash` (TEXT) - Git commit for reproducibility
- Configuration: `model`, `monitor_model`, `max_turns`, `monitor_max_iterations`
- Results: `num_questions`, `num_completed`, `num_failed`, `avg_score`
- Performance: `total_cost_usd`, `total_duration_seconds`
- `status` (TEXT) - 'running', 'completed', 'failed', 'cancelled'
- `cli_command` (TEXT) - Full CLI command for reproducibility

**Indexes:** benchmark_file, commit_hash, model, status, started_at DESC

---

#### 3. **forecasts** - Predictions & Scores

_Location: [src/db/schema.py:142-190](src/db/schema.py#L142-L190)_

**Purpose:** Central table linking questions → predictions → scores.

**Key Fields:**

- `forecast_id` (UUID) - Primary key
- `question_id` (UUID) - Links to questions
- `benchmark_run_id` (UUID) - Links to benchmark_runs
- `prediction` (JSONB) - The prediction object
- `score` (FLOAT) - Score from resolution
- `model` (TEXT) - Model that made prediction
- Performance: `duration_seconds`, `total_tokens`, `cost_usd`
- `status` (TEXT) - 'completed' or 'failed'

**Indexes:** question_id, benchmark_run_id, question_task_id, created_at DESC, score

---

#### 4. **forecast_sessions** - Agent Trajectories

_Location: [src/db/schema.py:193-229](src/db/schema.py#L193-L229)_

**Purpose:** Store complete agent conversation history for replay/analysis.

**Key Fields:**

- `session_id` (TEXT) - Primary key
- `forecast_id` (UUID) - Links to forecasts
- `main_conversation_jsonl` (TEXT) - Full JSONL of agent conversation
- `subagent_jsonls` (JSONB) - Trajectories of subagents
- `num_iterations` (INTEGER) - Total conversation turns
- `num_monitor_critiques` (INTEGER) - Number of monitor feedback iterations
- `final_prediction` (JSONB) - Final prediction from session

**Indexes:** forecast_id, question_id, benchmark_run_id

---

#### 5. **monitor_critiques** - Monitor Feedback

_Location: [src/db/schema.py:232-267](src/db/schema.py#L232-L267)_

**Purpose:** Store each feedback iteration from the monitoring agent.

**Key Fields:**

- `critique_id` (UUID) - Primary key
- `session_id` (TEXT) - Which session this critique belongs to
- `iteration` (INTEGER) - Which iteration (1, 2, 3...)
- `critique_text` (TEXT) - The critique/feedback
- `proposed_forecast` (JSONB) - Proposed prediction
- `action` (TEXT) - Action taken (accept, reject, modify)
- Metrics: `duration_ms`, `input_tokens`, `output_tokens`

**Constraint:** UNIQUE(session_id, iteration)

**Indexes:** session_id, forecast_id, created_at DESC

---

## Control Flow

### Benchmark Execution Flow

_Location: [benchmark_runner.py](benchmark_runner.py)_

```
1. main() starts
   ↓
2. log_benchmark_start()  [src/db/benchmark_logger.py:32-67]
   → create_benchmark_run() [src/db/evaluation.py]
   → INSERT into benchmark_runs (status='running')
   → Returns run_id (UUID)
   ↓
3. load_benchmark()
   → Loads questions from JSONL file
   ↓
4. run_evaluation()  [src/backtesting/evaluator.py]
   → Creates ForecasterAgent
   → For each question:
      → evaluate_question()
      → agent.run() - executes forecast
      → Returns QuestionResult (prediction + metadata)
   ↓
5. compute_scores()  [benchmark_runner.py:56-127]
   → For each result, extracts resolution
   → Calls binary/numeric/multiple_choice_baseline_score()
   → Stores score in result.bot_score
   ↓
6. log_benchmark_end()  [src/db/benchmark_logger.py:70-105]
   → update_benchmark_run() [src/db/evaluation.py]
   → UPDATE benchmark_runs SET status='completed', avg_score=..., etc.
   ↓
7. save_results_json() + generate_evaluation_readme()
   → Outputs local JSON/markdown reports
```

### Database Write Operations

**File:** [src/db/evaluation.py](src/db/evaluation.py)

All operations are async using `asyncpg`:

1. **create_benchmark_run()** - INSERT new benchmark_runs entry
2. **update_benchmark_run()** - UPDATE benchmark_runs with results
3. **save_forecast()** - INSERT into forecasts _(NOT currently called)_
4. **save_forecast_session()** - INSERT/UPSERT into forecast*sessions *(NOT currently called)\_
5. **save_monitor_critique()** - INSERT into monitor*critiques *(NOT currently called)\_

### Database Read Operations

**File:** [src/db/evaluation.py](src/db/evaluation.py)

1. **get_question_by_task_id()** - Query questions by task_id
2. **get_benchmark_run()** - Query benchmark_runs by run_id

---

## Code Organization

### Core Database Modules

```
src/db/
├── neon.py              - Connection pool, stage management (dev/prod)
├── schema.py            - Table definitions, init_all_tables()
├── evaluation.py        - CRUD operations (async)
└── benchmark_logger.py  - High-level logging wrapper with error handling
```

### Key Functions

**Connection Management** ([src/db/neon.py](src/db/neon.py)):

- `get_db_pool()` - Returns asyncpg connection pool
- `get_stage()` - Returns 'dev' or 'prod'
- `get_table_name(base_name)` - Returns stage-appropriate table name

**Schema Initialization** ([src/db/schema.py](src/db/schema.py)):

- `init_all_tables()` - Creates all 5 tables with indexes (idempotent)

**Logging Wrappers** ([src/db/benchmark_logger.py](src/db/benchmark_logger.py)):

- `log_benchmark_start()` - Wraps create_benchmark_run() with error handling
- `log_benchmark_end()` - Wraps update_benchmark_run() with error handling
- `get_current_run_id()` - Returns global run_id

### Scripts

```
scripts/
├── migrate_db.py        - Initialize database schema
├── import_questions.py  - Import JSONL questions into questions table
└── init_db.py          - Legacy initialization script
```

---

## Environment Configuration

**Required Environment Variables:**

- `DATABASE_URL` - PostgreSQL connection string
  - Example: `postgresql://user:pass@host:5432/database?sslmode=require`
  - If not set: System continues without database logging

**Optional Environment Variables:**

- `STAGE` - 'dev' (default) or 'prod'
  - Controls table naming: `forecasts_dev` vs `forecasts`
  - Enables dev/prod isolation on same database

**Loading:**

- Via `.env` file (python-dotenv)
- Located at project root: `/Users/ram/Github/sound-reasoning-monitor/.env`

---

## Design Principles

_From [src/db/schema.py:1-35](src/db/schema.py#L1-L35)_

1. **Immutable Records** - Never UPDATE, always INSERT new versions
2. **Store Everything** - All inputs, outputs, and intermediate states
3. **Clear Lineage** - Easy to trace what led to what
4. **Easy Querying** - Normalized tables, good indexes
5. **No FK Constraints** - Dev/prod compatibility
6. **Graceful Degradation** - Benchmarks continue if DB unavailable

---

## Current Implementation Status

### ✅ Implemented

- Benchmark start/end logging (aggregate metrics)
- Full schema designed and ready
- Connection pooling with stage support
- Graceful error handling
- Script for schema initialization

### ⚠️ Partially Implemented

- Individual forecast tracking (functions exist but not integrated)
- Session/trajectory storage (functions exist but not integrated)
- Monitor critique storage (functions exist but not integrated)
- Question import (script exists but not automated)

### Integration Points

**Currently Active:**

- [benchmark_runner.py:250-259](benchmark_runner.py#L250-L259) - `log_benchmark_start()`
- [benchmark_runner.py:286-295](benchmark_runner.py#L286-L295) - `log_benchmark_end()`

**Not Yet Integrated:**

- `save_forecast()` - Should be called after each question evaluation
- `save_forecast_session()` - Should be called after agent completes
- `save_monitor_critique()` - Should be called during monitor iterations
- Question import - Should run before benchmarks to populate `questions` table

---

## Error Handling

All database operations are wrapped in try-catch blocks:

```python
try:
    # Database operation
    await create_benchmark_run(...)
except Exception as e:
    print(f"[DB] Could not log benchmark start: {e}")
    # Continue without database
```

**Key Behaviors:**

- All DB errors print `[DB]` prefixed messages
- Benchmarks continue even if database unavailable
- Returns None/False on failure, allowing callers to handle gracefully
- No exceptions propagate to benchmark execution

---

## Usage Examples

### Initialize Schema

```bash
# Set environment variable
export DATABASE_URL="postgresql://user:pass@host/db?sslmode=require"

# Initialize tables
python scripts/migrate_db.py
```

### Import Questions

```bash
# Import benchmark questions
python scripts/import_questions.py benchmarks/kalshi/resolved.jsonl
```

### Run Benchmark (with DB logging)

```bash
# Ensure DATABASE_URL is set
python benchmark_runner.py benchmarks/metaculus/minibench.jsonl --model sonnet
# Logs benchmark start/end to database
```

### Run Benchmark (without DB)

```bash
# Don't set DATABASE_URL
unset DATABASE_URL
python benchmark_runner.py benchmarks/metaculus/minibench.jsonl --model sonnet
# Runs normally, just doesn't log to database
```

---

---

## Migration Plan

### Phase 1: Schema Creation (New Tables)

**Create new tables alongside existing ones:**

1. Create `questions_v2` (new simplified schema)
2. Create `evaluations` (new table)
3. Create `evaluation_runs` (replaces benchmark_runs)
4. Create `trajectories` (replaces forecasts + forecast_sessions)
5. Create `monitors` (replaces monitor_critiques + monitor_calls)

**Files to create/modify:**

- [src/db/schema_v2.py](src/db/schema_v2.py) - New schema definitions
- [src/db/evaluation_v2.py](src/db/evaluation_v2.py) - New CRUD operations
- [scripts/migrate_to_v2.py](scripts/migrate_to_v2.py) - Migration script

### Phase 2: Data Migration (Optional)

**Migrate existing data to new schema:**

- Questions: Map current questions → questions_v2 (add connections, resolution_evidence)
- Benchmark runs: Map benchmark_runs → evaluation_runs
- Forecasts + Sessions: Merge into trajectories table

### Phase 3: Code Integration

**Update codebase to use new schema:**

1. **Question Loading** ([src/backtesting/loader.py](src/backtesting/loader.py))

   - Parse connections field from JSONL
   - Handle connected questions (run together)

2. **Evaluation Runner** (new file or update [benchmark_runner.py](benchmark_runner.py))

   - Create evaluation definition
   - Track evaluation_run
   - Save trajectories after each question
   - Handle memory system integration

3. **Monitor Integration** ([src/monitors/reasoning_monitor.py](src/monitors/reasoning_monitor.py))

   - Update to save to monitors table (not monitor_calls)
   - Remove subagent monitor references

4. **Memory System** (new module)
   - Implement Claude.md memory loading
   - Agent SDK add_dirs integration
   - Shared memory persistence to DB

### Phase 4: Deprecation

**Sunset old tables:**

- Mark old tables as deprecated
- Add `_deprecated` suffix
- Eventually drop after migration complete

---

## Open Questions

### 1. Connections Field Structure

**Question:** What is the exact structure of the `connections` JSONB field?

**Example provided:**

```json
{
  "pred_final": "<own question_id>"
}
```

**Clarifications needed:**

- Is this the minimal required structure?
- Can there be multiple connections? Format: `{"pred_final": "q1", "related": ["q2", "q3"]}`?
- What are the valid connection types besides "pred_final"?
- How should scoring work for connected questions?

### 2. Question Type Mapping

**Question:** How should "discrete" questions be handled?

**Statement:** "discrete will also be counted as numerical"

**Clarifications needed:**

- Should we store type as "discrete" in DB and map to "numeric" for scoring?
- Or normalize to "numeric" on import?
- What is the source of discrete questions (which platform)?
- Are there any special handling requirements?

### 3. Evaluations Table Scope

**Question:** Can one evaluation have multiple questions, or is it always 1:1?

**Current design:** Single `question_id` field

**Clarifications needed:**

- Should this be `question_ids` (JSONB array) to support multi-question evaluations?
- Or keep 1:1 and create multiple evaluation records?
- How do connected questions relate to evaluations?

### 4. Trajectory Continuation

**Question:** How does `start_trajectory` in evaluations work?

**Clarifications needed:**

- When continuing from a trajectory, do we fork the conversation or append to it?
- Is this related to Agent SDK's conversation continuation feature?
- Should we store relationship (parent_trajectory_id)?
- What happens to the previous trajectory's score?

### 5. Migration Strategy

**Question:** Should we migrate existing data or start fresh?

**Options:**

- **Option A**: Fresh start - only use new schema going forward
- **Option B**: Migrate existing benchmark_runs/forecasts to new schema
- **Option C**: Run both schemas in parallel during transition

**Recommendation needed**

### 6. Subagent Monitor Removal

**Question:** Should SubagentStopMonitor be completely removed?

**Current role:** Validates subagent output for post-cutoff information leakage

**Clarifications needed:**

- Is this validation no longer needed?
- Or should it be integrated into reasoning monitor?
- What happens to backtesting safety checks?

### 7. Memory System Integration

**Question:** What is the shared memory system architecture?

**Requirements:**

- Agents cannot write to shared memory
- Only saved to PostgreSQL
- Uses Claude.md and Agent SDK memory features

**Clarifications needed:**

- What files constitute "shared memory"? (CLAUDE.md, custom instructions, etc.)
- How are memory files loaded (add_dirs path)?
- Where are they stored in the DB? (new table or in evaluations.memory_files?)
- How does version field track memory system changes?

### 8. Storage and Pruning Strategy

**Question:** What is the pruning strategy for large tables?

**Requirements:**

- Trajectories/monitors can get very big
- Regularly prune and keep in cheaper storage
- Later move from Neon to Aurora

**Clarifications needed:**

- Retention policy? (keep last N days, keep by score threshold, etc.)
- Archive format? (S3, cheaper PostgreSQL instance, etc.)
- Should pruning be automated or manual?
- What triggers a migration from Neon to Aurora?

### 9. Scoring with Connections

**Question:** How does scoring work for connected questions?

**Statement:** "scoring functions are unified to store based on connections"

**Clarifications needed:**

- Does one trajectory answer multiple connected questions?
- Is the score aggregated across connections?
- Are predictions for connected questions in one JSONB or separate trajectories?
- Example workflow needed

### 10. Evaluation Run vs Evaluation

**Question:** What's the difference between creating an evaluation vs running it?

**Understanding:**

- Evaluation = definition (which questions, config, memory setup)
- Evaluation Run = execution (actual run with score, cost, duration)

**Clarifications needed:**

- Can one evaluation be run multiple times (different runs)?
- When would you update an evaluation definition vs create a new one?
- Is prev_evaluation_run_id linking runs within same evaluation, or across different evaluations?

---

## Recommended Next Steps

1. **User answers open questions** (especially #1, 2, 3, 7, 9, 10 - critical for schema design)
2. **Finalize schema design** based on answers
3. **Create schema_v2.py** with new table definitions
4. **Create migration script** (scripts/migrate_to_v2.py)
5. **Implement CRUD operations** (src/db/evaluation_v2.py)
6. **Update benchmark runner** to use new schema
7. **Implement memory system integration**
8. **Test with small benchmark**
9. **Migrate existing data** (if needed)
10. **Deprecate old tables**

---

## Summary

The database redesign aims to support:

- ✅ Memory-based forecasting with Claude Agent SDK
- ✅ Connected questions that run together
- ✅ Trajectory continuation and iterative improvement
- ✅ Simplified schema with better storage efficiency
- ✅ Reasoning monitor only (subagent monitor removed)
- ✅ Full trajectory persistence for analysis

**Critical blockers:** Open questions #1, 2, 3, 7, 9, 10 must be answered before implementation can begin.
