"""
Pydantic models for database tables.

Ensures type-safe database operations and matches schema exactly.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class QuestionModel(BaseModel):
    """Matches questions table schema."""
    question_id: str
    task: str
    question_text: str
    question_type: str  # 'binary', 'numeric', 'categorical'

    # Type-specific fields (nullable)
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None
    open_lower_bound: Optional[bool] = False
    open_upper_bound: Optional[bool] = False
    step_size: Optional[float] = None
    options: Optional[List[str]] = None

    # Resolution
    resolution: Optional[float] = None
    resolution_evidence: Optional[str] = None
    resolution_time: Optional[datetime] = None

    # Timing
    start_time: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # Auto-generated (not provided during insert)
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BenchmarkRunModel(BaseModel):
    """Matches benchmark_runs table schema."""
    run_id: Optional[UUID] = None  # Auto-generated
    benchmark_file: str
    commit_hash: Optional[str] = None

    # Configuration
    model: str
    monitor_model: Optional[str] = None
    max_turns: Optional[int] = None
    monitor_max_iterations: Optional[int] = None
    question_limit: Optional[int] = None
    cli_command: Optional[str] = None
    config_json: Optional[Dict[str, Any]] = None

    # Results
    num_questions: Optional[int] = None
    num_completed: Optional[int] = None
    num_failed: Optional[int] = None
    avg_score: Optional[float] = None
    total_cost_usd: Optional[float] = None
    total_duration_seconds: Optional[float] = None

    # Status
    status: str = 'running'
    error_message: Optional[str] = None
    output_dir: Optional[str] = None

    # Timestamps (auto-generated)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ForecastModel(BaseModel):
    """Matches forecasts table schema."""
    forecast_id: Optional[UUID] = None  # Auto-generated
    question_id: Optional[UUID] = None
    question_task_id: Optional[str] = None
    benchmark_run_id: Optional[UUID] = None

    # Prediction
    prediction: Dict[str, Any]
    prediction_type: str

    # Score
    score: Optional[float] = None
    scoring_method: Optional[str] = None

    # Metadata
    model: str
    commit_hash: Optional[str] = None

    # Performance
    duration_seconds: Optional[float] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[float] = None

    # Status
    status: str = 'completed'
    error_message: Optional[str] = None

    # Auto-generated
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ForecastSessionModel(BaseModel):
    """Matches forecast_sessions table schema."""
    session_id: str
    forecast_id: Optional[UUID] = None
    question_id: Optional[UUID] = None
    benchmark_run_id: Optional[UUID] = None

    # Conversation
    main_conversation_jsonl: str
    subagent_jsonls: Optional[Dict[str, str]] = None

    # Summary stats
    num_iterations: Optional[int] = None
    num_monitor_critiques: Optional[int] = None
    final_prediction: Optional[Dict[str, Any]] = None

    # Metadata
    model: Optional[str] = None
    monitor_model: Optional[str] = None

    # Auto-generated
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class MonitorCritiqueModel(BaseModel):
    """Matches monitor_critiques table schema."""
    critique_id: Optional[UUID] = None  # Auto-generated
    session_id: str
    forecast_id: Optional[UUID] = None
    iteration: int

    # Critique
    critique_text: str
    proposed_forecast: Optional[Dict[str, Any]] = None
    action: Optional[str] = None

    # Metadata
    model: str
    duration_ms: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None

    # Auto-generated
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
