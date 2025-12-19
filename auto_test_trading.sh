#!/bin/bash
# Auto-test trading once benchmark completes

RUN_ID="deda5c4a"
BENCHMARK_FILE="benchmarks/news_casting/test_9questions_alpaca.jsonl"
LOG_FILE="/tmp/9q_benchmark.log"

echo "===================================================================="
echo "AUTO TRADING TEST - Waiting for benchmark completion..."
echo "===================================================================="
echo ""
echo "Run ID: $RUN_ID"
echo "Benchmark: $BENCHMARK_FILE"
echo ""

# Wait for completion
while true; do
    # Check if completed
    if grep -q "Benchmark complete\|Evaluation complete\|✓ Benchmark results" "$LOG_FILE" 2>/dev/null; then
        echo "✓ Benchmark completed!"
        break
    fi

    # Check if process still running
    if pgrep -f "benchmark_runner.py.*test_9questions" > /dev/null 2>&1; then
        echo "[$(date '+%H:%M:%S')] Waiting for benchmark... (checks every 2 min)"
        sleep 120
    else
        echo "⚠ Benchmark process ended"
        break
    fi
done

echo ""
echo "===================================================================="
echo "TESTING TRADING PERFORMANCE"
echo "===================================================================="
echo ""

# Run trading test
python3 test_trading_performance.py "$BENCHMARK_FILE" "$RUN_ID"

EXIT_CODE=$?

echo ""
echo "===================================================================="
if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ TRADING TEST COMPLETE"
else
    echo "✗ TRADING TEST FAILED (exit code: $EXIT_CODE)"
fi
echo "===================================================================="

exit $EXIT_CODE
