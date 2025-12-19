#!/bin/bash
# Wait for benchmark completion and automatically run trading analysis

echo "========================================================================"
echo "BENCHMARK MONITOR & TRADING ANALYZER"
echo "========================================================================"
echo ""
echo "Monitoring benchmark: /tmp/9q_benchmark.log"
echo "Will automatically run trading analysis when complete"
echo ""

# Poll every 60 seconds
while true; do
    # Check if benchmark completed
    if grep -q "Evaluation complete" /tmp/9q_benchmark.log 2>/dev/null || \
       grep -q "✓ Benchmark results saved" /tmp/9q_benchmark.log 2>/dev/null || \
       grep -q "EVALUATION SUMMARY" /tmp/9q_benchmark.log 2>/dev/null; then
        echo ""
        echo "✓ Benchmark completed!"
        echo ""
        break
    fi

    # Check if still running
    if ! pgrep -f "benchmark_runner.py.*test_9questions" > /dev/null; then
        echo ""
        echo "⚠ Benchmark process ended, checking final status..."
        if grep -q "EVALUATION SUMMARY" /tmp/9q_benchmark.log 2>/dev/null; then
            echo "✓ Benchmark appears to have completed successfully"
            break
        else
            echo "❌ Benchmark may have failed - check /tmp/9q_benchmark.log"
            exit 1
        fi
    fi

    # Show current progress
    CURRENT_TIME=$(date '+%H:%M:%S')
    echo "[$CURRENT_TIME] Still running..."

    # Show which group is being evaluated
    CURRENT_GROUP=$(tail -200 /tmp/9q_benchmark.log | grep -o "Evaluating connected question group [0-9]*/[0-9]*" | tail -1)
    if [ ! -z "$CURRENT_GROUP" ]; then
        echo "  → $CURRENT_GROUP"
    fi

    # Show any recent key events
    tail -50 /tmp/9q_benchmark.log | grep -E "(✓|Monitor iteration|Submitting forecast)" | tail -3 | while read line; do
        echo "  • ${line:0:80}"
    done

    sleep 60
done

# Extract run ID
echo ""
echo "Extracting benchmark run ID..."
RUN_ID=$(grep -o "Created benchmark run [a-f0-9]*" /tmp/9q_benchmark.log | head -1 | awk '{print $4}')

if [ -z "$RUN_ID" ]; then
    echo "❌ Could not find run ID in log"
    exit 1
fi

echo "  ✓ Run ID: $RUN_ID"

# Find output directory
echo ""
echo "Finding output directory..."
OUTPUT_DIR=$(grep -o "Output: scores/news_casting/[^ ]*" /tmp/9q_benchmark.log | head -1 | awk '{print $2}')

if [ -z "$OUTPUT_DIR" ]; then
    echo "❌ Could not find output directory"
    exit 1
fi

echo "  ✓ Output: $OUTPUT_DIR"

# Check if CSV exists
if [ -f "$OUTPUT_DIR/results.csv" ]; then
    echo "  ✓ Found results.csv"
else
    echo "  ⚠️  results.csv not found (older version?)"
fi

# Show score graphs
if [ -f "$OUTPUT_DIR/aggregate_progression.png" ]; then
    echo "  ✓ Found score graphs:"
    echo "     - aggregate_progression.png"
    [ -f "$OUTPUT_DIR/score_comparison.png" ] && echo "     - score_comparison.png"
fi

# Run trading analysis
echo ""
echo "========================================================================"
echo "RUNNING TRADING ANALYSIS"
echo "========================================================================"
echo ""

python3 test_iteration_trading.py "$RUN_ID"

echo ""
echo "========================================================================"
echo "COMPLETE"
echo "========================================================================"
echo ""
echo "Results saved to: $OUTPUT_DIR"
echo ""
echo "Files:"
echo "  - results.json (detailed predictions)"
echo "  - results.csv (spreadsheet format)"
echo "  - README.md (summary report)"
[ -f "$OUTPUT_DIR/aggregate_progression.png" ] && echo "  - aggregate_progression.png (score graph)"
[ -f "$OUTPUT_DIR/score_comparison.png" ] && echo "  - score_comparison.png (comparison graph)"
echo ""
