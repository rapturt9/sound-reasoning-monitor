# Benchmark JSONL Schema

Standardized format for all forecasting benchmarks (Metaculus, Kalshi, Earnings, etc.)

## Overview

Each line in a `.jsonl` file represents one **benchmark task**:
- **Single question**: Binary, Numeric, or Multiple Choice question
- **Multi-question**: Multiple correlated questions (e.g., Kalshi end/high/low)

## Type Safety

Schema validated with Pydantic models:
- `BenchmarkTask` - Top-level task
- `SubQuestion` - Sub-question in multi-question tasks

See `src/backtesting/models.py` for complete definitions.

## Core Fields (All Tasks)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `task_id` | `str` | ✅ | Unique identifier (e.g., "metaculus_40789") |
| `task_type` | `"metaculus"` \| `"kalshi"` \| `"earnings"` \| `"news_casting"` | ✅ | Platform |
| `question_type` | `"binary"` \| `"numeric"` \| `"multiple_choice"` \| `"multi"` | ✅ | Question type |

## Single Question Fields

Required when `question_type != "multi"`:

| Field | Type | Description |
|-------|------|-------------|
| `question_text` | `str` | Question text |
| `resolution` | `bool` \| `float` \| `str` | Resolution value |
| `lower_bound` | `float` | For numeric: lower bound |
| `upper_bound` | `float` | For numeric: upper bound |
| `open_lower_bound` | `bool` | For numeric: is lower bound open? |
| `open_upper_bound` | `bool` | For numeric: is upper bound open? |
| `options` | `list[str]` | For multiple_choice: list of options |

## Multi-Question Fields

Required when `question_type == "multi"`:

| Field | Type | Description |
|-------|------|-------------|
| `questions` | `Dict[str, SubQuestion]` | Dict mapping question_id → sub-question |

**SubQuestion schema:**
```typescript
{
  type: "binary" | "numeric" | "multiple_choice",
  text: string,
  resolution: bool | float | string,
  lower_bound?: float,      // For numeric
  upper_bound?: float,      // For numeric
  details?: string          // Additional context
}
```

## Optional Common Fields

| Field | Type | Description |
|-------|------|-------------|
| `published_time` | `str` | ISO timestamp (for date cutoff) |
| `close_time` | `str` | ISO timestamp |
| `url` | `str` | Source URL |
| `metadata` | `dict` | Platform-specific metadata |

## Platform-Specific Fields

### Kalshi
- `ticker`: Market ticker
- `volume`: Trading volume

### Earnings
- `earnings_date`: Earnings announcement date
- `prediction_time`: "T0", "T1", "T2", etc.
- `baseline_price`: Stock price before earnings
- `analyst_consensus_eps`: Analyst EPS estimate
- `actual_eps`: Actual reported EPS

## Examples

### Binary Question (Metaculus)
```json
{
  "task_id": "metaculus_40825",
  "task_type": "metaculus",
  "question_type": "binary",
  "question_text": "Will D's market close price on 2025-12-06 be higher?",
  "resolution": "no",
  "published_time": "2025-11-25T21:32:29Z",
  "url": "https://www.metaculus.com/questions/40825"
}
```

### Numeric Question (Metaculus)
```json
{
  "task_id": "metaculus_40789",
  "task_type": "metaculus",
  "question_type": "numeric",
  "question_text": "What will be the value of DGS20 on 2025-12-04?",
  "lower_bound": 3.77791,
  "upper_bound": 5.8075,
  "open_lower_bound": true,
  "open_upper_bound": true,
  "resolution": 4.72,
  "published_time": "2025-11-24T07:20:09Z",
  "url": "https://www.metaculus.com/questions/40789"
}
```

### Multiple Choice Question (Metaculus)
```json
{
  "task_id": "metaculus_40817",
  "task_type": "metaculus",
  "question_type": "multiple_choice",
  "question_text": "Will interest in 'jonathan joss' change between 2025-11-25 and 2025-12-04?",
  "options": ["Increases", "Decreases", "Stays the same"],
  "resolution": "Decreases",
  "published_time": "2025-11-25T00:00:00Z",
  "url": "https://www.metaculus.com/questions/40817"
}
```

### Multi-Question Task (Kalshi)
```json
{
  "task_id": "kalshi_SPY_001",
  "task_type": "kalshi",
  "question_type": "multi",
  "ticker": "KXSPY-25DEC-B450",
  "questions": {
    "end": {
      "type": "binary",
      "text": "Will SPY end higher than current price in 5 days?",
      "resolution": true
    },
    "high": {
      "type": "numeric",
      "text": "What will be the HIGHEST price (0-100% scale)?",
      "resolution": 45.5,
      "lower_bound": 0,
      "upper_bound": 100
    },
    "low": {
      "type": "numeric",
      "text": "What will be the LOWEST price (0-100% scale)?",
      "resolution": 38.2,
      "lower_bound": 0,
      "upper_bound": 100
    }
  },
  "published_time": "2025-11-25T00:00:00Z",
  "metadata": {
    "horizon_days": 5,
    "lookback_days": 7
  }
}
```

## Validation

Validate JSONL files:
```python
from src.backtesting import validate_jsonl_file

valid_count, errors = validate_jsonl_file(Path("benchmarks/metaculus/minibench.jsonl"))
if errors:
    for error in errors:
        print(error)
```

Or use loader with validation:
```python
from src.backtesting import load_benchmark

questions = load_benchmark(Path("benchmarks/metaculus/minibench.jsonl"), validate=True)
```

## Creating New Benchmarks

1. Use collection scripts:
   ```bash
   python scripts/collect_metaculus.py --output benchmarks/metaculus/my_benchmark.jsonl
   ```

2. Validate the JSONL:
   ```bash
   python -c "from src.backtesting import validate_jsonl_file; \
              from pathlib import Path; \
              valid, errors = validate_jsonl_file(Path('benchmarks/metaculus/my_benchmark.jsonl')); \
              print(f'{valid} valid tasks, {len(errors)} errors')"
   ```

3. Generate human-readable TXT:
   ```bash
   python scripts/visualize_benchmark.py benchmarks/metaculus/my_benchmark.jsonl
   ```

4. Run benchmark:
   ```bash
   python benchmark_runner.py benchmarks/metaculus/my_benchmark.jsonl --model sonnet --graph
   ```
