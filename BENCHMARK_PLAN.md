# Standardized Benchmark System - Complete Implementation Plan

## Executive Summary

Create a unified benchmark system with:
- **Standardized JSONL format** with Pydantic validation
- **Type-safe implementation** throughout (mypy strict mode)
- **Single benchmark runner** (`benchmark_runner.py`) replaces all test files
- **Clean separation**: Clients only for data collection, never during evaluation
- **Self-contained**: All data (questions + resolutions) embedded in JSONL
- **Linting**: Black, isort, mypy for code quality
- **All flags from test_forecast_v2.py** maintained for compatibility

## Current State Problems

1. **Fragmented benchmarks**: Multiple formats (hardcoded URLs, JSON files, text files)
2. **API dependency**: Tests fetch from Metaculus/Kalshi during evaluation (slow, requires network)
3. **No type safety**: No Pydantic models, weak typing
4. **Separate test files**: test_forecast_v2.py, test_kalshi.py, test_earnings.py all duplicate logic
5. **Clients mixed with evaluation**: MetaculusClient used during tests instead of data collection

## Proposed Architecture

```
benchmarks/
├── SCHEMA.md                      # Human-readable schema docs
├── metaculus/
│   ├── minibench_2025_11_24.jsonl # 10 resolved questions
│   └── minibench_2025_11_24.txt   # Human-readable visualization
├── kalshi/
│   ├── simple_binary_200q.jsonl
│   └── political_295q.jsonl
└── earnings/
    ├── earnings_T0.jsonl
    └── earnings_T1.jsonl

benchmark_runner.py                # Single unified runner (NEW)

scripts/
├── collect_metaculus.py           # Clients ONLY for data collection
├── collect_kalshi.py
├── collect_earnings.py
└── visualize_benchmark.py         # JSONL → TXT converter

src/backtesting/
├── models.py                      # Add BenchmarkTask Pydantic model (MODIFIED)
└── loader.py                      # JSONL → Question objects (NEW)

pyproject.toml                     # Add mypy, black, isort config (MODIFIED)
```

## Key Principles

1. **Type Safety**: Pydantic models validate all JSONL data
2. **Clients for Collection Only**: MetaculusClient, KalshiClient only in `scripts/collect_*.py`
3. **Self-Contained JSONL**: Embedded resolutions, no API calls during evaluation
4. **Single Runner**: One `benchmark_runner.py` replaces all test files
5. **Linting**: Black, isort, mypy strict mode throughout
6. **Flag Compatibility**: All test_forecast_v2.py flags maintained

---

## Part 1: Type-Safe Schema with Pydantic

### 1.1 Add Pydantic Models

**File**: `src/backtesting/models.py` (MODIFY - add to existing)

```python
"""
Backtesting models and schemas.

Existing models: QuestionResult, EvaluationResults
New models: BenchmarkTask, SubQuestion (for JSONL validation)
"""

from pydantic import BaseModel, Field, validator, field_validator
from typing import Dict, Optional, Literal, Union, Any
from datetime import datetime

# ============================================================================
# NEW: JSONL Benchmark Schema Models
# ============================================================================

class SubQuestion(BaseModel):
    """
    Sub-question in a multi-question benchmark task.

    Used in Kalshi (end/high/low) and Earnings (q1/q2/q3) scenarios.
    """
    type: Literal["binary", "numeric", "multiple_choice"]
    text: str
    resolution: Union[bool, float, str]

    # Optional for numeric questions
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None
    open_lower_bound: Optional[bool] = None
    open_upper_bound: Optional[bool] = None

    # Optional metadata
    details: Optional[str] = None
    resolution_value: Optional[float] = None  # For additional context

    class Config:
        extra = "forbid"  # Strict - no extra fields


class BenchmarkTask(BaseModel):
    """
    Standardized benchmark task format (one JSONL line).

    Examples:
        Binary:   {"task_id": "metaculus_40825", "task_type": "metaculus",
                   "question_type": "binary", "question_text": "Will D stock rise?",
                   "resolution": "no", ...}

        Numeric:  {"task_id": "metaculus_40789", "task_type": "metaculus",
                   "question_type": "numeric", "question_text": "What will DGS20 be?",
                   "lower_bound": 3.77, "upper_bound": 5.80, "resolution": 4.72, ...}

        Multi:    {"task_id": "kalshi_SPY", "task_type": "kalshi",
                   "question_type": "multi", "questions": {"end": {...}, "high": {...}}, ...}
    """

    # ========================================================================
    # REQUIRED CORE FIELDS
    # ========================================================================
    task_id: str = Field(description="Unique identifier (e.g., 'metaculus_40789')")
    task_type: Literal["metaculus", "kalshi", "earnings", "news_casting"]
    question_type: Literal["binary", "numeric", "multiple_choice", "multi"]

    # ========================================================================
    # SINGLE QUESTION FIELDS (required if question_type != "multi")
    # ========================================================================
    question_text: Optional[str] = Field(None, description="Question text for single questions")
    resolution: Optional[Union[bool, float, str]] = Field(None, description="Resolution value")

    # Type-specific fields
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None
    open_lower_bound: Optional[bool] = None
    open_upper_bound: Optional[bool] = None
    options: Optional[list[str]] = None  # For multiple_choice

    # ========================================================================
    # MULTI-QUESTION FIELDS (required if question_type == "multi")
    # ========================================================================
    questions: Optional[Dict[str, SubQuestion]] = Field(
        None,
        description="Dict of sub-questions for multi-question tasks"
    )

    # ========================================================================
    # OPTIONAL COMMON FIELDS
    # ========================================================================
    published_time: Optional[str] = Field(None, description="ISO timestamp (for date cutoff)")
    close_time: Optional[str] = None
    url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

    # ========================================================================
    # PLATFORM-SPECIFIC FIELDS (optional, platform-dependent)
    # ========================================================================
    # Kalshi
    ticker: Optional[str] = None
    volume: Optional[float] = None

    # Earnings
    earnings_date: Optional[str] = None
    prediction_time: Optional[str] = None  # "T0", "T1", etc.
    baseline_price: Optional[float] = None
    analyst_consensus_eps: Optional[float] = None
    actual_eps: Optional[float] = None

    # ========================================================================
    # VALIDATORS
    # ========================================================================
    @field_validator('question_text')
    @classmethod
    def validate_single_question_text(cls, v: Optional[str], info) -> Optional[str]:
        """Single questions must have question_text."""
        values = info.data
        if values.get('question_type') != 'multi' and v is None:
            raise ValueError("question_text required for single questions (question_type != 'multi')")
        return v

    @field_validator('resolution')
    @classmethod
    def validate_single_resolution(cls, v: Optional[Union[bool, float, str]], info) -> Optional[Union[bool, float, str]]:
        """Single questions must have resolution."""
        values = info.data
        if values.get('question_type') != 'multi' and v is None:
            raise ValueError("resolution required for single questions")
        return v

    @field_validator('questions')
    @classmethod
    def validate_multi_questions(cls, v: Optional[Dict[str, SubQuestion]], info) -> Optional[Dict[str, SubQuestion]]:
        """Multi-question tasks must have questions dict."""
        values = info.data
        if values.get('question_type') == 'multi' and (v is None or len(v) == 0):
            raise ValueError("questions dict required for multi-question tasks (question_type == 'multi')")
        return v

    @field_validator('lower_bound', 'upper_bound')
    @classmethod
    def validate_numeric_bounds(cls, v: Optional[float], info) -> Optional[float]:
        """Numeric questions should have bounds."""
        values = info.data
        if values.get('question_type') == 'numeric' and v is None:
            raise ValueError(f"{info.field_name} required for numeric questions")
        return v

    @field_validator('options')
    @classmethod
    def validate_mc_options(cls, v: Optional[list[str]], info) -> Optional[list[str]]:
        """Multiple choice questions must have options."""
        values = info.data
        if values.get('question_type') == 'multiple_choice' and (v is None or len(v) == 0):
            raise ValueError("options list required for multiple_choice questions")
        return v

    class Config:
        extra = "allow"  # Allow additional platform-specific fields
        str_strip_whitespace = True

# ============================================================================
# EXISTING MODELS (keep as-is)
# ============================================================================
# QuestionResult, EvaluationResults already defined below...
```

### 1.2 Update Models __init__.py

**File**: `src/backtesting/__init__.py` (MODIFY)

Add new exports:
```python
# Add to existing imports:
from .models import (
    QuestionResult,
    EvaluationResults,
    BenchmarkTask,      # NEW
    SubQuestion,        # NEW
)

# Add to __all__:
__all__ = [
    # ... existing exports ...
    "BenchmarkTask",
    "SubQuestion",
]
```

---

## Part 2: JSONL Loader with Type Safety

### 2.1 Create Loader Module

**File**: `src/backtesting/loader.py` (NEW - 473 lines)

Complete loader implementation with:
- `load_benchmark()` - Main loader with Pydantic validation
- `_create_single_question()` - Creates synthetic Question objects
- `_create_multi_questions()` - Handles multi-question tasks
- `validate_jsonl_file()` - Validates JSONL without loading

See full implementation in Part 2 of original plan.

### 2.2 Update Backtesting __init__.py

**File**: `src/backtesting/__init__.py` (MODIFY)

```python
# Add new imports
from .loader import load_benchmark, validate_jsonl_file

# Add to __all__
__all__ = [
    # ... existing ...
    "load_benchmark",
    "validate_jsonl_file",
]
```

---

## Part 3: Unified Benchmark Runner

### 3.1 Create Runner at Root

**File**: `benchmark_runner.py` (NEW - at repository root)

**CRITICAL**: This runner maintains ALL flags from test_forecast_v2.py for compatibility:

```python
#!/usr/bin/env python3
"""
Unified benchmark runner for all platforms.

Replaces: test_forecast_v2.py, test_kalshi.py, test_kalshi_personnel_v2.py

Usage:
    # Fast smoke test (end-to-end validation)
    python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
      --limit 1 --model haiku --monitor opus --graph \\
      --max-turns 2 --max-monitor-iterations 1

    # Full benchmark
    python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
      --model sonnet --graph

    # Parallel execution (faster)
    python benchmark_runner.py benchmarks/kalshi/simple_binary_200q.jsonl \\
      --limit 10 --parallel --max-parallel 3

Features:
    - Loads any JSONL benchmark (self-contained, no API calls)
    - Unified scoring across all platforms
    - Optional parallel execution
    - Optional graph generation
    - Outputs results JSON + README
"""

import argparse
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Backtesting framework
from src.backtesting import (
    load_benchmark,
    run_evaluation,
    EvaluationResults,
)
from src.backtesting.graphs import (
    plot_aggregate_progression,
    plot_score_comparison_bar,
)
from src.backtesting.reports import (
    generate_evaluation_readme,
    save_results_json,
)

# Scoring
from src.backtesting import (
    binary_baseline_score,
    numeric_baseline_score,
    multiple_choice_baseline_score,
    clamp_prediction,
)


def compute_scores(results: EvaluationResults, questions: list) -> EvaluationResults:
    """
    Compute bot and baseline scores using embedded resolutions.

    Works for all platforms - resolutions embedded in Question.api_json.
    """
    # Map result indices to questions
    question_map = {}
    q_idx = 0
    for i, q in enumerate(questions):
        if isinstance(q, dict):
            # Multi-question: create mapping for each sub-question
            for qid in q.keys():
                question_map[f"q{i}_{qid}"] = q[qid]
                q_idx += 1
        else:
            # Single question
            question_map[f"q{i}"] = q
            q_idx += 1

    # Compute scores for each result
    for result in results.results:
        if result.error:
            continue

        # Find question
        question = question_map.get(result.question_id)
        if not question:
            print(f"⚠️  Could not find question for {result.question_id}")
            continue

        # Extract resolution from api_json (embedded during load)
        resolution = None
        if hasattr(question, 'api_json'):
            resolution = question.api_json.get('question', {}).get('resolution')

        if resolution is None:
            print(f"⚠️  No resolution for {result.question_id}")
            continue

        result.resolution = resolution

        # Compute score based on type
        if result.question_type == "binary":
            resolved_yes = str(resolution).lower() == "yes" or resolution is True
            result.bot_score = binary_baseline_score(
                clamp_prediction(result.bot_prediction),
                resolved_yes
            )

        elif result.question_type in ["numeric", "discrete"]:
            if isinstance(result.bot_prediction, dict):
                result.bot_score = numeric_baseline_score(
                    result.bot_prediction,
                    float(resolution),
                    question.lower_bound,
                    question.upper_bound,
                )

        elif result.question_type == "multiple_choice":
            if isinstance(result.bot_prediction, dict) and resolution:
                result.bot_score = multiple_choice_baseline_score(
                    result.bot_prediction,
                    str(resolution)
                )

    # Recompute aggregate stats
    results.compute_stats()
    return results


async def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run benchmark from JSONL file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fast smoke test (for end-to-end validation)
  python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
    --limit 1 --model haiku --monitor opus --graph \\
    --max-turns 2 --max-monitor-iterations 1

  # Full benchmark
  python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \\
    --model sonnet --graph

  # Parallel execution (faster, more expensive)
  python benchmark_runner.py benchmarks/kalshi/simple_binary_200q.jsonl \\
    --limit 10 --parallel --max-parallel 3
        """
    )

    parser.add_argument(
        "benchmark_path",
        type=Path,
        help="Path to JSONL benchmark file"
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of questions to evaluate"
    )
    parser.add_argument(
        "--model",
        default="sonnet",
        choices=["opus", "sonnet", "haiku"],
        help="Model for forecasting agent (default: sonnet)"
    )
    parser.add_argument(
        "--monitor",
        default="opus",
        choices=["opus", "sonnet", "haiku"],
        help="Model for reasoning monitor (default: opus)"
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Generate graphs (progression, score comparison)"
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Run questions in parallel (faster but more expensive)"
    )
    parser.add_argument(
        "--max-parallel",
        type=int,
        default=3,
        help="Maximum parallel tasks when --parallel is used (default: 3)"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Output directory for results (default: scores/{platform}/{timestamp})"
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        help="Maximum conversation turns (for testing)"
    )
    parser.add_argument(
        "--max-monitor-iterations",
        type=int,
        help="Maximum monitor iterations (for testing)"
    )

    args = parser.parse_args()

    # Validate benchmark file exists
    if not args.benchmark_path.exists():
        print(f"❌ Benchmark file not found: {args.benchmark_path}")
        return 1

    # Infer platform from path
    platform = args.benchmark_path.parent.name  # "metaculus", "kalshi", "earnings"

    # Create output directory
    if args.output_dir:
        output_dir = args.output_dir
    else:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_dir = Path(f"scores/{platform}/{timestamp}_agent-{args.model}_monitor-{args.monitor}")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Print header
    print("=" * 70)
    print("UNIFIED BENCHMARK RUNNER")
    print("=" * 70)
    print(f"Benchmark: {args.benchmark_path}")
    print(f"Platform: {platform}")
    print(f"Model: {args.model}")
    print(f"Monitor: {args.monitor}")
    if args.parallel:
        print(f"Parallel: {args.max_parallel} concurrent tasks")
    print(f"Output: {output_dir}")
    print()

    # Load benchmark
    print(f"Loading benchmark from {args.benchmark_path}...")
    try:
        questions = load_benchmark(args.benchmark_path, limit=args.limit)
    except Exception as e:
        print(f"❌ Failed to load benchmark: {e}")
        return 1

    print(f"✓ Loaded {len(questions)} question(s)\n")

    # Build agent kwargs
    agent_kwargs = {}
    if args.max_turns:
        agent_kwargs['max_turns'] = args.max_turns
    if args.max_monitor_iterations:
        agent_kwargs['monitor_max_iterations'] = args.max_monitor_iterations

    # Run evaluation
    print("Running evaluation...")
    try:
        results = await run_evaluation(
            questions=questions,
            model=args.model,
            monitor_model=args.monitor,
            platform=platform,
            use_date_cutoff=True,
            log_dir=output_dir,
            parallel=args.parallel,
            max_parallel=args.max_parallel,
            **agent_kwargs,
        )
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # Compute scores using embedded resolutions
    print("\nComputing scores...")
    results = compute_scores(results, questions)

    # Generate outputs
    print("\nGenerating outputs...")
    save_results_json(results, output_dir / "results.json")
    print(f"  ✓ Saved results.json")

    generate_evaluation_readme(results, output_dir / "README.md")
    print(f"  ✓ Generated README.md")

    if args.graph:
        try:
            plot_aggregate_progression(results, output_dir / "aggregate_progression.png")
            print(f"  ✓ Generated aggregate_progression.png")

            if len(results.results) > 0:
                plot_score_comparison_bar(results, output_dir / "score_comparison.png")
                print(f"  ✓ Generated score_comparison.png")
        except Exception as e:
            print(f"  ⚠️  Graph generation failed: {e}")

    # Print summary
    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Questions Evaluated: {results.num_questions}")
    print(f"Average Bot Score: {results.avg_bot_score:.4f}")
    print(f"Total Time: {results.total_time_seconds:.1f}s")
    print(f"Total Cost: ${results.total_cost_usd:.2f}")
    print()
    print(f"✓ All artifacts saved to: {output_dir}")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
```

---

## Part 4: Fast Test Command for End-to-End Validation

### 4.1 Fast Smoke Test

**Purpose**: Quickly verify the entire pipeline works end-to-end without expensive API calls.

**Command**:
```bash
# Fast smoke test (< 1 minute)
python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
  --limit 1 \
  --model haiku \
  --monitor opus \
  --graph \
  --max-turns 2 \
  --max-monitor-iterations 1
```

**Parameters Explained**:
- `--limit 1`: Only run 1 question from the benchmark
- `--model haiku`: Fastest/cheapest model for agent
- `--monitor opus`: Use opus for monitor (better critique quality)
- `--graph`: Generate graphs to verify visualization works
- `--max-turns 2`: Allow 2 conversation turns (quick iteration)
- `--max-monitor-iterations 1`: Only 1 monitor critique iteration

**Expected Output**:
- ✅ JSONL loads successfully
- ✅ Question converted to Question object
- ✅ Agent runs and makes forecast
- ✅ Monitor critiques forecast (1 iteration)
- ✅ Scores computed from embedded resolution
- ✅ Graphs generated
- ✅ README and results.json created
- ⏱️ Total time: < 1 minute

### 4.2 Medium Test (Multiple Questions)

```bash
# Medium test (5 questions, ~3 minutes)
python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
  --limit 5 \
  --model haiku \
  --monitor opus \
  --max-monitor-iterations 2
```

### 4.3 Full Benchmark Test

```bash
# Full benchmark (all questions, production settings)
python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
  --model sonnet \
  --monitor opus \
  --graph
```

---

## Part 5: Data Collection Scripts

### 5.1 Metaculus Collection

**File**: `scripts/collect_metaculus.py` (NEW)

See full implementation in original plan Part 4.1 (130 lines).

### 5.2 Visualization Tool

**File**: `scripts/visualize_benchmark.py` (NEW)

See full implementation in original plan Part 4.2 (55 lines).

---

## Part 6: Linting and Type Checking

### 6.1 Add Development Dependencies

**File**: `requirements.txt` (MODIFY - add to existing)

```
# Existing dependencies...

# Development tools
black>=24.0.0
isort>=5.13.0
mypy>=1.8.0
ruff>=0.1.0
pydantic>=2.0.0
```

### 6.2 Configure pyproject.toml

**File**: `pyproject.toml` (CREATE or MODIFY)

See full configuration in original plan Part 5.2.

### 6.3 Create Pre-Commit Script

**File**: `scripts/lint.sh` (NEW - executable)

```bash
#!/bin/bash
# Run all linting and type checking

set -e

echo "Running black..."
black src/ benchmark_runner.py scripts/

echo "Running isort..."
isort src/ benchmark_runner.py scripts/

echo "Running ruff..."
ruff check src/ benchmark_runner.py scripts/ --fix

echo "Running mypy..."
mypy src/backtesting/loader.py src/backtesting/models.py benchmark_runner.py

echo "✓ All linting passed!"
```

---

## Part 7: Documentation

### 7.1 Schema Documentation

**File**: `benchmarks/SCHEMA.md` (NEW)

See full schema documentation in original plan Part 6.1 (includes examples for all question types).

---

## Part 8: Testing and Migration

### 8.1 Implementation Order

1. **Create infrastructure** (Part 1-3):
   ```bash
   # Add Pydantic models to src/backtesting/models.py
   # Create src/backtesting/loader.py
   # Create benchmark_runner.py
   ```

2. **Create collection scripts** (Part 5):
   ```bash
   # Create scripts/collect_metaculus.py
   # Create scripts/visualize_benchmark.py
   ```

3. **Collect Metaculus benchmark**:
   ```bash
   python scripts/collect_metaculus.py
   # Creates: benchmarks/metaculus/minibench_2025_11_24.jsonl
   ```

4. **Visualize**:
   ```bash
   python scripts/visualize_benchmark.py benchmarks/metaculus/minibench_2025_11_24.jsonl
   # Creates: benchmarks/metaculus/minibench_2025_11_24.txt
   ```

5. **Fast smoke test**:
   ```bash
   python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
     --limit 1 --model haiku --monitor opus --graph \
     --max-turns 2 --max-monitor-iterations 1
   ```

6. **Medium test** (verify multiple questions work):
   ```bash
   python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
     --limit 5 --model haiku --monitor opus
   ```

7. **Full benchmark**:
   ```bash
   python benchmark_runner.py benchmarks/metaculus/minibench_2025_11_24.jsonl \
     --model sonnet --monitor opus --graph
   ```

8. **Add linting** (Part 6):
   ```bash
   chmod +x scripts/lint.sh
   ./scripts/lint.sh
   ```

### 8.2 Validation Checklist

After each test, verify:
- ✅ JSONL validates with Pydantic
- ✅ Questions load without API calls
- ✅ Agent runs and makes forecast
- ✅ Monitor provides critique
- ✅ Scores computed correctly
- ✅ Graphs generated (if --graph used)
- ✅ README.md created with summary
- ✅ results.json saved
- ✅ No errors or warnings

### 8.3 Create Kalshi and Earnings Benchmarks

After Metaculus works, create other platforms:

```bash
# TODO: Implement these after Metaculus validated
python scripts/collect_kalshi.py
python scripts/collect_earnings.py
```

---

## Part 9: Critical Files Summary

### Files to CREATE:
1. **`src/backtesting/loader.py`** - JSONL → Question objects (473 lines)
2. **`benchmark_runner.py`** - Unified runner at root (320 lines)
3. **`scripts/collect_metaculus.py`** - Metaculus data collection (130 lines)
4. **`scripts/visualize_benchmark.py`** - JSONL → TXT converter (55 lines)
5. **`benchmarks/SCHEMA.md`** - Schema documentation
6. **`scripts/lint.sh`** - Linting script
7. **`pyproject.toml`** - Linting configuration
8. **`BENCHMARK_PLAN.md`** - This plan document

### Files to MODIFY:
1. **`src/backtesting/models.py`** - Add BenchmarkTask and SubQuestion Pydantic models
2. **`src/backtesting/__init__.py`** - Export new models and loader
3. **`requirements.txt`** - Add black, isort, mypy, ruff, pydantic

### Files to REFERENCE (no changes):
1. **`src/backtesting/evaluator.py`** - Already has resolution extraction from api_json
2. **`src/backtesting/scorer.py`** - Platform-agnostic scoring
3. **`test_forecast_v2.py`** - Reference for flags and scoring pattern

---

## Success Criteria

✅ Single command runs any benchmark: `python benchmark_runner.py benchmarks/{platform}/{file}.jsonl`
✅ All benchmarks use standardized JSONL format validated by Pydantic
✅ Type checking passes: `mypy src/backtesting/loader.py`
✅ Linting passes: `./scripts/lint.sh`
✅ Clients only used for data collection (scripts/), never during evaluation
✅ No separate test files needed (unified runner)
✅ JSONL contains all data (questions + resolutions), no API calls
✅ Easy to create new benchmarks (add lines to JSONL)
✅ Human-readable TXT visualization available
✅ Fast smoke test completes in < 1 minute
✅ All flags from test_forecast_v2.py maintained (--parallel, --max-parallel, etc.)

---

## Next Steps After This Plan

1. Start with Part 1 (Pydantic models)
2. Then Part 2 (Loader)
3. Then Part 3 (Runner with all flags)
4. Then Part 5 (Collection scripts)
5. Test end-to-end with fast command (Part 4.1)
6. Add linting (Part 6)
7. Create Kalshi/Earnings collectors later

**Estimated effort**: 1-2 days for complete implementation and testing.

**Fast iteration cycle**: Each change can be tested in < 1 minute using the fast smoke test command.
