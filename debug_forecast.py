#!/usr/bin/env python3
"""Debug forecasting with full traceback."""

import asyncio
import traceback
from pathlib import Path
from src.backtesting.loader import load_benchmark
from src.agents.orchestrator import ForecasterAgent

async def main():
    # Load one question
    questions = load_benchmark(Path("benchmarks/news_casting/test_9questions_alpaca.jsonl"), limit=1)
    print(f"Loaded {len(questions)} questions")

    q = questions[0]
    print(f"\nQuestion type: {type(q)}")
    print(f"Question ID: {q.id_of_question}")
    print(f"Question text length: {len(q.question_text)}")

    # Create agent
    agent = ForecasterAgent(model="haiku", monitor_model="opus", monitor_max_iterations=2)

    # Try to forecast
    try:
        print("\n=== Running forecast ===")
        result = await agent.run(question=q, use_date_cutoff=True)
        print(f"\n✓ Forecast successful!")
        print(f"Result keys: {result.keys() if isinstance(result, dict) else type(result)}")
    except Exception as e:
        print(f"\n✗ Forecast failed: {e}")
        print("\nFull traceback:")
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(main())
