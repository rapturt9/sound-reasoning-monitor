# Database Ground Truth Report
## Sound Reasoning Monitor - PostgreSQL Database

**Last Updated**: 2025-12-16
**Database**: neondb (Neon PostgreSQL)
**Total Tables**: 9 (6 dev, 3 prod)
**Total Records**: ~550 rows across active tables

---

## 1. SYSTEM ARCHITECTURE

### Data Flow Architecture

```
User Request
    |
    v
BENCHMARK_RUNS_DEV
    |
    +---> QUESTIONS_DEV (30 questions)
    |         |
    |         v
    |     FORECASTS_DEV (4 forecasts)
    |         |
    |         v
    |     FORECAST_SESSIONS_DEV (1 session)
    |         |
    |         +---> MONITOR_CRITIQUES_DEV (1 critique)
    |         |
    |         v
    |     SESSION_CHECKPOINTS_DEV (0 rows)
    |
    +---> MONITOR_CALLS_DEV (57 dev calls)

MONITOR_CALLS (435 prod calls) - Active production traces
```

### Table Relationships (Logical, no FK constraints)

```
BENCHMARK_RUNS_DEV (Primary Orchestrator)
├── run_id (uuid, PK)
├── benchmark_file
├── model
├── monitor_model
├── status (running, completed)
├── started_at / completed_at
│
└─────> Manages
        ├─ FORECASTS_DEV
        │  └─ question_id → QUESTIONS_DEV
        │
        ├─ FORECAST_SESSIONS_DEV
        │  ├─ forecast_id → FORECASTS_DEV
        │  └─ question_id → QUESTIONS_DEV
        │
        └─ QUESTIONS_DEV (via source_file matching)

FORECAST_SESSIONS_DEV
├─ session_id (text, PK)
│
└─────> Links to
        ├─ MONITOR_CRITIQUES_DEV (session_id → session_id)
        └─ SESSION_CHECKPOINTS_DEV (session_id → session_id)

MONITOR_CALLS & MONITOR_CALLS_DEV (Independent)
├─ Parallel logging of all monitor/critique operations
└─ question_id loosely references QUESTIONS_DEV
```

---

## 2. TABLE SPECIFICATIONS

### 2.1 BENCHMARK_RUNS_DEV

**Purpose**: Master record for each benchmark run
**Row Count**: 11 total (10 completed, 1 running)
**Key Indexes**: file, commit, model, status, started_at

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| run_id | uuid | NO | gen_random_uuid() | Primary key |
| benchmark_file | text | NO | - | Path to test file (e.g., benchmarks/kalshi/results) |
| commit_hash | text | YES | - | Git commit when run executed |
| model | text | NO | - | Forecaster model (haiku, sonnet, opus) |
| monitor_model | text | YES | - | Critique model |
| max_turns | integer | YES | - | Max conversation iterations |
| monitor_max_iterations | integer | YES | - | Max critique iterations |
| question_limit | integer | YES | - | Limit questions per run |
| cli_command | text | YES | - | Command line invocation |
| config_json | jsonb | YES | - | Configuration as JSON |
| num_questions | integer | YES | - | Total questions processed |
| num_completed | integer | YES | - | Successfully forecasted |
| num_failed | integer | YES | - | Failed forecasts |
| avg_score | double | YES | - | Mean forecast accuracy |
| total_cost_usd | double | YES | - | Total API costs |
| total_duration_seconds | double | YES | - | Wall clock time |
| status | text | YES | 'running' | State of run |
| error_message | text | YES | - | Error details if failed |
| output_dir | text | YES | - | Results directory path |
| started_at | timestamp | YES | now() | Start time (UTC) |
| completed_at | timestamp | YES | - | Completion time (UTC) |

**Sample Data**:
```
run_id: 3ae425ca-a379-44c7-8aab...
  benchmark_file: test.jsonl
  model: haiku
  monitor_model: sonnet
  max_turns: 5
  num_questions: 1
  num_completed: 1
  avg_score: 72.5
  total_cost_usd: 0.02
  status: completed
  started_at: 2025-12-15 20:57:42 UTC
  completed_at: 2025-12-16 04:57:44 UTC
```

---

### 2.2 FORECAST_SESSIONS_DEV

**Purpose**: Represents one forecasting session for one question
**Row Count**: 1
**Unique Constraint**: Implicit on session_id

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| session_id | text | NO | - | Unique session identifier |
| forecast_id | uuid | YES | - | FK to FORECASTS_DEV |
| question_id | uuid | YES | - | FK to QUESTIONS_DEV |
| benchmark_run_id | uuid | YES | - | FK to BENCHMARK_RUNS_DEV |
| main_conversation_jsonl | text | NO | - | Full conversation history |
| subagent_jsonls | jsonb | YES | - | Subagent interaction logs |
| num_iterations | integer | YES | - | Conversation turns |
| num_monitor_critiques | integer | YES | - | Critique iterations |
| final_prediction | jsonb | YES | - | Final forecast output |
| model | text | YES | - | Forecaster model |
| monitor_model | text | YES | - | Monitor model |
| created_at | timestamp | YES | now() | Session start |

**Sample Data**:
```
session_id: test-session-123
  forecast_id: 8bf31646-77f7-44b9-b...
  question_id: 0fe8db52-60f5-4876-8...
  benchmark_run_id: 3ae425ca-a379-44c7-8...
  main_conversation_jsonl: [{"role":"user","content":"..."}]
  num_iterations: 3
  num_monitor_critiques: 2
  model: haiku
  monitor_model: sonnet
  created_at: 2025-12-15 20:57:43 UTC
```

---

### 2.3 FORECASTS_DEV

**Purpose**: Individual forecast predictions
**Row Count**: 3
**Key Indexes**: question, run, task_id, created, score

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| forecast_id | uuid | NO | gen_random_uuid() | Primary key |
| question_id | uuid | NO | - | FK to QUESTIONS_DEV |
| question_task_id | text | YES | - | External identifier |
| benchmark_run_id | uuid | YES | - | FK to BENCHMARK_RUNS_DEV |
| prediction | jsonb | NO | - | The forecast (e.g., {"probability": 0.65}) |
| prediction_type | text | NO | - | 'binary', 'numeric', etc. |
| score | double | YES | - | Forecast accuracy score |
| scoring_method | text | YES | - | How score was computed |
| model | text | NO | - | Model that made forecast |
| commit_hash | text | YES | - | Git commit |
| duration_seconds | double | YES | - | Inference time |
| total_tokens | integer | YES | - | Tokens used |
| cost_usd | double | YES | - | API cost |
| status | text | YES | 'completed' | Forecast state |
| error_message | text | YES | - | Error details |
| created_at | timestamp | YES | now() | Creation time |

**Sample Data**:
```
forecast_id: 8bf31646-77f7-44b9-b...
  question_id: 0fe8db52-60f5-4876-8...
  question_task_id: kalshi_spy_june2025
  benchmark_run_id: 3ae425ca-a379-44c7-8...
  prediction: {"probability": 0.65}
  prediction_type: binary
  score: 72.5
  model: haiku
  duration_seconds: 12.3
  cost_usd: 0.02
  status: completed
```

---

### 2.4 MONITOR_CALLS & MONITOR_CALLS_DEV

**Purpose**: Record all monitor/critique model invocations
**Row Counts**: Production: 435 | Development: 57
**Key Indexes**: question_id, created_at

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| id | integer | NO | auto-increment | Primary key |
| created_at | timestamp | YES | now() | Call timestamp |
| question_id | integer | YES | - | External question ID |
| question_text | text | YES | - | Question being critiqued |
| model | text | NO | - | Monitor model used |
| system_message | text | YES | - | System prompt |
| user_message | text | YES | - | User input |
| output_critique | text | YES | - | Model's critique |
| forecaster_agent_tools | jsonb | YES | - | Tools available |
| langsmith_run_id | text | YES | - | Tracing ID |
| langsmith_url | text | YES | - | Tracing link |
| iteration_number | integer | YES | - | Iteration count |
| proposed_forecast | jsonb | YES | - | Suggested forecast |
| duration_ms | integer | YES | - | Inference time |
| input_tokens | integer | YES | - | Input token count |
| output_tokens | integer | YES | - | Output token count |

**Sample Data (MONITOR_CALLS)**:
```
id: 1
  question_id: 40448
  model: openrouter/openai/gpt-4o
  duration_ms: 35670
  input_tokens: 6071
  output_tokens: 1295
  iteration_number: 1
  proposed_forecast: {"confidence": "high", ...}

Top Models in Production:
- claude-sonnet-4-5-20250929: 165 calls
- claude-opus-4-5-20251101: 114 calls
- openrouter/openai/gpt-oss-120b: 108 calls
```

---

### 2.5 MONITOR_CRITIQUES_DEV

**Purpose**: Formal critique records from monitor sessions
**Row Count**: 1
**Unique Constraint**: UNIQUE(session_id, iteration)

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| critique_id | uuid | NO | gen_random_uuid() | Primary key |
| session_id | text | NO | - | FK to FORECAST_SESSIONS_DEV |
| forecast_id | uuid | YES | - | FK to FORECASTS_DEV |
| iteration | integer | NO | - | Iteration number |
| critique_text | text | NO | - | The critique |
| proposed_forecast | jsonb | YES | - | Suggested revision |
| action | text | YES | - | Action taken (revise, accept) |
| model | text | NO | - | Monitor model |
| duration_ms | integer | YES | - | Inference time |
| input_tokens | integer | YES | - | Input tokens |
| output_tokens | integer | YES | - | Output tokens |
| created_at | timestamp | YES | now() | Creation time |

**Sample Data**:
```
critique_id: cbb47a3e-bd10-4898-a...
  session_id: test-session-123
  forecast_id: 8bf31646-77f7-44b9-b...
  iteration: 1
  critique_text: "Consider adjusting probability..."
  proposed_forecast: {"probability": 0.6}
  action: revise
  model: sonnet
  duration_ms: 2500
```

---

### 2.6 QUESTIONS_DEV

**Purpose**: Question definitions from benchmark sources
**Row Count**: 30
**Key Indexes**: task_id (UNIQUE), source_file, platform, type

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| question_id | uuid | NO | gen_random_uuid() | Primary key |
| task_id | text | NO | - | External identifier (UNIQUE) |
| source_file | text | NO | - | File path (e.g., benchmarks/kalshi/results) |
| source_platform | text | YES | - | 'kalshi', 'metaculus', 'news_casting' |
| question_text | text | NO | - | Full question |
| question_type | text | NO | - | 'binary', 'numeric', 'categorical' |
| lower_bound | double | YES | - | Lower bound (numeric) |
| upper_bound | double | YES | - | Upper bound (numeric) |
| open_lower_bound | boolean | YES | false | Open interval |
| open_upper_bound | boolean | YES | false | Open interval |
| options | jsonb | YES | - | Multiple choice options |
| resolution | double | YES | - | Actual outcome |
| metadata | jsonb | YES | {} | Context data |
| published_time | timestamp | YES | - | Publication date |
| close_time | timestamp | YES | - | Resolution date |
| source_url | text | YES | - | Source link |
| created_at | timestamp | YES | now() | Creation time |

**Sample Data**:
```
Source Distribution:
- kalshi: 10 binary questions (all resolved)
- metaculus: 10 questions (4 binary, 2 categorical, 4 numeric) (all resolved)
- news_casting: 10 questions (7 binary, 3 numeric) (2 pending)

Example:
task_id: kalshi_spy_june2025
  question_text: "SPY ETF Price Forecast"
  question_type: binary
  source_platform: kalshi
  resolution: 1.0 (YES)
  close_time: 2025-06-30 20:00:00 UTC
  metadata: {"threshold": 550.0}
```

---

### 2.7 SESSION_CHECKPOINTS & SESSION_CHECKPOINTS_DEV

**Purpose**: Snapshots of session state at each iteration
**Row Counts**: Both empty (0 rows)
**Unique Constraint**: UNIQUE(session_id, iteration)

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| id | integer | NO | auto-increment | Primary key |
| created_at | timestamp | YES | now() | Creation time |
| session_id | text | NO | - | FK to FORECAST_SESSIONS |
| iteration | integer | NO | - | Iteration number |
| timestamp | timestamp | NO | - | Checkpoint timestamp |
| question_id | integer | NO | - | External question ID |
| forecast | jsonb | NO | - | Forecast at this iteration |
| main_conversation_jsonl | text | NO | - | Conversation so far |
| subagent_jsonls | jsonb | NO | - | Subagent calls |

**Status**: Currently unused (0 rows across both tables)

---

## 3. DATA STATISTICS

### Benchmark Runs
```
Total Runs: 11
Status Distribution:
  - completed: 10 runs (Average duration: 8 hours)
  - running: 1 run

Model Usage:
  - haiku: 11 runs (Average score: 7.30)

Cost:
  - Total: $0.02 (very low usage)
  - Average: $0.002 per run

Timeline:
  - 2025-12-16: 10 runs
  - 2025-12-15: 2 runs
```

### Forecasts
```
Total: 4 forecasts
All Type: binary
Average Score: 72.5
Model: haiku (100%)
Cost: $0.02 total

Status: All completed
```

### Questions
```
Total: 30 questions
By Source:
  - kalshi: 10 (all binary, all resolved)
  - metaculus: 10 (4 binary, 2 categorical, 4 numeric, all resolved)
  - news_casting: 10 (7 binary, 3 numeric, 8 resolved, 2 pending)

By Type:
  - binary: 21 questions
  - numeric: 7 questions
  - categorical: 2 questions

Resolution Status:
  - Resolved: 28 questions
  - Pending: 2 questions (news_casting_001, news_casting_004)
```

### Monitor Calls
```
Production: 435 calls
  Top Model: claude-sonnet-4-5-20250929 (165 calls, avg 17.5s)

Development: 57 calls
  Model: claude-opus-4-5 (main)

Total distinct models monitored: 5
```

---

## 4. DATA SCHEMA INSIGHTS

### What Works Well
1. **UUIDs for cross-cutting IDs** - All core entities use UUID primary keys for uniqueness
2. **Flexible JSONB Storage** - Configuration and predictions stored as JSON for flexibility
3. **Comprehensive Indexing** - All major query paths have indexes
4. **Timestamp Tracking** - All tables track creation/modification times with UTC
5. **Cost & Performance Tracking** - Token counts and costs recorded for API operations

### What Could Improve
1. **No Foreign Key Constraints** - Logical relationships exist but not enforced
2. **Empty Checkpoint Tables** - SESSION_CHECKPOINTS tables never populated
3. **Production/Dev Split** - Tables duplicated with "_dev" suffix instead of filtering by environment
4. **Loose Monitor Coupling** - MONITOR_CALLS references questions by integer ID, not UUID

### Key Design Patterns
1. **Parallel Session/Forecast Model** - Each session can produce one forecast
2. **Critique/Monitor Pattern** - Monitor critiques are stored separately from sessions
3. **Conversation Serialization** - Full conversations stored as JSONL strings (not normalized)
4. **Metadata Flexibility** - Additional context stored in metadata JSONB fields

---

## 5. ACTUAL DATA IN DATABASE

### Questions by Platform
```
Kalshi (10 questions - all resolved):
  - kalshi_spy_june2025 (threshold: 550.0)
  - kalshi_qqq_july2025 (threshold: 480.0)
  - kalshi_nvda_aug2025 (threshold: 140.0)
  [7 more...]

Metaculus (10 questions - all resolved):
  - metaculus_50001 (binary)
  - metaculus_50002 (numeric)
  [8 more...]

News Casting (10 questions - 8 resolved, 2 pending):
  - news_casting_001 through news_casting_010
  - Mostly binary with some numeric forecasts
```

### Active Models
```
Forecaster Models:
  - haiku (primary, 4 forecasts)

Monitor Models (Production):
  - claude-sonnet-4-5-20250929 (165 calls)
  - claude-opus-4-5-20251101 (114 calls)
  - openrouter/openai/gpt-oss-120b (108 calls)
  - openrouter/anthropic/claude-opus-4.5 (31 calls)
  - claude-opus-4-5 (17 calls)
```

---

## 6. QUERY PATTERNS

### Common Queries
```sql
-- Get all forecasts for a run
SELECT * FROM forecasts_dev
WHERE benchmark_run_id = ?;

-- Get session history for a question
SELECT * FROM forecast_sessions_dev
WHERE question_id = ?;

-- Get all critiques for a session
SELECT * FROM monitor_critiques_dev
WHERE session_id = ?;

-- Get monitor calls for a question
SELECT * FROM monitor_calls_dev
WHERE question_id = ?
ORDER BY iteration_number;

-- Get unresolved questions
SELECT * FROM questions_dev
WHERE resolution IS NULL;

-- Get benchmark run status
SELECT * FROM benchmark_runs_dev
WHERE status = 'running';
```

---

## 7. RECOMMENDATIONS

### Immediate Actions
1. Add explicit foreign key constraints to enforce data integrity
2. Populate SESSION_CHECKPOINTS tables if checkpoint functionality is needed
3. Consider consolidating production/dev tables into one with environment field

### For Better Insights
1. Add views for common query patterns
2. Consider denormalizing some JSONB data for easier analysis
3. Add audit trail for forecast changes

### For Production Readiness
1. Document the schema with comments in PostgreSQL
2. Set up automated backups
3. Add monitoring for slow queries
4. Consider partitioning MONITOR_CALLS by date (435+ rows growing)
