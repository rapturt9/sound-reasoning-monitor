#!/usr/bin/env python3
"""
Initialize database schema for forecasting experiments.

Creates tables:
- questions: Benchmark questions from JSONL
- benchmark_runs: Track each benchmark execution
- forecasts: Central table linking questions → predictions → scores
- forecast_sessions: Agent conversation trajectories
- monitor_critiques: Monitor feedback iterations

Usage:
    python scripts/migrate_db.py

Environment:
    DATABASE_URL: Postgres connection string
    STAGE: 'dev' (default) or 'prod' (affects table naming)
"""

import asyncio
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Load .env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


async def main():
    """Run database migration."""
    from src.db.schema import init_all_tables
    from src.db.neon import close_db_pool, get_stage

    stage = get_stage()
    print(f"=== Database Migration (stage={stage}) ===\n")

    success = await init_all_tables()

    if success:
        print("\n✓ Migration completed successfully")
        print("\nNext steps:")
        print("  1. Import questions: python scripts/import_questions.py benchmarks/kalshi/resolved.jsonl")
        print("  2. Run benchmark: python benchmark_runner.py benchmarks/kalshi/resolved.jsonl --model haiku")
    else:
        print("\n✗ Migration failed")
        print("\nCheck:")
        print("  - DATABASE_URL environment variable is set")
        print("  - Database is accessible")
        print("  - You have CREATE TABLE permissions")
        sys.exit(1)

    await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
