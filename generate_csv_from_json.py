#!/usr/bin/env python3
"""Generate CSV from existing results.json"""

import json
import csv
from pathlib import Path
import sys

def generate_csv(results_json_path: Path):
    """Convert results.json to results.csv"""

    # Load JSON
    with open(results_json_path) as f:
        data = json.load(f)

    # Output CSV path
    csv_path = results_json_path.parent / "results.csv"

    # Create CSV
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)

        # Header
        writer.writerow([
            'question_id',
            'platform',
            'question_type',
            'question_text',
            'bot_prediction',
            'bot_score',
            'baseline_score',
            'resolution',
            'connection_group',
            'connection_type',
            'iteration_count',
            'forecast_time_seconds',
            'total_tokens',
            'total_cost_usd',
            'error'
        ])

        # Data rows
        for q in data.get('questions', []):
            # Format prediction
            pred = q.get('bot_prediction')
            if isinstance(pred, dict):
                pred_str = str(pred.get('50', 'N/A'))
            elif isinstance(pred, float):
                pred_str = f"{pred:.4f}"
            else:
                pred_str = str(pred) if pred is not None else ''

            # Extract metadata
            metadata = q.get('metadata', {})

            writer.writerow([
                q.get('question_id', ''),
                q.get('platform', ''),
                q.get('question_type', ''),
                q.get('question_text', ''),
                pred_str,
                f"{q.get('bot_score', 0):.4f}",
                f"{q.get('baseline_score', 0):.4f}" if q.get('baseline_score') else '',
                q.get('resolution', ''),
                metadata.get('connection_group', ''),
                metadata.get('connection_type', ''),
                q.get('iteration_count', 0),
                f"{q.get('forecast_time_seconds', 0):.2f}",
                q.get('total_tokens', 0),
                f"{q.get('total_cost_usd', 0):.4f}",
                q.get('error', '')
            ])

    print(f"✓ Generated CSV: {csv_path}")
    return csv_path

if __name__ == '__main__':
    if len(sys.argv) > 1:
        results_path = Path(sys.argv[1])
    else:
        results_path = Path("scores/news_casting/2025-12-18_16-56-29_agent-haiku_monitor-sonnet/results.json")

    generate_csv(results_path)
