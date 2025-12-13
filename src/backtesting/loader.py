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

            # Convert to Question object(s)
            if isinstance(task, BenchmarkTask):
                task_dict = task.model_dump()  # Convert back to dict for helper

            if task_dict['question_type'] == 'multi':
                questions.append(_create_multi_questions(task_dict))
            else:
                questions.append(_create_single_question(task_dict))

    return questions


def _create_single_question(task: dict) -> MetaculusQuestion:
    """
    Create synthetic Question object from JSONL task data.

    NO API calls - creates object from embedded data.
    Resolution embedded in api_json for compatibility with existing scoring.
    """
    # Common fields for all types
    # Extract numeric ID from task_id (e.g., "metaculus_50001" -> 50001)
    task_id = task['task_id']
    try:
        # Try to extract numeric part after underscore
        numeric_id = int(task_id.split('_')[-1])
    except (ValueError, IndexError):
        # Use hash of string as fallback for non-numeric IDs
        numeric_id = abs(hash(task_id)) % 10000000

    common_fields = {
        "id_of_question": numeric_id,
        "question_text": task['question_text'],
        "page_url": task.get('url', ''),
    }

    # Embed resolution in api_json (for scorer compatibility)
    common_fields["api_json"] = {
        'question': {'resolution': task['resolution']}
    }

    # Add published_time if available
    if task.get('published_time'):
        try:
            common_fields["published_time"] = datetime.fromisoformat(
                task['published_time'].replace('Z', '+00:00')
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

    elif task['question_type'] == 'multiple_choice':
        return MultipleChoiceQuestion(
            **common_fields,
            options=task['options'],
        )

    else:
        raise ValueError(f"Unknown question_type: {task['question_type']}")


def _create_multi_questions(task: dict) -> Dict[str, MetaculusQuestion]:
    """
    Create Dict[str, Question] for multi-question tasks.

    Used for Kalshi (end/high/low) and Earnings (q1/q2/q3) scenarios.
    Returns dict compatible with existing evaluator.
    """
    questions_dict: Dict[str, MetaculusQuestion] = {}

    for qid, qdata in task['questions'].items():
        # Extract numeric ID from task_id
        task_id_str = task['task_id']
        try:
            base_id = int(task_id_str.split('_')[-1])
        except (ValueError, IndexError):
            base_id = abs(hash(task_id_str)) % 10000000
        # Add offset for sub-question
        numeric_id = base_id * 10 + hash(qid) % 10

        # Common fields
        common_fields = {
            "id_of_question": numeric_id,
            "question_text": qdata['text'],
            "page_url": task.get('url', ''),
            "api_json": {'question': {'resolution': qdata['resolution']}},
        }

        # Add published_time if available
        if task.get('published_time'):
            try:
                common_fields["published_time"] = datetime.fromisoformat(
                    task['published_time'].replace('Z', '+00:00')
                )
            except (ValueError, AttributeError):
                pass

        # Create type-specific Question
        if qdata['type'] == 'binary':
            questions_dict[qid] = BinaryQuestion(**common_fields)

        elif qdata['type'] == 'numeric':
            questions_dict[qid] = NumericQuestion(
                **common_fields,
                lower_bound=qdata.get('lower_bound', 0),
                upper_bound=qdata.get('upper_bound', 100),
                open_lower_bound=qdata.get('open_lower_bound', False),
                open_upper_bound=qdata.get('open_upper_bound', False),
            )

        elif qdata['type'] == 'multiple_choice':
            questions_dict[qid] = MultipleChoiceQuestion(
                **common_fields,
                options=qdata.get('options', []),
            )

    return questions_dict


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
