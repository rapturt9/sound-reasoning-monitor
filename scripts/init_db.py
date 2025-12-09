#!/usr/bin/env python3
"""
Initialize the Neon database schema for monitor call logging.

Run once to create the monitor_calls table:
    python scripts/init_db.py

Requires DATABASE_URL environment variable to be set.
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
    """Initialize the database schema."""
    from src.db.neon import init_db, close_db_pool

    print("Initializing Neon database schema...")

    success = await init_db()

    if success:
        print("Database initialized successfully!")
    else:
        print("Failed to initialize database. Check DATABASE_URL and connection.")
        sys.exit(1)

    await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
