"""
JSONL benchmark loader with type-safe validation.

Loads standardized JSONL benchmarks and creates synthetic Question objects
compatible with existing evaluation framework. NO API calls during loading.
"""

import json
from pathlib import Path
from typing import List, Union, Dict, Optional
from datetime import datetime

from forecasting_tools import (
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
    MetaculusQuestion,
)

from .models import BenchmarkTask, SubQuestion


def load_benchmark(
    jsonl_path: Path,
    limit: Optional[int] = None,
    validate: bool = True,
) -> List[Union[MetaculusQuestion, Dict[str, MetaculusQuestion]]]:
    """
    Load benchmark from JSONL file with Pydantic validation.

    Args:
        jsonl_path: Path to JSONL benchmark file
        limit: Optional limit on number of tasks to load
        validate: If True, validate each line with Pydantic (recommended)

    Returns:
        List of Question objects or Dict[str, Question] for multi-question tasks
        Compatible with existing evaluator.run_evaluation()

    Raises:
        ValidationError: If JSONL has invalid format (when validate=True)
        FileNotFoundError: If jsonl_path doesn't exist

    Example:
        >>> questions = load_benchmark(Path("benchmarks/metaculus/minibench.jsonl"))
        >>> results = await run_evaluation(questions, model="sonnet", platform="metaculus")
    """
    if not jsonl_path.exists():
        raise FileNotFoundError(f"Benchmark file not found: {jsonl_path}")

    questions: List[Union[MetaculusQuestion, Dict[str, MetaculusQuestion]]] = []

    with open(jsonl_path, 'r') as f:
        for i, line in enumerate(f, 1):
            if limit and i > limit:
                break

            # Parse JSON
            try:
                task_dict = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON on line {i}: {e}")

            # Validate with Pydantic
            if validate:
                try:
                    task = BenchmarkTask(**task_dict)
                except Exception as e:
                    raise ValueError(f"Validation failed on line {i}: {e}")
            else:
                task = task_dict  # Skip validation (faster but risky)

            # Convert to Question object
            if isinstance(task, BenchmarkTask):
                task_dict = task.model_dump()  # Convert back to dict for helper

            questions.append(_create_single_question(task_dict))

    return questions


def _create_single_question(task: dict) -> MetaculusQuestion:
    """
    Create synthetic Question object from JSONL task data.

    NO API calls - creates object from embedded data.
    Resolution embedded in api_json for compatibility with existing scoring.
    """
    # Convert string question_id to integer ID (use hash for compatibility)
    question_id_str = task['question_id']
    question_id = abs(hash(question_id_str)) % (10**9)  # Keep within reasonable int range

    # Common fields for all types
    common_fields = {
        "id_of_question": question_id,
        "question_text": task['question_text'],
        "page_url": task['metadata'].get('url', ''),
    }

    # Embed resolution in api_json (for scorer compatibility)
    # Also store original question_id and connections for database logging
    common_fields["api_json"] = {
        'question': {
            'resolution': task.get('resolution'),
            'question_id': question_id_str,  # Store original TEXT question_id
            'task': task.get('task'),  # Store task name
            'connections': task.get('connections'),  # Store connections for grouping
        }
    }

    # Add start_time as published_time if available
    if task.get('start_time'):
        try:
            common_fields["published_time"] = datetime.fromisoformat(
                task['start_time'].replace('Z', '+00:00')
            )
        except (ValueError, AttributeError):
            pass  # Skip if invalid format

    # Create type-specific Question object
    if task['question_type'] == 'binary':
        return BinaryQuestion(**common_fields)

    elif task['question_type'] == 'numeric':
        return NumericQuestion(
            **common_fields,
            lower_bound=task['lower_bound'],
            upper_bound=task['upper_bound'],
            open_lower_bound=task.get('open_lower_bound', False),
            open_upper_bound=task.get('open_upper_bound', False),
        )

    elif task['question_type'] == 'categorical':
        return MultipleChoiceQuestion(
            **common_fields,
            options=task['options'],
        )

    else:
        raise ValueError(f"Unknown question_type: {task['question_type']}")


def group_by_connections(
    questions: List[Union[MetaculusQuestion, Dict[str, MetaculusQuestion]]]
) -> List[Dict[str, MetaculusQuestion]]:
    """
    Group connected questions together for joint evaluation.

    Args:
        questions: List of Question objects with api_json.question.connections

    Returns:
        List of dicts mapping connection_type → Question
        Example: [
            {
                "pred_final": BinaryQuestion(...),
                "next_week_high": NumericQuestion(...),
                "next_week_low": NumericQuestion(...)
            },
            ...
        ]

    Usage:
        >>> questions = load_benchmark(Path("benchmarks/kalshi/resolved_v3.jsonl"))
        >>> groups = group_by_connections(questions)
        >>> for group in groups:
        >>>     # Each group has 3 connected questions or 1 standalone question
        >>>     results = await evaluate_connected_questions(group)
    """
    groups = {}

    for q in questions:
        # Handle already-grouped questions (Dict[str, Question])
        if isinstance(q, dict):
            # Already a multi-question dict (e.g., from legacy Kalshi format)
            # Just pass through as-is
            # Use first question's ID as group key
            first_question = next(iter(q.values()))
            question_id = first_question.api_json.get('question', {}).get('question_id', str(id(q)))
            groups[question_id] = q
            continue

        # Handle individual Question objects
        # Extract connections from api_json
        connections = q.api_json.get('question', {}).get('connections', {})

        if not connections:
            # Standalone question - create single-item group
            question_id = q.api_json.get('question', {}).get('question_id')
            groups[question_id] = {question_id: q}
            continue

        # Connected question - find or create group
        # Group by the SET of all connected IDs (including self)
        question_id = q.api_json.get('question', {}).get('question_id')
        connected_ids = set(connections.values())
        connected_ids.add(question_id)  # Include self in the set
        group_key = frozenset(connected_ids)

        if group_key not in groups:
            groups[group_key] = {}

        # Use question_id as the key (simple and direct)
        groups[group_key][question_id] = q

    return list(groups.values())


def validate_jsonl_file(jsonl_path: Path) -> tuple[int, list[str]]:
    """
    Validate JSONL file without loading into memory.

    Returns:
        (valid_count, error_messages)

    Example:
        >>> valid, errors = validate_jsonl_file(Path("benchmarks/metaculus/minibench.jsonl"))
        >>> if errors:
        >>>     for err in errors:
        >>>         print(err)
    """
    valid_count = 0
    errors = []

    with open(jsonl_path) as f:
        for i, line in enumerate(f, 1):
            try:
                task_dict = json.loads(line)
                BenchmarkTask(**task_dict)  # Validate with Pydantic
                valid_count += 1
            except Exception as e:
                errors.append(f"Line {i}: {e}")

    return valid_count, errors
