# Forecasting Benchmark System - Control Flow Analysis

Welcome! This directory contains comprehensive documentation of how the forecasting benchmark system works.

## What Is This?

The sound-reasoning-monitor is a benchmarking system that:
1. Loads questions from JSONL files
2. Runs an LLM agent to generate forecasts
3. Optionally critiques the reasoning with a monitor model
4. Evaluates predictions against ground truth
5. Stores all data in a database for analysis

## Start Here

### For a Quick Understanding (5-15 minutes)

Read this in order:
1. **CONTROL_FLOW_SUMMARY.txt** - One-page overview of the entire flow
2. **CONTROL_FLOW_DIAGRAM.txt** - Visual ASCII diagrams of each phase

### For Full Technical Understanding (30-60 minutes)

Read this in order:
1. **CONTROL_FLOW_SUMMARY.txt** - Overview
2. **CONTROL_FLOW_ANALYSIS.md** - Detailed breakdown of each component
3. **QUICK_REFERENCE.md** - Quick lookup tables

### For Code Navigation

Use **CODE_LOCATIONS.md** to find:
- Exact file paths for each component
- Line numbers for functions
- Which files are responsible for what

### For Quick Facts

Use **QUICK_REFERENCE.md** sections:
- One-line summaries
- Database table structures
- CLI argument guide
- Common debug scenarios

## The 4 Phases

```
PHASE 1: INITIALIZATION
  Load JSONL → Create Questions → Create Agent → Log Start

PHASE 2: EVALUATION
  For each question:
    - Run agent with subagents
    - Monitor reasoning with critiques (optional)
    - Save predictions to database

PHASE 3: SCORING
  - Extract resolutions from JSONL
  - Compute scores for predictions
  - Update database with results

PHASE 4: OUTPUT
  - Generate README summary
  - Export JSON results
  - Create visualization graphs
```

## Key Concepts

**run_id**: Unique identifier created at START, links all database records together

**session_id**: Unique identifier per agent execution, enables conversation replay

**forecast_id**: Unique identifier for each prediction

**question_task_id**: Original question identifier from JSONL file

## Database Tables

1. **benchmark_runs** - Benchmark execution metadata (1 per CLI run)
2. **forecasts** - Final predictions (1 per question)
3. **forecast_sessions** - Agent conversation trajectories (1 per question)
4. **monitor_critiques** - Monitor feedback iterations (N per question)

## Key Files

- `benchmark_runner.py` - Entry point
- `src/backtesting/loader.py` - Load JSONL
- `src/backtesting/evaluator.py` - Run evaluation loop
- `src/agents/orchestrator.py` - Agent execution
- `src/db/evaluation.py` - Database operations
- `src/monitors/reasoning_monitor.py` - Monitor logic

## Example: Single Binary Question

```
Input JSONL:
  { "question_id": "q1", "question_text": "Will X happen?", "resolution": 1.0 }

Phase 1:
  - Parse and validate JSONL
  - Create BinaryQuestion object with resolution embedded
  - INSERT benchmark_runs → run_id='R1'

Phase 2:
  - Agent runs and predicts 0.72
  - Monitor gives 2 critiques
  - INSERT monitor_critiques (2 rows)
  - INSERT forecasts (forecast_id='F1')
  - INSERT forecast_sessions (session_id='S1')

Phase 3:
  - Extract resolution=1.0 from embedded data
  - Compute score = binary_baseline_score(0.72, true) = 0.2116
  - UPDATE benchmark_runs SET avg_score=0.2116, status='completed'

Phase 4:
  - Write results.json
  - Write README.md
  - Generate graphs
```

## Common Questions

**Q: How do I run a benchmark?**
```bash
python benchmark_runner.py benchmarks/metaculus/minibench.jsonl \
  --limit 5 --model sonnet --monitor opus --graph
```

**Q: How do I find where something happens in the code?**
See CODE_LOCATIONS.md for exact file paths and line numbers.

**Q: Where are forecasts stored in the database?**
`forecasts` table, linked to benchmark_runs via `benchmark_run_id`.

**Q: What's the monitor loop?**
Optional LLM that critiques the agent's reasoning, iterating up to max_monitor_iterations.

**Q: Can I run in parallel?**
Yes: `--parallel --max-parallel 3` to run 3 questions concurrently.

**Q: What if the database fails?**
Benchmark continues - errors are logged but don't crash the system.

## Document Guide

| Document | Purpose | Read Time |
|----------|---------|-----------|
| **CONTROL_FLOW_SUMMARY.txt** | Overview of all 4 phases | 15 min |
| **CONTROL_FLOW_DIAGRAM.txt** | ASCII flow diagrams | 15 min |
| **CONTROL_FLOW_ANALYSIS.md** | Detailed technical breakdown | 45 min |
| **QUICK_REFERENCE.md** | Quick lookup tables | 5 min |
| **CODE_LOCATIONS.md** | File paths and line numbers | 5 min |
| **ANALYSIS_INDEX.md** | Guide to all documentation | 10 min |

## Next Steps

1. **Quick overview**: Read CONTROL_FLOW_SUMMARY.txt
2. **Visual learner**: Read CONTROL_FLOW_DIAGRAM.txt
3. **Deep dive**: Read CONTROL_FLOW_ANALYSIS.md
4. **Need a detail**: Check QUICK_REFERENCE.md or CODE_LOCATIONS.md
5. **Modify code**: Find file in CODE_LOCATIONS.md, understand in CONTROL_FLOW_ANALYSIS.md

## Key Insights

- **Immutable design**: All database operations are INSERT-only (except final status update)
- **Clear lineage**: run_id ties everything together for easy tracing
- **Offline scoring**: Resolutions embedded in JSONL, scoring happens post-evaluation
- **Resilient**: Database failures don't crash the benchmark
- **Reproducible**: All inputs logged (git hash, CLI command, JSONL)

## Quick Navigation

- **"What files work together?"** → ANALYSIS_INDEX.md → File Dependency Map
- **"Where is function X?"** → CODE_LOCATIONS.md → Search for X
- **"How does the monitor work?"** → QUICK_REFERENCE.md → Monitor loop section
- **"What's in the database?"** → CONTROL_FLOW_ANALYSIS.md → Database Schema section
- **"Show me a data flow example"** → CONTROL_FLOW_ANALYSIS.md → Data Flow Example section

---

**Recommended Reading Order**: CONTROL_FLOW_SUMMARY.txt → QUICK_REFERENCE.md → CONTROL_FLOW_ANALYSIS.md

Start with CONTROL_FLOW_SUMMARY.txt - it's designed to be read in 15 minutes and will give you a solid understanding of how everything fits together!
