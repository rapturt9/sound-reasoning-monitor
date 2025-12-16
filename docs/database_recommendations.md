# Database Schema Improvements

## Current Status ✅

The database is working correctly and tracking:
- ✅ Time per forecast (`duration_seconds`)
- ✅ Cost per forecast (`cost_usd`)
- ✅ Tokens per forecast (`total_tokens`)
- ✅ Time per benchmark run (`total_duration_seconds`)
- ✅ Cost per benchmark run (`total_cost_usd`)

## Recommended Improvements

### 1. **Add Trajectory Storage to Forecasts Table**

**Problem:** Currently, `forecast_sessions` stores trajectories separately from forecasts, creating an unnecessary join.

**Solution:** Add trajectory columns directly to `forecasts` table:

```sql
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS trajectory_jsonl TEXT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS subagent_trajectories JSONB;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS session_id TEXT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS num_monitor_iterations INTEGER;
```

**Benefits:**
- Single query to get forecast + trajectory
- Simpler data model
- Easier to archive old forecasts with full context

### 2. **Add Question Metadata to Forecasts for Faster Queries**

**Problem:** Need to join to `questions` table to filter by question type, platform, etc.

**Solution:** Denormalize key question fields into forecasts:

```sql
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS question_type TEXT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS source_platform TEXT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS resolution FLOAT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS close_time TIMESTAMPTZ;
```

**Benefits:**
- Fast filtering without joins
- Self-contained forecast records
- Easier data export/archival

### 3. **Add Performance Indexes**

**Current indexes are good, but add these for common query patterns:**

```sql
-- Filter by question type + model
CREATE INDEX IF NOT EXISTS idx_forecasts_dev_type_model
  ON forecasts_dev(question_type, model);

-- Filter by date range
CREATE INDEX IF NOT EXISTS idx_forecasts_dev_created
  ON forecasts_dev(created_at DESC);

-- Filter by score (for leaderboards)
CREATE INDEX IF NOT EXISTS idx_forecasts_dev_score_desc
  ON forecasts_dev(score DESC NULLS LAST);

-- Filter by benchmark run + question (for analysis)
CREATE INDEX IF NOT EXISTS idx_forecasts_dev_run_question
  ON forecasts_dev(benchmark_run_id, question_id);
```

### 4. **Add Computed Score Metrics**

**Problem:** Need to compute percentiles, rankings, and calibration metrics with complex queries.

**Solution:** Add materialized view for analytics:

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS forecast_analytics_dev AS
SELECT
    f.forecast_id,
    f.model,
    f.question_type,
    f.score,
    f.cost_usd,
    f.duration_seconds,
    -- Percentile ranking by model
    PERCENT_RANK() OVER (PARTITION BY f.model ORDER BY f.score) as score_percentile,
    -- Average score by model
    AVG(f.score) OVER (PARTITION BY f.model) as model_avg_score,
    -- Cost per point
    CASE WHEN f.score > 0 THEN f.cost_usd / f.score ELSE NULL END as cost_per_point,
    -- Efficiency (score per second)
    CASE WHEN f.duration_seconds > 0 THEN f.score / f.duration_seconds ELSE NULL END as score_per_second
FROM forecasts_dev f
WHERE f.score IS NOT NULL;

-- Refresh after new forecasts
-- REFRESH MATERIALIZED VIEW forecast_analytics_dev;
```

### 5. **Add Monitor Critique Summary to Forecasts**

**Problem:** Monitor critiques are in separate table, need join to analyze.

**Solution:** Add summary columns to forecasts:

```sql
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS num_monitor_rejections INTEGER DEFAULT 0;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS final_monitor_action TEXT;
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS monitor_critique_summary TEXT;
```

**Benefits:**
- Quick filtering of forecasts by monitor behavior
- Easy analysis of monitor effectiveness
- Self-contained forecast records

### 6. **Add Git Context for Better Reproducibility**

**Problem:** Only storing commit_hash, but need more context for reproducibility.

**Solution:** Add git metadata:

```sql
ALTER TABLE benchmark_runs_dev ADD COLUMN IF NOT EXISTS git_branch TEXT;
ALTER TABLE benchmark_runs_dev ADD COLUMN IF NOT EXISTS git_dirty BOOLEAN;
ALTER TABLE benchmark_runs_dev ADD COLUMN IF NOT EXISTS git_diff_stat TEXT;
```

**Implementation:**
```python
def get_git_context():
    """Get comprehensive git context for reproducibility."""
    return {
        'commit_hash': get_git_commit(),
        'branch': subprocess.run(['git', 'branch', '--show-current'],
                                capture_output=True, text=True).stdout.strip(),
        'dirty': subprocess.run(['git', 'status', '--porcelain'],
                               capture_output=True, text=True).stdout != '',
        'diff_stat': subprocess.run(['git', 'diff', '--stat'],
                                   capture_output=True, text=True).stdout.strip()[:500]
    }
```

### 7. **Add Question Resolution Evidence**

**Problem:** `questions` table has `resolution` but no evidence/source.

**Solution:** Already in schema! Just need to populate:

```sql
-- Add resolution evidence when importing questions
UPDATE questions_dev
SET resolution_evidence = $evidence,
    resolved_at = $resolved_timestamp
WHERE task_id = $task_id;
```

### 8. **Simplify forecast_sessions → forecasts Relationship**

**Problem:** `forecast_sessions` is redundant if we add trajectory to forecasts.

**Solution:**
1. Add trajectory columns to `forecasts` (see #1)
2. Deprecate `forecast_sessions` table after migration
3. Keep `monitor_critiques` for detailed analysis

**Migration:**
```python
# Copy data from forecast_sessions to forecasts
UPDATE forecasts_dev f
SET
    trajectory_jsonl = fs.main_conversation_jsonl,
    subagent_trajectories = fs.subagent_jsonls,
    session_id = fs.session_id,
    num_monitor_iterations = fs.num_monitor_critiques
FROM forecast_sessions_dev fs
WHERE f.forecast_id = fs.forecast_id;
```

## Priority Implementation Order

**Phase 1 (Immediate):**
1. Add trajectory columns to forecasts (#1)
2. Add performance indexes (#3)
3. Add question metadata to forecasts (#2)

**Phase 2 (Soon):**
4. Add git context (#6)
5. Add monitor summary columns (#5)
6. Migrate from forecast_sessions (#8)

**Phase 3 (Later):**
7. Add materialized view for analytics (#4)
8. Populate resolution evidence (#7)

## Example Queries After Improvements

**Get all forecasts for a benchmark run with full context (no joins):**
```sql
SELECT
    forecast_id, question_task_id, question_type,
    prediction, score,
    duration_seconds, cost_usd, total_tokens,
    trajectory_jsonl, num_monitor_iterations,
    model, commit_hash
FROM forecasts_dev
WHERE benchmark_run_id = $run_id
ORDER BY created_at;
```

**Leaderboard by model (using materialized view):**
```sql
SELECT
    model,
    COUNT(*) as total_forecasts,
    AVG(score) as avg_score,
    AVG(cost_usd) as avg_cost,
    AVG(duration_seconds) as avg_duration,
    AVG(cost_per_point) as avg_cost_per_point
FROM forecast_analytics_dev
GROUP BY model
ORDER BY avg_score DESC;
```

**Find best/worst forecasts by model:**
```sql
SELECT
    question_task_id, score, cost_usd,
    num_monitor_rejections, final_monitor_action
FROM forecasts_dev
WHERE model = 'haiku' AND score IS NOT NULL
ORDER BY score DESC
LIMIT 10;
```

## Storage Optimization

**Archive old trajectories to S3 after 90 days:**

```python
async def archive_old_trajectories():
    """Move old trajectory data to S3, keep metadata in DB."""
    # Find large trajectories > 90 days old
    old_forecasts = await conn.fetch("""
        SELECT forecast_id, trajectory_jsonl
        FROM forecasts_dev
        WHERE created_at < NOW() - INTERVAL '90 days'
          AND trajectory_jsonl IS NOT NULL
          AND trajectory_jsonl_s3_uri IS NULL
    """)

    for forecast in old_forecasts:
        # Upload to S3
        s3_uri = upload_to_s3(forecast['trajectory_jsonl'])

        # Update DB to point to S3, clear local storage
        await conn.execute("""
            UPDATE forecasts_dev
            SET trajectory_jsonl_s3_uri = $1,
                trajectory_jsonl = NULL  -- Clear to save space
            WHERE forecast_id = $2
        """, s3_uri, forecast['forecast_id'])
```

Add column:
```sql
ALTER TABLE forecasts_dev ADD COLUMN IF NOT EXISTS trajectory_jsonl_s3_uri TEXT;
```

## Summary

**Current Schema: Good foundation ✅**
- Normalized structure
- Clear lineage
- Immutable records
- Time/cost tracking

**Recommended Improvements: Make it great 🚀**
- Denormalize for performance
- Add analytics views
- Better reproducibility tracking
- Storage optimization for scale
