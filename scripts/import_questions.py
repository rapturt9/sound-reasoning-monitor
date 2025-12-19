#!/usr/bin/env python3
"""
Import benchmark questions from JSONL files into the database.

Converts JSONL benchmarks → questions table:
- Normalizes question_type (multiple_choice → categorical)
- Converts resolution to FLOAT (True→1.0, False→0.0, option_index for categorical)
- Stores all metadata
- Handles duplicates (updates if task_id already exists)

Usage:
    python scripts/import_questions.py benchmarks/kalshi/resolved.jsonl
    python scripts/import_questions.py benchmarks/metaculus/minibench.jsonl --platform metaculus
    python scripts/import_questions.py benchmarks/**/*.jsonl  # Import all

Environment:
    DATABASE_URL: Postgres connection string
    STAGE: 'dev' (default) or 'prod'
"""

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Load .env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


async def import_question(
    pool,
    table_name: str,
    task_data: dict,
    source_file: str,
    source_platform: Optional[str] = None,
) -> bool:
    """
    Import a single question into the database.

    Returns True if successful, False otherwise.
    """
    try:
        # Normalize question_type
        question_type = task_data['question_type']
        if question_type == 'multiple_choice':
            question_type = 'categorical'

        # Convert resolution to FLOAT
        resolution = task_data.get('resolution')
        if resolution is not None:
            if question_type == 'binary':
                # True → 1.0, False → 0.0, "yes"/"no" → 1.0/0.0
                if isinstance(resolution, bool):
                    resolution = 1.0 if resolution else 0.0
                elif isinstance(resolution, str):
                    resolution = 1.0 if resolution.lower() in ('yes', 'true', '1') else 0.0
            elif question_type == 'categorical':
                # Find index of resolution option
                options = task_data.get('options', [])
                if isinstance(resolution, str) and resolution in options:
                    resolution = float(options.index(resolution))
                elif isinstance(resolution, (int, float)):
                    resolution = float(resolution)
            elif question_type == 'numeric':
                resolution = float(resolution)

        # Extract metadata
        metadata = task_data.get('metadata', {})

        # Parse timestamps
        published_time = task_data.get('published_time')
        if published_time and isinstance(published_time, str):
            published_time = datetime.fromisoformat(published_time.replace('Z', '+00:00'))

        close_time = task_data.get('close_time')
        if close_time and isinstance(close_time, str):
            close_time = datetime.fromisoformat(close_time.replace('Z', '+00:00'))

        # Platform detection
        if not source_platform:
            source_platform = task_data.get('task_type') or task_data.get('source_platform')

        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {table_name} (
                    task_id, source_file, source_platform,
                    question_text, question_type,
                    lower_bound, upper_bound, open_lower_bound, open_upper_bound,
                    options, resolution, metadata,
                    published_time, close_time, source_url
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                ON CONFLICT (task_id) DO UPDATE SET
                    source_file = EXCLUDED.source_file,
                    source_platform = EXCLUDED.source_platform,
                    question_text = EXCLUDED.question_text,
                    question_type = EXCLUDED.question_type,
                    lower_bound = EXCLUDED.lower_bound,
                    upper_bound = EXCLUDED.upper_bound,
                    open_lower_bound = EXCLUDED.open_lower_bound,
                    open_upper_bound = EXCLUDED.open_upper_bound,
                    options = EXCLUDED.options,
                    resolution = EXCLUDED.resolution,
                    metadata = EXCLUDED.metadata,
                    published_time = EXCLUDED.published_time,
                    close_time = EXCLUDED.close_time,
                    source_url = EXCLUDED.source_url
                """,
                task_data['task_id'],
                source_file,
                source_platform,
                task_data['question_text'],
                question_type,
                task_data.get('lower_bound'),
                task_data.get('upper_bound'),
                task_data.get('open_lower_bound', False),
                task_data.get('open_upper_bound', False),
                json.dumps(task_data.get('options')) if task_data.get('options') else None,
                resolution,
                json.dumps(metadata),
                published_time,
                close_time,
                task_data.get('url'),
            )
        return True
    except Exception as e:
        print(f"  ✗ Failed to import {task_data.get('task_id', 'unknown')}: {e}")
        return False


async def import_jsonl_file(jsonl_path: Path, platform: Optional[str] = None):
    """Import all questions from a JSONL file."""
    from src.db.neon import get_db_pool, get_table_name

    pool = await get_db_pool()
    if not pool:
        print("✗ Failed to connect to database")
        return False

    table_name = get_table_name("questions")

    # Get relative path if possible
    try:
        # Resolve to absolute path first, then get relative to cwd
        abs_path = jsonl_path.resolve()
        source_file = str(abs_path.relative_to(Path.cwd().resolve()))
    except ValueError:
        # Fallback to string representation
        source_file = str(jsonl_path)

    print(f"\nImporting from: {source_file}")
    print(f"Target table: {table_name}")

    imported = 0
    failed = 0

    with open(jsonl_path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            try:
                task_data = json.loads(line)
                success = await import_question(
                    pool,
                    table_name,
                    task_data,
                    source_file,
                    platform,
                )
                if success:
                    imported += 1
                    print(f"  ✓ {task_data['task_id']}")
                else:
                    failed += 1
            except json.JSONDecodeError as e:
                print(f"  ✗ Line {line_num}: Invalid JSON - {e}")
                failed += 1
            except Exception as e:
                print(f"  ✗ Line {line_num}: {e}")
                failed += 1

    print(f"\n{imported} imported, {failed} failed")
    return failed == 0


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Import benchmark questions into database")
    parser.add_argument(
        'jsonl_files',
        nargs='+',
        type=Path,
        help='JSONL file(s) to import'
    )
    parser.add_argument(
        '--platform',
        help='Platform name (kalshi, metaculus, news_casting, etc.)'
    )
    args = parser.parse_args()

    from src.db.neon import close_db_pool

    all_success = True
    for jsonl_path in args.jsonl_files:
        if not jsonl_path.exists():
            print(f"✗ File not found: {jsonl_path}")
            all_success = False
            continue

        success = await import_jsonl_file(jsonl_path, args.platform)
        if not success:
            all_success = False

    await close_db_pool()

    if not all_success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
