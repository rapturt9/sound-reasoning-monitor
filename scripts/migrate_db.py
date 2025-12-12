#!/usr/bin/env python3
"""
Migrate the Neon database schema to add new columns.

Run to update existing monitor_calls table:
    python scripts/migrate_db.py

Uses STAGE environment variable to determine which table to migrate:
    STAGE=dev  -> monitor_calls_dev (default)
    STAGE=prod -> monitor_calls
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


def get_migration_sql(table_name: str) -> str:
    """Get migration SQL with proper table name."""
    return f"""
-- Add new columns if they don't exist
-- Note: This will fail silently if columns already exist

DO $$
BEGIN
    -- Add system_message column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='{table_name}' AND column_name='system_message') THEN
        ALTER TABLE {table_name} ADD COLUMN system_message TEXT;
    END IF;

    -- Add user_message column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='{table_name}' AND column_name='user_message') THEN
        ALTER TABLE {table_name} ADD COLUMN user_message TEXT;
    END IF;

    -- Add forecaster_agent_tools column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name='{table_name}' AND column_name='forecaster_agent_tools') THEN
        ALTER TABLE {table_name} ADD COLUMN forecaster_agent_tools JSONB;
    END IF;
END $$;

-- Drop old columns if they exist (optional - uncomment if you want to clean up)
-- ALTER TABLE {table_name} DROP COLUMN IF EXISTS input_messages;
-- ALTER TABLE {table_name} DROP COLUMN IF EXISTS available_tools;
"""


async def main():
    """Run the migration."""
    from src.db.neon import get_db_pool, close_db_pool, get_stage, get_table_name

    stage = get_stage()
    table_name = get_table_name("monitor_calls")

    print(f"Running database migration for stage={stage} (table: {table_name})...")

    pool = await get_db_pool()
    if not pool:
        print("Failed to connect to database")
        sys.exit(1)

    try:
        async with pool.acquire() as conn:
            await conn.execute(get_migration_sql(table_name))
            print("Migration completed successfully!")

            # Show current columns
            columns = await conn.fetch("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = $1
                ORDER BY ordinal_position
            """, table_name)
            print(f"\nCurrent {table_name} columns:")
            for col in columns:
                print(f"  - {col['column_name']}: {col['data_type']}")

    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)

    await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
