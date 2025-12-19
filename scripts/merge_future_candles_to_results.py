"""
Merge future candlesticks from benchmark into results.json.

This allows betting simulation to run on existing forecast results
with updated candlestick data.
"""

import json
from pathlib import Path


def main():
    # Load benchmark with future candlesticks
    benchmark_path = Path("benchmarks/kalshi/resolved_v3_with_future_candles.jsonl")
    results_path = Path("scores/kalshi_full_forecast_20251216/results.json")

    # Load benchmark questions into dict
    benchmark_questions = {}
    with open(benchmark_path, 'r') as f:
        for line in f:
            q = json.loads(line)
            benchmark_questions[q['question_id']] = q

    # Load results
    with open(results_path, 'r') as f:
        results = json.load(f)

    # Update question_text with future candlesticks and add start_time
    for question in results['questions']:
        q_id = question['question_id']
        if q_id in benchmark_questions:
            # Replace question_text with the version that has future candlesticks
            question['question_text'] = benchmark_questions[q_id]['question_text']
            question['question'] = benchmark_questions[q_id]['question_text']
            # Add start_time for betting simulation
            question['start_time'] = benchmark_questions[q_id].get('start_time')
            print(f"✓ Updated {q_id}")

    # Save updated results
    output_path = Path("scores/kalshi_full_forecast_20251216/results_with_future_candles.json")
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\n✓ Saved to: {output_path}")


if __name__ == '__main__':
    main()
