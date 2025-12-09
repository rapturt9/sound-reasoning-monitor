#!/usr/bin/env python3
"""
Migrate the Neon database schema to add new columns.

Run to update existing monitor_calls table:
    python scripts/migrate_db.py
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


MIGRATION_SQL = """
-- Add new columns if they don't exist
-- Note: This will fail silently if columns already exist

DO $$
BEGIN
    -- Add system_message column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='monitor_calls' AND column_name='system_message') THEN
        ALTER TABLE monitor_calls ADD COLUMN system_message TEXT;
    END IF;

    -- Add user_message column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='monitor_calls' AND column_name='user_message') THEN
        ALTER TABLE monitor_calls ADD COLUMN user_message TEXT;
    END IF;

    -- Add forecaster_agent_tools column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='monitor_calls' AND column_name='forecaster_agent_tools') THEN
        ALTER TABLE monitor_calls ADD COLUMN forecaster_agent_tools JSONB;
    END IF;
END $$;

-- Drop old columns if they exist (optional - uncomment if you want to clean up)
-- ALTER TABLE monitor_calls DROP COLUMN IF EXISTS input_messages;
-- ALTER TABLE monitor_calls DROP COLUMN IF EXISTS available_tools;
"""


async def main():
    """Run the migration."""
    from src.db.neon import get_db_pool, close_db_pool

    print("Running database migration...")

    pool = await get_db_pool()
    if not pool:
        print("Failed to connect to database")
        sys.exit(1)

    try:
        async with pool.acquire() as conn:
            await conn.execute(MIGRATION_SQL)
            print("Migration completed successfully!")

            # Show current columns
            columns = await conn.fetch("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = 'monitor_calls'
                ORDER BY ordinal_position
            """)
            print("\nCurrent table columns:")
            for col in columns:
                print(f"  - {col['column_name']}: {col['data_type']}")

    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)

    await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
