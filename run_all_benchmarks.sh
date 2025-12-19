#!/bin/bash
# Run all 3 benchmarks with forecasting + betting integration
#
# This script runs complete forecasts on all 3 benchmarks when
# the forecasting system is working properly.

set -e

echo "=================================================="
echo "RUNNING ALL 3 BENCHMARKS WITH BETTING INTEGRATION"
echo "=================================================="
echo ""

# Configuration
MODEL="haiku"
MONITOR="opus"
MAX_MONITOR_ITERATIONS=1

echo "Configuration:"
echo "  Agent Model: $MODEL"
echo "  Monitor Model: $MONITOR"
echo "  Max Monitor Iterations: $MAX_MONITOR_ITERATIONS"
echo ""

# Function to run benchmark
run_benchmark() {
    local benchmark=$1
    local platform=$2

    echo ""
    echo "=================================================="
    echo "Running $platform benchmark..."
    echo "=================================================="
    echo ""

    python benchmark_runner.py "$benchmark" \
        --model "$MODEL" \
        --monitor "$MONITOR" \
        --max-monitor-iterations "$MAX_MONITOR_ITERATIONS" \
        --graph

    if [ $? -eq 0 ]; then
        echo "✓ $platform completed successfully"
    else
        echo "✗ $platform failed"
        return 1
    fi
}

# Run all benchmarks
echo "Starting benchmark runs..."
echo ""

# Metaculus (forecast only, no betting)
run_benchmark "benchmarks/metaculus/minibench.jsonl" "Metaculus"

# Kalshi (forecast + betting)
run_benchmark "benchmarks/kalshi/resolved_v3.jsonl" "Kalshi"

# News Casting (forecast + betting)
run_benchmark "benchmarks/news_casting/resolved_v3.jsonl" "News Casting"

echo ""
echo "=================================================="
echo "ALL BENCHMARKS COMPLETE!"
echo "=================================================="
echo ""
echo "Results saved to:"
echo "  scores/metaculus/"
echo "  scores/kalshi/"
echo "  scores/news_casting/"
echo ""
echo "View betting reports:"
echo "  find scores -name 'BETTING_REPORT.md'"
echo ""
echo "View combined results:"
echo "  find scores -name 'README.md' -type f"
