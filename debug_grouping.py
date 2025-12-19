#!/usr/bin/env python3
"""Debug the grouping issue."""

from pathlib import Path
from src.backtesting.loader import load_benchmark, group_by_connections

# Load questions
questions = load_benchmark(Path("benchmarks/news_casting/test_9questions_alpaca.jsonl"))

print(f"Loaded {len(questions)} questions\n")

for i, q in enumerate(questions[:3], 1):
    print(f"{i}. Type: {type(q)}")
    print(f"   Is dict: {isinstance(q, dict)}")
    if isinstance(q, dict):
        print(f"   Dict keys: {q.keys()}")
        print(f"   Dict len: {len(q)}")
    else:
        print(f"   Has api_json: {hasattr(q, 'api_json')}")
        if hasattr(q, 'api_json'):
            print(f"   Connections: {q.api_json.get('question', {}).get('connections')}")
    print()

# Try grouping
try:
    groups = group_by_connections(questions)
    print(f"✓ Grouping successful: {len(groups)} groups")
except Exception as e:
    print(f"✗ Grouping failed: {e}")
    import traceback
    traceback.print_exc()
