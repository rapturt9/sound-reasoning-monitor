# Code Locations Reference

This document maps control flow steps to exact file locations and line numbers.

## Entry Point

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| CLI Entry | `benchmark_runner.py` | 343-344 | `if __name__ == "__main__"` | Execute main() |
| Main Function | `benchmark_runner.py` | 130-340 | `async def main()` | CLI orchestration |
| Parse CLI | `benchmark_runner.py` | 131-206 | argparse setup | Parse --model, --monitor, etc. |

## Phase 1: Initialization

### Load Benchmark

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Load JSONL | `benchmark_runner.py` | 238-240 | `load_benchmark(args.benchmark_path, limit=args.limit)` | Import loader function |
| Load function | `src/backtesting/loader.py` | 23-79 | `def load_benchmark()` | Main loader logic |
| Validate | `src/backtesting/loader.py` | 65-69 | Pydantic BenchmarkTask | Validate each JSONL line |
| Create Question | `src/backtesting/loader.py` | 77-140 | `_create_single_question()` | Convert to Question object |
| Embed Resolution | `src/backtesting/loader.py` | 100-108 | Set `api_json['question']` | Store resolution for scoring |

### Log Benchmark Start

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Call logger | `benchmark_runner.py` | 260-269 | `log_benchmark_start()` | Create benchmark record |
| Logger wrapper | `src/db/benchmark_logger.py` | 32-72 | `async def log_benchmark_start()` | Error-safe wrapper |
| Create record | `src/db/evaluation.py` | 19-68 | `async def create_benchmark_run()` | INSERT into benchmark_runs |
| INSERT query | `src/db/evaluation.py` | 44-63 | SQL INSERT statement | Create database record |
| Return run_id | `src/db/evaluation.py` | 40 | `run_id = str(uuid.uuid4())` | Generate unique ID |

## Phase 2: Evaluation Loop

### Run Evaluation (Top Level)

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Main eval call | `benchmark_runner.py` | 274-286 | `run_evaluation()` | Start evaluation |
| Eval function | `src/backtesting/evaluator.py` | 258-391 | `async def run_evaluation()` | Evaluation orchestration |
| Create agent | `src/backtesting/evaluator.py` | 296-300 | `ForecasterAgent()` | Initialize agent |
| Sequential loop | `src/backtesting/evaluator.py` | 368-375 | `for idx, q in enumerate(questions)` | Process each question |
| Parallel loop | `src/backtesting/evaluator.py` | 350-366 | `asyncio.gather()` | Run with semaphore |

### Evaluate Single Question

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Eval function | `src/backtesting/evaluator.py` | 116-255 | `async def evaluate_question()` | Single question handler |
| Run agent | `src/backtesting/evaluator.py` | 153-158 | `await agent.run(question)` | Execute ForecasterAgent |
| Agent class | `src/agents/orchestrator.py` | 440+ | `class ForecasterAgent` | Main agent class |
| Run method | `src/agents/orchestrator.py` | 456+ | `async def run(self, question)` | Agent execution |

### Agent Execution (With Monitor)

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Create monitor | `src/agents/orchestrator.py` | 503-523 | `ReasoningMonitor()` | Initialize monitor |
| Monitor class | `src/monitors/reasoning_monitor.py` | 395+ | `class ReasoningMonitor` | Monitor implementation |
| Monitor hook | `src/monitors/reasoning_monitor.py` | 500+ | `async def hook()` | PreToolUse hook |
| Critique call | `src/monitors/reasoning_monitor.py` | 94-215 | `async def critique_trajectory()` | Run LLM critique |
| Save critique | `src/monitors/reasoning_monitor.py` | 187-203 | `from ..db import save_monitor_call` | Save to DB |
| Save function | `src/db/neon.py` | 66+ | `async def save_monitor_call()` | INSERT monitor_critiques |

### Log Forecast to DB

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Log function | `src/backtesting/evaluator.py` | 26-113 | `async def _log_forecast_to_db()` | Database logging wrapper |
| Extract task ID | `src/backtesting/evaluator.py` | 42-48 | Extract from `question.api_json` | Get original question_id |
| Save forecast | `src/backtesting/evaluator.py` | 75-87 | `await save_forecast()` | Create forecast record |
| Save forecast impl | `src/db/evaluation.py` | 163-222 | `async def save_forecast()` | INSERT into forecasts |
| Save session | `src/backtesting/evaluator.py` | 99-110 | `await save_forecast_session()` | Create session record |
| Save session impl | `src/db/evaluation.py` | 225-282 | `async def save_forecast_session()` | INSERT into forecast_sessions |

### Aggregate Results

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Create results | `src/backtesting/evaluator.py` | 380-390 | `EvaluationResults()` | Aggregate all results |
| Compute stats | `src/backtesting/evaluator.py` | 389 | `eval_results.compute_stats()` | Calculate aggregate metrics |
| Stats method | `src/backtesting/models.py` | 258-302 | `def compute_stats()` | Compute averages, medians, etc. |

## Phase 3: Scoring & Finalization

### Compute Scores

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Score function | `benchmark_runner.py` | 59-127 | `def compute_scores()` | Calculate scores from results |
| Map questions | `benchmark_runner.py` | 65-77 | Build question map | Link results to questions |
| Extract resolution | `benchmark_runner.py` | 90-93 | `question.api_json.get('question')` | Get embedded resolution |
| Binary score | `benchmark_runner.py` | 104-107 | `binary_baseline_score()` | Score binary predictions |
| Numeric score | `benchmark_runner.py` | 111-116 | `numeric_baseline_score()` | Score numeric predictions |
| Categorical score | `benchmark_runner.py` | 120-123 | `multiple_choice_baseline_score()` | Score categorical predictions |

### Log Benchmark End

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Call logger | `benchmark_runner.py` | 298-307 | `log_benchmark_end()` | Finalize benchmark record |
| Logger wrapper | `src/db/benchmark_logger.py` | 75-110 | `async def log_benchmark_end()` | Error-safe wrapper |
| Update record | `src/db/evaluation.py` | 71-160 | `async def update_benchmark_run()` | UPDATE benchmark_runs |
| UPDATE query | `src/db/evaluation.py` | 152-156 | SQL UPDATE statement | Update database record |

## Phase 4: Output Generation

### Save Results

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Save JSON | `benchmark_runner.py` | 311 | `save_results_json()` | Export results |
| JSON function | `src/backtesting/reports.py` | (varies) | `def save_results_json()` | Write results.json |
| Generate README | `benchmark_runner.py` | 314 | `generate_evaluation_readme()` | Create summary |
| README function | `src/backtesting/reports.py` | (varies) | `def generate_evaluation_readme()` | Write README.md |
| Generate graphs | `benchmark_runner.py` | 317-326 | `plot_aggregate_progression()`, `plot_score_comparison_bar()` | Create visualizations |
| Graph functions | `src/backtesting/graphs.py` | (varies) | Graphing functions | Write PNG files |

## Database Operations

### Connection Pool

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Get pool | `src/db/evaluation.py` | 35 | `await get_db_pool()` | Acquire connection |
| Pool function | `src/db/neon.py` | (varies) | `async def get_db_pool()` | Initialize pool |

### Table Definitions

| Step | File | Lines | Function | Purpose |
|------|------|-------|----------|---------|
| Schema module | `src/db/schema.py` | 1-315 | Schema definitions | All SQL CREATE TABLE |
| Questions table | `src/db/schema.py` | 40-89 | `get_create_questions_table_sql()` | Questions schema |
| benchmark_runs table | `src/db/schema.py` | 92-145 | `get_create_benchmark_runs_table_sql()` | benchmark_runs schema |
| forecasts table | `src/db/schema.py` | 148-196 | `get_create_forecasts_table_sql()` | forecasts schema |
| forecast_sessions table | `src/db/schema.py` | 199-235 | `get_create_forecast_sessions_table_sql()` | forecast_sessions schema |
| monitor_critiques table | `src/db/schema.py` | 238-273 | `get_create_monitor_critiques_table_sql()` | monitor_critiques schema |

## Data Models

### Pydantic Models

| Model | File | Lines | Purpose |
|-------|------|-------|---------|
| BenchmarkTask | `src/backtesting/models.py` | 45-130 | JSONL line validation |
| SubQuestion | `src/backtesting/models.py` | 21-42 | Multi-question sub-items |

### Dataclass Models

| Model | File | Lines | Purpose |
|-------|------|-------|---------|
| QuestionResult | `src/backtesting/models.py` | 137-213 | Single question result |
| EvaluationResults | `src/backtesting/models.py` | 216-331 | Aggregate results |

## Utility Functions

### Git Integration

| Function | File | Lines | Purpose |
|----------|------|-------|---------|
| Get commit | `src/utils/git.py` | (varies) | `get_commit_hash()` | Get current git commit |

### Model Utilities

| Function | File | Lines | Purpose |
|----------|------|-------|---------|
| Clamp | `src/backtesting/` | (varies) | `clamp_prediction()` | Normalize predictions |

### Baseline Scoring

| Function | File | Lines | Purpose |
|----------|------|-------|---------|
| Binary score | `src/backtesting/` | (varies) | `binary_baseline_score()` | Brier score for binary |
| Numeric score | `src/backtesting/` | (varies) | `numeric_baseline_score()` | Log score for numeric |
| Categorical score | `src/backtesting/` | (varies) | `multiple_choice_baseline_score()` | Log score for categorical |

## Configuration & Constants

| Config | File | Lines | Purpose |
|--------|------|-------|---------|
| Default model | `src/agents/config.py` | (varies) | DEFAULT_AGENT_MODEL | Default forecaster |
| Default monitor | `src/agents/config.py` | (varies) | DEFAULT_MONITOR_MODEL | Default monitor |
| Max turns | `src/agents/config.py` | (varies) | DEFAULT_MAX_TURNS | Default agent turns |

## Error Handling

| Handler | File | Lines | Purpose |
|---------|------|-------|---------|
| Try-except | `src/db/benchmark_logger.py` | 50-72 | Graceful DB errors |
| Try-except | `src/db/evaluation.py` | 42-68 | INSERT error handling |
| Try-except | `src/backtesting/evaluator.py` | 159-169 | Agent error handling |

## Key File Organization

```
/Users/ram/Github/sound-reasoning-monitor/
├── benchmark_runner.py               [CLI entry point]
├── src/
│   ├── agents/
│   │   ├── orchestrator.py          [ForecasterAgent.run()]
│   │   ├── config.py                [Configuration]
│   │   └── ...
│   ├── backtesting/
│   │   ├── loader.py                [Load JSONL]
│   │   ├── evaluator.py             [run_evaluation()]
│   │   ├── models.py                [Data models]
│   │   ├── reports.py               [Output generation]
│   │   ├── graphs.py                [Graph generation]
│   │   └── ...
│   ├── db/
│   │   ├── evaluation.py            [Database CRUD]
│   │   ├── benchmark_logger.py      [DB wrapper]
│   │   ├── schema.py                [Table definitions]
│   │   └── neon.py                  [Connection pool]
│   ├── monitors/
│   │   ├── reasoning_monitor.py     [Monitor logic]
│   │   └── ...
│   └── ...
├── CONTROL_FLOW_ANALYSIS.md         [Detailed analysis]
├── CONTROL_FLOW_DIAGRAM.txt         [ASCII diagrams]
├── QUICK_REFERENCE.md               [Quick lookup]
├── CONTROL_FLOW_SUMMARY.txt         [One-page summary]
└── CODE_LOCATIONS.md                [This file]
```

## Important Lines to Trace

### If debugging missing database entries:
1. Check `src/db/evaluation.py:35` - `await get_db_pool()`
2. Check connection error handling in CRUD functions
3. Verify `benchmark_run_id` is passed to `run_evaluation()`

### If debugging scoring issues:
1. Check `benchmark_runner.py:90-93` - resolution extraction
2. Check `benchmark_runner.py:104-123` - score computation
3. Verify embedded resolution in `question.api_json`

### If debugging agent execution:
1. Check `src/agents/orchestrator.py:456+` - `ForecasterAgent.run()`
2. Check `src/agents/orchestrator.py:503-523` - Monitor setup
3. Check `src/monitors/reasoning_monitor.py:500+` - Hook implementation

### If debugging monitor critiques:
1. Check `src/monitors/reasoning_monitor.py:94-215` - `critique_trajectory()`
2. Check `src/db/neon.py:66+` - `save_monitor_call()`
3. Verify `save_to_db=True` flag in monitor initialization

## Quick Navigation

To find how a specific piece works:

1. **CLI argument** → `benchmark_runner.py` lines 131-206
2. **JSONL loading** → `src/backtesting/loader.py` lines 23-79
3. **Question validation** → `src/backtesting/models.py` lines 45-130
4. **Evaluation loop** → `src/backtesting/evaluator.py` lines 258-391
5. **Agent execution** → `src/agents/orchestrator.py` lines 456+
6. **Monitor critique** → `src/monitors/reasoning_monitor.py` lines 94-215
7. **Database saves** → `src/db/evaluation.py` lines 19-331
8. **Score computation** → `benchmark_runner.py` lines 59-127
9. **Output generation** → `benchmark_runner.py` lines 310-326
10. **Error handling** → `src/db/benchmark_logger.py` lines 50-110
