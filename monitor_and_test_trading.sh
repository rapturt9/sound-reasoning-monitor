#!/bin/bash
# Monitor benchmark completion and test trading performance

RUN_ID="deda5c4a"
BENCHMARK_FILE="benchmarks/news_casting/test_9questions_alpaca.jsonl"
LOG_FILE="/tmp/9q_benchmark.log"

echo "=================================================="
echo "MONITORING BENCHMARK RUN: $RUN_ID"
echo "=================================================="
echo ""
echo "Benchmark will forecast 9 questions in 3 groups:"
echo "  - Group 1: ISRG (binary, high, low)"
echo "  - Group 2: CAT (binary, high, low)"
echo "  - Group 3: C (binary, high, low)"
echo ""
echo "Each group will have 2 monitor iterations"
echo "This may take 30-60 minutes total..."
echo ""

# Monitor for completion
while true; do
    # Check if "Benchmark complete" appears in log
    if grep -q "Benchmark complete" "$LOG_FILE" 2>/dev/null; then
        echo ""
        echo "✓ Benchmark completed!"
        break
    fi

    # Check if process is still running
    if ! pgrep -f "benchmark_runner.py.*test_9questions" > /dev/null; then
        echo ""
        echo "⚠ Benchmark process ended"
        break
    fi

    # Show progress every 2 minutes
    echo -n "."
    sleep 120
done

echo ""
echo ""
echo "=================================================="
echo "TESTING TRADING PERFORMANCE"
echo "=================================================="
echo ""

# Test trading with predictions
python3 test_trading_performance.py "$BENCHMARK_FILE" "$RUN_ID"

echo ""
echo "=================================================="
echo "COMPLETE"
echo "=================================================="
