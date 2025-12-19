# Forecasting Benchmark System - Analysis Index

This directory contains comprehensive documentation of the control flow for the sound-reasoning-monitor forecasting benchmark system.

## Documentation Files

### 1. **CONTROL_FLOW_SUMMARY.txt** (Start here!)
**Length**: ~500 lines | **Time**: 15 minutes to read

High-level overview of the entire system:
- Entry point and CLI flow
- 4 phases: Initialization → Evaluation → Scoring → Output
- Database tables and relationships
- Insertion sequence example
- File responsibility matrix
- Error handling and graceful degradation
- Performance considerations

**Best for**: Getting a quick understanding of how everything fits together

---

### 2. **QUICK_REFERENCE.md**
**Length**: ~400 lines | **Time**: 5-10 minutes to skim

Quick lookup reference with:
- One-sentence summary of each step
- Key database tables at a glance
- File responsibilities (TL;DR)
- Data IDs and flow diagram
- Typical insertion sequence
- CLI command walkthrough
- Monitor loop pseudocode
- Common debug scenarios
- Performance tips

**Best for**: Looking up specific information quickly

---

### 3. **CONTROL_FLOW_ANALYSIS.md**
**Length**: ~1000 lines | **Time**: 30-45 minutes to read

Comprehensive detailed analysis with:
- Detailed control flow section by section
- Database schema with all fields explained
- Database relationship diagram
- Code responsibility matrix (detailed)
- Key data structures (BenchmarkTask, QuestionResult, EvaluationResults)
- Error handling and graceful degradation
- Execution modes (sequential vs parallel)
- Data flow example (single binary question)
- Final database state example
- Summary by file

**Best for**: Deep understanding of how each piece works

---

### 4. **CONTROL_FLOW_DIAGRAM.txt**
**Length**: ~500 lines | **Time**: 10-15 minutes to read

ASCII diagrams showing:
- Phase 1: Initialization flow
- Phase 2: Evaluation loop with monitor iterations
- Phase 3: Scoring and finalization
- Phase 4: Output generation
- Database relationships
- Parallel execution with semaphore
- Error handling flow
- Table insertion sequence
- File responsibility matrix

**Best for**: Visual learners, understanding the big picture

---

### 5. **CODE_LOCATIONS.md**
**Length**: ~400 lines | **Time**: 5-10 minutes to reference

Exact file paths and line numbers for:
- Entry point
- Each phase (Initialization, Evaluation, Scoring, Output)
- Database operations
- Data models
- Utility functions
- Configuration and constants
- Key lines to trace for debugging

**Best for**: Knowing exactly where to look in the codebase

---

## Quick Navigation Guide

### "I want to understand the system in 5 minutes"
→ Read CONTROL_FLOW_SUMMARY.txt (first 200 lines)

### "I want to understand the system in 15 minutes"
→ Read CONTROL_FLOW_SUMMARY.txt (all) + CONTROL_FLOW_DIAGRAM.txt (all)

### "I want to understand each component deeply"
→ Read CONTROL_FLOW_ANALYSIS.md (section by section)

### "I need to find specific code"
→ Use CODE_LOCATIONS.md (look up file and line numbers)

### "I need a quick reference while coding"
→ Use QUICK_REFERENCE.md (sections and tables)

---

## Key Concepts

### The 4 Phases

1. **Initialization**
   - Load JSONL file and create Question objects
   - Log benchmark start (get run_id)
   - Create agent and monitor

2. **Evaluation**
   - For each question: run agent with monitor iterations
   - Save forecast, session, and critiques to database
   - Aggregate results

3. **Scoring**
   - Use embedded resolutions to compute scores
   - Update benchmark_runs with results

4. **Output**
   - Generate README, JSON, and graphs

### Key Identifiers

- **run_id**: Created at START, ties everything together (benchmark_runs, forecasts, forecast_sessions)
- **session_id**: Created per agent run, unique per question
- **forecast_id**: Created per prediction, links forecast to session
- **question_task_id**: From JSONL, original question identifier

### Key Tables

- **benchmark_runs**: Metadata about benchmark execution (1 per CLI run)
- **forecasts**: Final predictions (1 per question)
- **forecast_sessions**: Agent conversation trajectory (1 per question)
- **monitor_critiques**: Monitor feedback iterations (N per question)

### Key Files

- **benchmark_runner.py**: Entry point and orchestration
- **src/backtesting/loader.py**: Load JSONL
- **src/backtesting/evaluator.py**: Evaluation loop
- **src/agents/orchestrator.py**: Agent execution
- **src/db/evaluation.py**: Database CRUD
- **src/monitors/reasoning_monitor.py**: Monitor logic

---

## Use Cases

### Use Case 1: "I want to add database logging to a new component"

1. Read: CODE_LOCATIONS.md → Find database operations section
2. Read: QUICK_REFERENCE.md → Database tables section
3. Read: CONTROL_FLOW_ANALYSIS.md → Database schema section
4. Example: Look at `src/db/evaluation.py::save_forecast()` for pattern

### Use Case 2: "I want to debug a missing forecast in the database"

1. Read: QUICK_REFERENCE.md → "Why is my forecast not in the database?"
2. Read: CONTROL_FLOW_ANALYSIS.md → Error handling section
3. Check: `src/db/benchmark_logger.py::log_benchmark_start()` - does it return run_id?
4. Check: `benchmark_runner.py` line 284 - is benchmark_run_id passed to run_evaluation?

### Use Case 3: "I want to understand the monitor loop"

1. Read: CONTROL_FLOW_SUMMARY.txt → Monitor loop section
2. Read: CONTROL_FLOW_DIAGRAM.txt → Phase 2: Evaluation loop diagram
3. Read: CODE_LOCATIONS.md → Monitor iterations section
4. Review: `src/monitors/reasoning_monitor.py::critique_trajectory()` function

### Use Case 4: "I want to add a new CLI argument"

1. Read: CODE_LOCATIONS.md → Entry Point section
2. Modify: `benchmark_runner.py` lines 131-206 (argparse setup)
3. Pass: new argument to appropriate function (loader, agent, etc.)
4. Document: behavior in CLAUDE.md or README

### Use Case 5: "I want to understand parallel execution"

1. Read: CONTROL_FLOW_SUMMARY.txt → Parallel execution section
2. Read: CONTROL_FLOW_DIAGRAM.txt → Parallel execution diagram
3. Read: CONTROL_FLOW_ANALYSIS.md → Execution modes section
4. Review: `src/backtesting/evaluator.py` lines 350-366 (parallel loop)

---

## File Dependency Map

```
benchmark_runner.py (entry point)
    ├─→ loader.py (load JSONL)
    │   └─→ models.py (BenchmarkTask validation)
    │
    ├─→ evaluator.py (run evaluation loop)
    │   ├─→ orchestrator.py (ForecasterAgent.run)
    │   │   ├─→ reasoning_monitor.py (monitor logic)
    │   │   │   └─→ neon.py (save_monitor_call)
    │   │   └─→ various subagents
    │   │
    │   └─→ evaluation.py (database CRUD)
    │       └─→ neon.py (connection pool)
    │
    ├─→ benchmark_logger.py (DB wrapper)
    │   └─→ evaluation.py (create/update_benchmark_run)
    │       └─→ neon.py (connection pool)
    │
    ├─→ reports.py (output generation)
    └─→ graphs.py (visualization)

database layer (src/db/)
    ├─→ evaluation.py (CRUD operations)
    │   └─→ neon.py (connection pool, save_monitor_call)
    ├─→ schema.py (table definitions)
    └─→ benchmark_logger.py (wrapper with error handling)
```

---

## Reading Strategy

### Strategy 1: "I'm new to the codebase"
1. Read CONTROL_FLOW_SUMMARY.txt
2. Read CONTROL_FLOW_DIAGRAM.txt
3. Skim QUICK_REFERENCE.md
4. Run a small benchmark: `python benchmark_runner.py --limit 1 --max-monitor-iterations 1`
5. Query the database to see actual data

### Strategy 2: "I need to understand a specific phase"
1. Look up phase in CONTROL_FLOW_SUMMARY.txt
2. Read corresponding section in CONTROL_FLOW_DIAGRAM.txt
3. Read detailed section in CONTROL_FLOW_ANALYSIS.md
4. Use CODE_LOCATIONS.md to find exact code

### Strategy 3: "I need to make a modification"
1. Understand what needs to change (read relevant analysis docs)
2. Find exact code location (use CODE_LOCATIONS.md)
3. Review related code (look at similar patterns)
4. Make change and test with small benchmark
5. Update documentation if needed

### Strategy 4: "I'm debugging an issue"
1. Describe symptom
2. Identify phase where it occurs
3. Look up that phase in QUICK_REFERENCE.md or CONTROL_FLOW_ANALYSIS.md
4. Check error handling section
5. Review exact code locations (CODE_LOCATIONS.md)
6. Add debug prints and re-run benchmark

---

## Key Insights

### Design Principles

1. **Immutable by design**: All DB operations are INSERT-only (except benchmark_runs status)
2. **Clear lineage**: run_id ties everything together for easy tracing
3. **Offline scoring**: Resolutions embedded in JSONL, scoring post-evaluation
4. **Session tracking**: Each agent run gets unique session_id for replay
5. **Error resilience**: DB failures don't crash benchmark
6. **Reproducibility**: Git hash, CLI command, all inputs logged

### Why This Architecture?

- **Modularity**: Each phase is independent (load → eval → score → output)
- **Debuggability**: Session ID enables full conversation replay
- **Reproducibility**: All inputs logged, offline scoring
- **Scalability**: Parallel execution with semaphore
- **Reliability**: Graceful error handling, continues on DB failure

### Performance Tradeoffs

- Sequential is slower but predictable
- Parallel is faster but 3x cost with --max-parallel 3
- Monitor iterations add cost but improve reasoning quality
- JSONL loading has no API calls (very fast)
- Scoring is offline (very fast)

---

## Troubleshooting Index

| Problem | Look in |
|---------|---------|
| Forecast not in database | QUICK_REFERENCE.md → "Why is my forecast not in the database?" |
| Monitor not running | QUICK_REFERENCE.md → Monitor loop section |
| Scoring incorrect | CONTROL_FLOW_ANALYSIS.md → Scoring process section |
| Agent failing | CONTROL_FLOW_ANALYSIS.md → Error handling section |
| Parallel execution issues | CONTROL_FLOW_SUMMARY.txt → Parallel execution section |
| Database connection errors | CODE_LOCATIONS.md → Database operations section |
| Missing output files | CONTROL_FLOW_SUMMARY.txt → Output generation section |
| Wrong model being used | QUICK_REFERENCE.md → CLI command walkthrough |
| Finding code for feature | CODE_LOCATIONS.md → Use entire file |

---

## Document Maintenance

If you modify the codebase:

1. **Added new file**: Update "Key Files" in QUICK_REFERENCE.md and file dependency map above
2. **Changed function location**: Update CODE_LOCATIONS.md with new line numbers
3. **Added new database table**: Update schema section in all analysis docs
4. **Changed database operation**: Update CONTROL_FLOW_ANALYSIS.md table
5. **Changed CLI args**: Update CODE_LOCATIONS.md entry point section
6. **Changed data flow**: Update CONTROL_FLOW_DIAGRAM.txt ASCII diagrams

---

## Questions These Docs Answer

**Q: How does a JSONL file become a database record?**
A: CONTROL_FLOW_SUMMARY.txt phases + CONTROL_FLOW_ANALYSIS.md data flow example

**Q: What happens inside the monitor loop?**
A: QUICK_REFERENCE.md monitor loop section + CODE_LOCATIONS.md line 500+

**Q: Why are some database fields NULL?**
A: CONTROL_FLOW_ANALYSIS.md database schema section explains all fields

**Q: How can I add a new feature?**
A: Read relevant phase, understand data flow, find similar code, add and test

**Q: Where do monitor critiques get saved?**
A: CODE_LOCATIONS.md section "Agent Execution (With Monitor)"

**Q: What's the run_id used for?**
A: QUICK_REFERENCE.md "Data IDs & Flow" section

**Q: How does error handling work?**
A: CONTROL_FLOW_SUMMARY.txt "Error Handling & Graceful Degradation" section

**Q: Can I run benchmarks in parallel?**
A: QUICK_REFERENCE.md "CLI Command Walkthrough" + CONTROL_FLOW_SUMMARY.txt "Parallel Execution"

---

## Document Sizes & Reading Times

| Document | Lines | Time | Best for |
|----------|-------|------|----------|
| CONTROL_FLOW_SUMMARY.txt | 500 | 15 min | Overview |
| QUICK_REFERENCE.md | 400 | 5-10 min | Quick lookup |
| CONTROL_FLOW_ANALYSIS.md | 1000 | 30-45 min | Deep dive |
| CONTROL_FLOW_DIAGRAM.txt | 500 | 10-15 min | Visual |
| CODE_LOCATIONS.md | 400 | 5-10 min | Code reference |
| ANALYSIS_INDEX.md | 400 | 10-15 min | This file! |

**Total**: ~3300 lines, ~2 hours to read all, but you don't need to read everything at once!

---

## Getting Started Right Now

Choose your path based on your goal:

- **"Quick understanding"**: CONTROL_FLOW_SUMMARY.txt (first 200 lines)
- **"Full understanding"**: CONTROL_FLOW_SUMMARY.txt + CONTROL_FLOW_DIAGRAM.txt
- **"Deep technical dive"**: CONTROL_FLOW_ANALYSIS.md (all)
- **"Find specific code"**: CODE_LOCATIONS.md (use Ctrl+F)
- **"Quick facts"**: QUICK_REFERENCE.md (any section)

**Recommended starting point**: CONTROL_FLOW_SUMMARY.txt (15 minutes)

---

*Last updated: 2025-12-15*
*Analysis covers: benchmark_runner.py, loader.py, evaluator.py, orchestrator.py, evaluation.py, benchmark_logger.py, reasoning_monitor.py, schema.py, models.py*
