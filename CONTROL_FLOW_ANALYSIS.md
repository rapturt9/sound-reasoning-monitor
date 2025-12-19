# Forecasting Benchmark System - Control Flow Analysis

## Executive Summary

The sound-reasoning-monitor forecasting benchmark system is built on a clear sequential data flow from JSONL benchmark files through the database. This document traces that flow and identifies which code files handle each step.

---

## High-Level Data Flow

```
JSONL File
    ↓
[loader.py]  ← Load benchmark + create Question objects
    ↓
[benchmark_runner.py] ← Entry point orchestration
    ↓
[benchmark_logger.py] → log_benchmark_start() → Insert into benchmark_runs
    ↓
questions loaded + agent initialized
    ↓
[evaluator.py]  ← run_evaluation() (sequential or parallel)
    ├─→ For each question:
    │   ├─→ [orchestrator.py] ← ForecasterAgent.run() - calls agent
    │   ├─→ [evaluator.py] → _log_forecast_to_db()
    │   │   └─→ [evaluation.py] → save_forecast()  → Insert into forecasts
    │   └─→ [evaluation.py] → save_forecast_session()  → Insert into forecast_sessions
    │
    ├─→ Monitor critique iterations (inside orchestrator):
    │   └─→ [evaluation.py] → save_monitor_critique()  → Insert into monitor_critiques
    │
    ↓
[benchmark_runner.py] → compute_scores()
    ↓
[benchmark_logger.py] → log_benchmark_end() → Update benchmark_runs
    ↓
[reports.py] ← Generate README + JSON output
    ↓
[graphs.py] ← Generate visualizations
```

---

## Database Schema - Table Relationships

```
┌──────────────────────────────────────────────────────────────────┐
│                     DATABASE TABLES                              │
└──────────────────────────────────────────────────────────────────┘

1. benchmark_runs  (1 row per CLI execution)
   ├─ run_id: UUID (PRIMARY KEY)
   ├─ benchmark_file: TEXT
   ├─ model: TEXT
   ├─ monitor_model: TEXT
   ├─ status: TEXT (running → completed/failed)
   ├─ num_questions, num_completed, num_failed: INT
   ├─ avg_score, total_cost_usd, total_duration_seconds: FLOAT
   ├─ started_at, completed_at: TIMESTAMP

2. forecasts  (1 row per question forecast)
   ├─ forecast_id: UUID (PRIMARY KEY)
   ├─ question_id: UUID (reference to questions table, optional)
   ├─ question_task_id: TEXT (original JSONL question_id)
   ├─ benchmark_run_id: UUID (FOREIGN KEY → benchmark_runs.run_id)
   ├─ prediction: JSONB
   ├─ prediction_type: TEXT (binary, distribution, unknown)
   ├─ score: FLOAT (NULL until question resolves)
   ├─ model: TEXT
   ├─ duration_seconds, total_tokens, cost_usd: NUMERIC
   ├─ status: TEXT

3. forecast_sessions  (1 row per agent conversation)
   ├─ session_id: TEXT (PRIMARY KEY)
   ├─ forecast_id: UUID (FOREIGN KEY → forecasts.forecast_id)
   ├─ question_id: UUID
   ├─ benchmark_run_id: UUID (FOREIGN KEY → benchmark_runs.run_id)
   ├─ main_conversation_jsonl: TEXT (full agent conversation)
   ├─ subagent_jsonls: JSONB (research, analysis, critique, forecast)
   ├─ num_iterations, num_monitor_critiques: INT
   ├─ model, monitor_model: TEXT

4. monitor_critiques  (1 row per monitor iteration)
   ├─ critique_id: UUID (PRIMARY KEY)
   ├─ session_id: TEXT (FOREIGN KEY → forecast_sessions.session_id)
   ├─ forecast_id: UUID (FOREIGN KEY → forecasts.forecast_id)
   ├─ iteration: INT (critique iteration number, UNIQUE with session_id)
   ├─ critique_text: TEXT
   ├─ proposed_forecast: JSONB
   ├─ action: TEXT (e.g., "accept", "revise")
   ├─ model: TEXT
   ├─ duration_ms, input_tokens, output_tokens: INT

5. questions  (optional - not actively used in current flow)
   ├─ question_id: TEXT (PRIMARY KEY)
   ├─ task: TEXT
   ├─ question_text: TEXT
   ├─ question_type: TEXT
   ├─ lower_bound, upper_bound: FLOAT (numeric only)
   ├─ options: TEXT[] (categorical only)
   ├─ resolution: FLOAT
   ├─ metadata: JSONB
```

---

## Detailed Control Flow

### 1. Entry Point: benchmark_runner.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/benchmark_runner.py`

**Main function**: `async def main()`

**Flow**:
1. Parse CLI arguments
   - benchmark_path (JSONL file)
   - --model (forecaster model, default "sonnet")
   - --monitor (monitor model, default "opus")
   - --limit (num questions to evaluate)
   - --max-turns, --max-monitor-iterations (agent constraints)
   - --parallel, --max-parallel (parallel execution)

2. Create output directory: `scores/{platform}/{timestamp}_agent-{model}_monitor-{monitor}`

3. Load benchmark (calls `load_benchmark()`)

4. Get git commit hash

5. **Log start**: Call `log_benchmark_start()` → Insert into benchmark_runs with status='running'

6. Run evaluation (calls `run_evaluation()`)

7. Compute scores using embedded resolutions

8. **Log end**: Call `log_benchmark_end()` → Update benchmark_runs with results, status='completed'

9. Generate outputs (README, JSON, graphs)

**Key responsibilities**:
- Orchestration and flow control
- CLI interface
- Output directory management
- Score computation (post-evaluation)
- Report/graph generation

---

### 2. Load Benchmark: loader.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/backtesting/loader.py`

**Main function**: `load_benchmark(jsonl_path, limit, validate)`

**Flow**:
1. Open JSONL file
2. For each line (up to limit):
   - Parse JSON
   - Validate with Pydantic (BenchmarkTask model)
   - Convert to Question object (BinaryQuestion, NumericQuestion, or MultipleChoiceQuestion)
   - Embed resolution in question.api_json for scoring compatibility
   - Append to questions list
3. Return list of Question objects

**Key outputs**:
- List of `MetaculusQuestion` objects (from forecasting_tools library)
- Each question has `api_json` with original question_id and resolution

**Note**: NO API calls during loading - everything is self-contained in JSONL

---

### 3. Log Benchmark Start: benchmark_logger.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/db/benchmark_logger.py`

**Function**: `async log_benchmark_start(...)`

**Flow**:
1. Extract git commit hash (if not provided)
2. Call `create_benchmark_run()` from evaluation.py
3. Store returned run_id globally for reference
4. Return run_id

**Function**: `create_benchmark_run()` (in evaluation.py)

**Flow**:
1. Generate UUID for run_id
2. INSERT into benchmark_runs table:
   - run_id, benchmark_file, commit_hash
   - model, monitor_model, max_turns, monitor_max_iterations, question_limit
   - cli_command, config_json
   - status = 'running'
3. Return run_id

---

### 4. Run Evaluation: evaluator.py + orchestrator.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/backtesting/evaluator.py`

**Main function**: `async run_evaluation(questions, model, monitor_model, platform, ...)`

**Flow**:
1. Create ForecasterAgent (from orchestrator.py)
2. For each question (sequential or parallel with semaphore):
   - Call `evaluate_question()`
3. Aggregate results into EvaluationResults
4. Compute stats
5. Return EvaluationResults

**Function**: `evaluate_question(question, question_id, agent, ...)`

**Flow**:
1. Call `agent.run(question)` → orchestrator runs the forecasting agent
2. Extract results from agent output
3. If benchmark_run_id provided: call `_log_forecast_to_db()`
4. Return QuestionResult

**Function**: `_log_forecast_to_db()` (inside evaluator.py)

**Flow**:
1. Extract question_task_id from question.api_json
2. Build prediction dict from agent result
3. Call `save_forecast()` from evaluation.py
   - Returns forecast_id
4. Call `save_forecast_session()` from evaluation.py
   - Stores agent conversation JSONL
   - Links to forecast_id and benchmark_run_id

**Orchestrator Integration**: `/Users/ram/Github/sound-reasoning-monitor/src/agents/orchestrator.py`

**Class**: `ForecasterAgent(model, monitor_model, ...)`

**Workflow**:
1. Creates session_id (unique identifier)
2. Initializes conversation
3. Runs 4 subagents:
   - research_agent: Web search + context gathering
   - analyst_agent: Ground truth data + base rates
   - disconfirming_evidence_agent: Devil's advocate
   - forecast_agent: Synthesize all into forecast
4. Monitors reasoning with monitor_model (iterative critique)
   - For each monitor iteration, save_monitor_critique() is called
5. Returns ForecastResult with:
   - probability (for binary)
   - percentiles (for numeric)
   - options (for categorical)

---

### 5. Save Forecast: evaluation.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/db/evaluation.py`

**Function**: `async save_forecast(...)`

**Flow**:
1. Generate UUID for forecast_id
2. INSERT into forecasts table:
   - forecast_id, question_id, question_task_id
   - benchmark_run_id
   - prediction (JSONB), prediction_type
   - model, commit_hash
   - duration_seconds, total_tokens, cost_usd
   - status = 'completed'
3. Return forecast_id

**Note**: score field is NULL until question resolves

---

### 6. Save Forecast Session: evaluation.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/db/evaluation.py`

**Function**: `async save_forecast_session(...)`

**Flow**:
1. INSERT into forecast_sessions table (or UPDATE on conflict):
   - session_id (PRIMARY KEY - unique per agent run)
   - forecast_id (FOREIGN KEY)
   - question_id
   - benchmark_run_id
   - main_conversation_jsonl (full agent conversation as JSONL)
   - subagent_jsonls (research, analysis, critique, forecast conversations)
   - num_iterations
   - num_monitor_critiques
   - final_prediction
   - model, monitor_model

**Note**: Uses ON CONFLICT DO UPDATE to support upserting

---

### 7. Save Monitor Critique: evaluation.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/db/evaluation.py`

**Function**: `async save_monitor_critique(...)`

**Flow**:
1. Generate UUID for critique_id
2. INSERT into monitor_critiques table:
   - critique_id, session_id, forecast_id, iteration
   - critique_text (the monitor's feedback)
   - proposed_forecast (revised forecast if suggested)
   - action (e.g., "accept", "revise")
   - model (monitor model used)
   - duration_ms, input_tokens, output_tokens

**Called**: From within orchestrator.py during monitor iterations

**Iteration flow**:
- Monitor iteration 1: save_monitor_critique(iteration=1, ...)
- Monitor iteration 2: save_monitor_critique(iteration=2, ...)
- ... up to max_monitor_iterations

---

### 8. Log Benchmark End: benchmark_logger.py

**File**: `/Users/ram/Github/sound-reasoning-monitor/src/db/benchmark_logger.py`

**Function**: `async log_benchmark_end(...)`

**Flow**:
1. Call `update_benchmark_run()` from evaluation.py
2. Sets status = 'completed' + completed_at = NOW()

**Function**: `update_benchmark_run()` (in evaluation.py)

**Flow**:
1. UPDATE benchmark_runs table WHERE run_id = ?
   - status, num_questions, num_completed, num_failed
   - avg_score, total_cost_usd, total_duration_seconds
   - output_dir
   - completed_at = NOW()

---

## Code Responsibility Matrix

### Table: benchmark_runs
| Operation | Function | File | Called from |
|-----------|----------|------|-------------|
| INSERT | create_benchmark_run() | evaluation.py | log_benchmark_start() |
| UPDATE | update_benchmark_run() | evaluation.py | log_benchmark_end() |
| READ | get_benchmark_run() | evaluation.py | (Query tool) |

### Table: forecasts
| Operation | Function | File | Called from |
|-----------|----------|------|-------------|
| INSERT | save_forecast() | evaluation.py | _log_forecast_to_db() |
| READ | (none) | - | (Query tool) |

### Table: forecast_sessions
| Operation | Function | File | Called from |
|-----------|----------|------|-------------|
| INSERT/UPDATE | save_forecast_session() | evaluation.py | _log_forecast_to_db() |
| READ | (none) | - | (Query tool) |

### Table: monitor_critiques
| Operation | Function | File | Called from |
|-----------|----------|------|-------------|
| INSERT | save_monitor_call() | neon.py | reasoning_monitor.py (critique_trajectory function) |
| READ | (none) | - | (Query tool) |

---

## Key Data Structures

### BenchmarkTask (Pydantic model)
**File**: `src/backtesting/models.py`

```python
class BenchmarkTask(BaseModel):
    question_id: str          # e.g., "metaculus_50001"
    task: str                 # e.g., "minibench"
    question_type: str        # "binary", "numeric", "categorical"
    question_text: str
    resolution: Optional[float]
    lower_bound: Optional[float]
    upper_bound: Optional[float]
    options: Optional[List[str]]
    start_time: Optional[str]
    metadata: Optional[Dict]
```

### QuestionResult (dataclass)
**File**: `src/backtesting/models.py`

```python
@dataclass
class QuestionResult:
    question_id: str
    platform: str
    question_type: str
    bot_prediction: Union[float, Dict]
    bot_score: float
    resolution: Optional[Union[float, bool, str]]
    iteration_count: int
    agent_input_tokens, agent_output_tokens: int
    monitor_input_tokens, monitor_output_tokens: int
    # ... more fields
```

### EvaluationResults (dataclass)
**File**: `src/backtesting/models.py`

```python
@dataclass
class EvaluationResults:
    platform: str
    model: str
    monitor_model: Optional[str]
    results: List[QuestionResult]
    total_time_seconds: float
    avg_bot_score: float
    total_cost_usd: float
    # ... aggregate stats
```

---

## Error Handling & Graceful Degradation

### Database Errors
- All DB operations wrapped in try-except
- Print warning but continue execution
- Prevents benchmark failures if DB unavailable
- Example: `try: await log_benchmark_start()` fails → prints warning, continues

### Agent Errors
- If agent.run() fails: return QuestionResult with error flag
- Error included in evaluation results
- Benchmark continues with remaining questions

### Scoring Errors
- If resolution not found: print warning, skip scoring
- Missing baseline data: skip baseline comparison

---

## Execution Modes

### Sequential (default)
```python
for idx, q in enumerate(questions):
    result = await evaluate_question(q, ...)
    results_list.append(result)
```

### Parallel (--parallel flag)
```python
semaphore = asyncio.Semaphore(max_parallel)
tasks = [evaluate_with_semaphore(i, q) for i, q in enumerate(questions)]
results = await asyncio.gather(*tasks)
```

---

## Data Flow Example: Single Binary Question

### JSONL Input
```json
{
  "question_id": "metaculus_50001",
  "task": "minibench",
  "question_type": "binary",
  "question_text": "Will the S&P 500 close above 5000 on 2025-12-31?",
  "resolution": 1.0,
  "start_time": "2025-11-15T00:00:00Z",
  "metadata": {"url": "https://example.com"}
}
```

### Processing Steps

1. **load_benchmark()** [loader.py]
   - Parse JSON
   - Validate with BenchmarkTask
   - Create BinaryQuestion object with api_json containing resolution

2. **log_benchmark_start()** [benchmark_logger.py]
   - INSERT benchmark_runs(run_id='abc-123', benchmark_file='minibench.jsonl', model='sonnet', status='running')

3. **run_evaluation()** [evaluator.py]
   - Create ForecasterAgent(model='sonnet', monitor_model='opus')
   - For q0:
     - Call agent.run(question)
     - Agent performs research, analysis, critique, forecasting
     - Within orchestrator:
       - Save monitor_critique(iteration=1, ...) if monitoring enabled
       - Save monitor_critique(iteration=2, ...) if multiple iterations

4. **_log_forecast_to_db()** [evaluator.py]
   - Call save_forecast()
     - INSERT forecasts(forecast_id='xyz-789', question_task_id='metaculus_50001', prediction={'probability': 0.72}, benchmark_run_id='abc-123', model='sonnet')
   - Call save_forecast_session()
     - INSERT forecast_sessions(session_id='sess-123', forecast_id='xyz-789', main_conversation_jsonl='[...]', num_iterations=2, num_monitor_critiques=2, benchmark_run_id='abc-123')

5. **compute_scores()** [benchmark_runner.py]
   - Use embedded resolution (1.0) from question.api_json
   - Compute bot_score = binary_baseline_score(0.72, true) → 0.2116

6. **log_benchmark_end()** [benchmark_logger.py]
   - UPDATE benchmark_runs SET status='completed', num_questions=1, num_completed=1, avg_score=0.2116, completed_at=NOW() WHERE run_id='abc-123'

### Final Database State

**benchmark_runs**:
| run_id | status | model | num_questions | avg_score | completed_at |
|--------|--------|-------|---------------|-----------|--------------|
| abc-123 | completed | sonnet | 1 | 0.2116 | 2025-12-15 10:30:45 |

**forecasts**:
| forecast_id | question_task_id | benchmark_run_id | prediction | score |
|-------------|------------------|------------------|-----------|-------|
| xyz-789 | metaculus_50001 | abc-123 | {"probability": 0.72} | NULL |

**forecast_sessions**:
| session_id | forecast_id | benchmark_run_id | num_iterations | num_monitor_critiques |
|------------|-------------|------------------|----------------|----------------------|
| sess-123 | xyz-789 | abc-123 | 2 | 2 |

**monitor_critiques**:
| critique_id | session_id | iteration | action |
|-------------|------------|-----------|--------|
| crit-1 | sess-123 | 1 | accept |
| crit-2 | sess-123 | 2 | accept |

---

## Summary: Control Flow by File

| File | Primary Responsibility | Key Functions |
|------|------------------------|---|
| benchmark_runner.py | Entry point, orchestration, scoring, output | main(), compute_scores() |
| loader.py | Load JSONL and create Question objects | load_benchmark(), _create_single_question() |
| evaluator.py | Run evaluation loop, log to DB | run_evaluation(), evaluate_question(), _log_forecast_to_db() |
| orchestrator.py | Agent execution with subagents + monitor | ForecasterAgent.run(), monitor loop |
| evaluation.py | Database CRUD operations | create_benchmark_run(), save_forecast(), save_forecast_session(), save_monitor_critique(), update_benchmark_run() |
| benchmark_logger.py | Wrapper for DB logging with error handling | log_benchmark_start(), log_benchmark_end() |
| schema.py | Database table definitions | get_create_*_table_sql() functions |

---

## Critical Data Dependencies

```
1. run_id (generated in create_benchmark_run)
   ↓ (passed to all subsequent DB calls)
   ├─→ stored in benchmark_runs
   ├─→ stored in forecasts.benchmark_run_id
   ├─→ stored in forecast_sessions.benchmark_run_id
   └─→ used to UPDATE benchmark_runs at end

2. question_task_id (from JSONL question_id)
   ↓ (embedded in question during load)
   ├─→ extracted in _log_forecast_to_db()
   └─→ stored in forecasts.question_task_id

3. session_id (generated in orchestrator)
   ↓ (unique per agent conversation)
   ├─→ stored in forecast_sessions
   └─→ stored in monitor_critiques.session_id

4. forecast_id (generated in save_forecast)
   ↓ (links prediction to session and critiques)
   ├─→ stored in forecasts
   ├─→ stored in forecast_sessions.forecast_id
   └─→ stored in monitor_critiques.forecast_id
```

---

## Key Observations

1. **Immutable by design**: All DB operations are INSERT-only (except benchmark_runs status update at end)
2. **Lineage is clear**: run_id ties everything together
3. **Error resilience**: DB failures don't crash benchmark - just log warnings
4. **Session-based tracking**: Each agent conversation gets unique session_id for full replay
5. **Monitor is optional but logged**: Monitor critiques tracked separately for analysis
6. **Score computed post-evaluation**: Embedded resolutions allow offline scoring
7. **Parallel execution safe**: Each question gets independent agent, threaded via asyncio.Semaphore
