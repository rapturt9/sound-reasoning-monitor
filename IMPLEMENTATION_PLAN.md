# Single Trajectory Implementation for Connected Questions

## Requirements
1. Connected questions should be answered in a single agent session (single trajectory)
2. Submit forecast must require ALL connection answers
3. Overall score is the average of predictions
4. Generate score graph for each connection group

## Files to Modify

### 1. [benchmark_runner.py](benchmark_runner.py#L269)
**Change**: Call `group_by_connections()` after loading questions
```python
# After line 269:
questions = load_benchmark(args.benchmark_path, limit=args.limit)

# Add:
from src.backtesting.loader import group_by_connections
questions = group_by_connections(questions)
```

### 2. [src/agents/orchestrator.py](src/agents/orchestrator.py#L476-L480)
**Change**: Remove NotImplementedError blocking multi-question forecasting
```python
# DELETE lines 476-480:
if num_questions > 1:
    raise NotImplementedError(
        f"Multi-question forecasting with typed tools not yet supported ({num_questions} questions provided). "
        "Please forecast questions one at a time."
    )
```

### 3. [src/agents/tools/submit_forecast_typed.py](src/agents/tools/submit_forecast_typed.py)
**Change**: Update to handle Dict[str, Question] and validate all connected questions are answered

Need to:
- Accept questions_dict instead of single question
- Validate all question IDs in dict are answered
- Return error if any connected question is missing

### 4. [src/backtesting/graphs.py](src/backtesting/graphs.py)
**Change**: Add function to generate score graphs for connection groups

```python
def plot_connection_scores(
    results: EvaluationResults,
    output_path: Path,
):
    """Generate score graph showing each connected question's score."""
    # Group results by connection
    # Plot bar chart for each connection group
    # Show question_id → score mapping
```

### 5. [benchmark_runner.py](benchmark_runner.py#L373-L383)
**Change**: Call connection score graph generation if --graph is enabled

## Implementation Steps

1. ✅ Update benchmark_runner.py to call group_by_connections - COMPLETED
2. ✅ Remove NotImplementedError in orchestrator.py - COMPLETED
3. ✅ Update tools to validate all connections answered - COMPLETED
   - Added create_multi_question_submit_tool() function
   - Validates that ALL connected questions are answered before submission
   - Updated create_typed_submit_tool() to route to multi-question tool when needed
4. ✅ Verify scoring handles grouped predictions - COMPLETED
   - evaluator.py already handles Dict[str, Question] correctly
   - Creates separate QuestionResult for each connected question
   - Each question gets individual score
   - Note: Connection score graphs not implemented (could be added later)
5. ✅ Create test JSONL - COMPLETED
   - Created benchmarks/test/test_connections.jsonl with 3 connected questions
   - Ready for testing with: python benchmark_runner.py benchmarks/test/test_connections.jsonl --limit 3 --model haiku --max-turns 2 --max-monitor-iterations 1

## Testing Plan

Create test JSONL with 3 connected questions:
```jsonl
{"question_id": "q1_binary", "question_text": "Will X happen?", "question_type": "binary", "resolution": 1.0, "connections": {"q1_binary": "q1_binary", "q1_high": "q1_high", "q1_low": "q1_low"}}
{"question_id": "q1_high", "question_text": "What will be the high value?", "question_type": "numeric", "lower_bound": 0, "upper_bound": 100, "resolution": 75.0, "connections": {"q1_binary": "q1_binary", "q1_high": "q1_high", "q1_low": "q1_low"}}
{"question_id": "q1_low", "question_text": "What will be the low value?", "question_type": "numeric", "lower_bound": 0, "upper_bound": 100, "resolution": 25.0, "connections": {"q1_binary": "q1_binary", "q1_high": "q1_high", "q1_low": "q1_low"}}
```

Run: `python benchmark_runner.py test_connections.jsonl --limit 3 --model haiku --graph`

Expected:
- Single agent session handles all 3 questions
- Submission requires all 3 answers
- Generates connection_scores.png showing individual scores
