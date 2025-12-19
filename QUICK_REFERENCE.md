# Forecasting Benchmark System - Quick Reference

## One-Line Summary
CLI tool that evaluates LLM forecasting models on benchmark questions, tracks predictions in database, monitors reasoning with critique iterations, and scores against ground truth.

---

## Data Flow (One Sentence Per Step)

1. **Load** - Read JSONL benchmark file and create Question objects with embedded resolutions
2. **Log Start** - Insert into benchmark_runs with status='running', receive run_id
3. **Evaluate** - For each question, run agent (with monitor iterations), save predictions
4. **Log Forecasts** - Insert into forecasts, forecast_sessions, and monitor_critiques
5. **Score** - Use embedded resolutions to compute bot_score for each prediction
6. **Log End** - Update benchmark_runs with results and status='completed'
7. **Output** - Generate README, JSON results, and graphs

---

## Key Database Tables

### benchmark_runs
- **When**: Created at START, updated at END
- **Function**: Tracks benchmark execution metadata
- **Key Fields**: run_id (PK), status, model, avg_score, total_cost_usd, completed_at

### forecasts
- **When**: Created per question
- **Function**: Stores final prediction and score
- **Key Fields**: forecast_id (PK), question_task_id, prediction, score (NULL until resolved), benchmark_run_id (FK)

### forecast_sessions
- **When**: Created per question (upserted via ON CONFLICT)
- **Function**: Stores full agent conversation trajectory (JSONL) for replay
- **Key Fields**: session_id (PK), forecast_id (FK), main_conversation_jsonl, num_iterations, num_monitor_critiques

### monitor_critiques
- **When**: Created per monitor iteration (N per question)
- **Function**: Tracks monitor feedback and reasoning refinement
- **Key Fields**: critique_id (PK), session_id (FK), iteration (UNIQUE with session_id), action

---

## File Responsibilities (TL;DR)

| File | Role | Key Function |
|------|------|---|
| **benchmark_runner.py** | Entry point | `main()` - CLI orchestration |
| **loader.py** | Data loading | `load_benchmark()` - JSONL → Question objects |
| **evaluator.py** | Evaluation loop | `run_evaluation()`, `_log_forecast_to_db()` |
| **orchestrator.py** | Agent execution | `ForecasterAgent.run()` with monitor loop |
| **evaluation.py** | Database | `create_benchmark_run()`, `save_forecast()`, `save_monitor_critique()` |
| **benchmark_logger.py** | DB wrapper | `log_benchmark_start()`, `log_benchmark_end()` (with error handling) |
| **schema.py** | Schema | `get_create_*_table_sql()` - table definitions |
| **models.py** | Data models | `BenchmarkTask`, `QuestionResult`, `EvaluationResults` |

---

## Data IDs & Flow

```
run_id (START)
  ↓
  ├─→ benchmark_runs.run_id
  ├─→ forecasts.benchmark_run_id
  ├─→ forecast_sessions.benchmark_run_id
  └─→ passed to UPDATE at END

session_id (PER AGENT)
  ↓
  ├─→ forecast_sessions.session_id
  └─→ monitor_critiques.session_id

forecast_id (PER QUESTION)
  ↓
  ├─→ forecasts.forecast_id
  ├─→ forecast_sessions.forecast_id
  └─→ monitor_critiques.forecast_id

question_task_id (FROM JSONL)
  ↓
  ├─→ embedded in question.api_json
  └─→ stored in forecasts.question_task_id
```

---

## Typical Insertion Sequence (Example: 2 Questions, 2 Monitor Iterations Each)

```
PHASE 1: START
├─ INSERT benchmark_runs (run_id='abc-123', status='running')
│  Returns: run_id='abc-123'

PHASE 2: QUESTION 1
├─ Create session_id='sess-1'
├─ Agent runs with monitor:
│  ├─ INSERT monitor_critiques (session_id='sess-1', iteration=1)
│  └─ INSERT monitor_critiques (session_id='sess-1', iteration=2)
├─ INSERT forecasts (forecast_id='f1', benchmark_run_id='abc-123')
└─ INSERT forecast_sessions (session_id='sess-1', forecast_id='f1', benchmark_run_id='abc-123')

PHASE 3: QUESTION 2
├─ Create session_id='sess-2'
├─ Agent runs with monitor:
│  ├─ INSERT monitor_critiques (session_id='sess-2', iteration=1)
│  └─ INSERT monitor_critiques (session_id='sess-2', iteration=2)
├─ INSERT forecasts (forecast_id='f2', benchmark_run_id='abc-123')
└─ INSERT forecast_sessions (session_id='sess-2', forecast_id='f2', benchmark_run_id='abc-123')

PHASE 4: END
└─ UPDATE benchmark_runs SET status='completed', num_questions=2, avg_score=0.45, completed_at=NOW()

TOTALS: 1 benchmark_runs INSERT + 1 UPDATE
        2 forecasts INSERTs
        2 forecast_sessions INSERTs
        4 monitor_critiques INSERTs
```

---

## CLI Command Walkthrough

```bash
python benchmark_runner.py benchmarks/metaculus/minibench.jsonl \
  --limit 5 \
  --model sonnet \
  --monitor opus \
  --max-turns 10 \
  --max-monitor-iterations 2 \
  --parallel --max-parallel 3 \
  --graph
```

| Argument | What Happens |
|----------|---|
| `benchmarks/metaculus/minibench.jsonl` | Load first N questions from JSONL |
| `--limit 5` | Only evaluate 5 questions (rest ignored) |
| `--model sonnet` | Use Sonnet for agent forecasting |
| `--monitor opus` | Use Opus for monitor critiques (iterative refinement) |
| `--max-turns 10` | Agent conversation max 10 turns |
| `--max-monitor-iterations 2` | Monitor gives max 2 rounds of critique |
| `--parallel --max-parallel 3` | Run questions in parallel (up to 3 concurrent) |
| `--graph` | Generate PNG graphs after evaluation |

---

## Error Handling Philosophy

**Graceful Degradation**: Database failures don't crash benchmark.

```python
try:
    await save_forecast(...)
except Exception as e:
    print(f"[DB] Warning: {e}")
    # Benchmark CONTINUES - not affected
```

If agent fails on a question: Return `QuestionResult(error=str(e))` and continue
If scoring fails: Log warning and skip scoring for that question
If DB unavailable: Log warning but benchmark completes (scores computed offline)

---

## Monitor Loop (Inside orchestrator.py)

```python
for iteration in range(1, max_monitor_iterations + 1):
    # Get monitor critique
    critique = await monitor_model.critique(
        current_forecast=forecast,
        conversation=conversation,
    )

    # Save iteration
    await save_monitor_critique(
        session_id=session_id,
        iteration=iteration,
        critique_text=critique.text,
        proposed_forecast=critique.forecast,
        action=critique.action,  # e.g., "accept" or "revise"
        model=monitor_model,
    )

    # Check convergence
    if critique.action == "accept":
        break  # No need for more iterations
```

---

## Scoring Process (benchmark_runner.py)

```python
# For each result:
resolution = question.api_json['question']['resolution']  # Embedded during load

if question_type == "binary":
    score = binary_baseline_score(prediction=0.72, resolved_yes=True)  # → 0.2116
elif question_type == "numeric":
    score = numeric_baseline_score(prediction={...}, actual=4.72, bounds=(3.77, 5.80))
elif question_type == "categorical":
    score = multiple_choice_baseline_score(prediction={...}, resolution="option_1")
```

Score is computed OFFLINE (not during evaluation) - enables reproducibility.

---

## Parallel Execution Safety

```python
# Each question gets its own agent instance
# Asyncio.Semaphore(max_parallel) limits concurrency
# DB writes go through connection pool (thread-safe)

results = await asyncio.gather(
    *[evaluate_with_semaphore(i, q) for i, q in enumerate(questions)]
)

# Result: multiple forecast/session/critique inserts in DB (all linked to same run_id)
```

---

## Output Files

After benchmark completes, outputs appear in: `scores/{platform}/{timestamp}_agent-{model}_monitor-{monitor}/`

```
├── results.json              # Full results dict (predictions, scores, metadata)
├── README.md                 # Summary report with statistics
├── aggregate_progression.png # Line chart: accuracy over questions
├── score_comparison.png      # Bar chart: bot vs baseline scores
└── evaluation.log            # Detailed logs from evaluation
```

---

## Database Connection

All DB operations go through: `src/db/neon.py::get_db_pool()`

- Returns connection pool from environment DB_URL
- Fails gracefully if DB unavailable
- Connection pool managed by asyncpg

---

## Key Design Principles

1. **Immutable Records**: All DB ops are INSERT-only (except benchmark_runs status update)
2. **Clear Lineage**: run_id ties everything together
3. **Offline Scoring**: Resolutions embedded in JSONL, scoring happens post-evaluation
4. **Session Tracking**: Each agent conversation gets unique session_id for replay
5. **Error Resilience**: DB failures don't crash benchmark
6. **Reproducibility**: Git commit hash, CLI command, and all inputs logged

---

## Common Debug Scenarios

### "Why is my forecast not in the database?"
- Check `benchmark_run_id` parameter was passed to run_evaluation()
- Check database is connected (look for [DB] warnings)
- Check `forecast_sessions` table - session_id links predict to conversation

### "How do I find a specific forecast?"
```sql
SELECT * FROM forecasts
WHERE question_task_id = 'metaculus_50001'
  AND benchmark_run_id = 'abc-123-def'
ORDER BY created_at DESC;
```

### "How many monitor critiques were given?"
```sql
SELECT iteration, critique_text, action
FROM monitor_critiques
WHERE session_id = 'sess-123'
ORDER BY iteration;
```

### "What's the full agent conversation?"
```sql
SELECT main_conversation_jsonl
FROM forecast_sessions
WHERE session_id = 'sess-123';
-- Each line is valid JSON: can pipe to | jq for pretty-printing
```

---

## Performance Considerations

- **Sequential**: Slower but predictable (useful for debugging)
- **Parallel (max_parallel=3)**: 3x faster, but 3x API cost
- **Monitor iterations**: Each iteration calls monitor_model (adds cost)
- **JSONL loading**: No API calls, very fast
- **Scoring**: Offline (post-evaluation), very fast

---

## Next Steps for Understanding

1. **Read**: CONTROL_FLOW_ANALYSIS.md (detailed breakdown)
2. **Read**: CONTROL_FLOW_DIAGRAM.txt (visual flow)
3. **Read**: src/agents/orchestrator.py (monitor loop implementation)
4. **Trace**: Try a small benchmark with `--limit 1 --max-monitor-iterations 1` and check database
5. **Query**: Check database to see actual table structure and contents
