"""
Utility functions for forecaster orchestrator.

These are pure utility functions with no dependencies on agent state.
"""

import re
from pathlib import Path
from datetime import datetime
from typing import Dict

from forecasting_tools import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion


def percentiles_to_cdf(percentiles: Dict[str, float], question: MetaculusQuestion) -> list[float]:
    """
    Convert percentile values to CDF format for Metaculus API.

    Uses forecasting-tools NumericDistribution for proper CDF generation that:
    - Ensures CDF increases by at least 5e-05 at every step
    - Handles open/closed bounds correctly (≤0.999 for open upper bound)
    - Generates exactly 201 points

    Args:
        percentiles: Dict mapping percentile strings ("1", "5", etc.) to values
        question: Question with lower_bound, upper_bound, open_lower_bound, open_upper_bound

    Returns:
        List of 201 floats representing CDF values (0.0 to 1.0)

    Raises:
        ValueError: If percentiles are invalid or conversion fails
    """
    from forecasting_tools import NumericDistribution
    from forecasting_tools.data_models.numeric_report import Percentile

    # Convert percentiles dict to Percentile objects
    percentile_objects = [
        Percentile(value=float(v), percentile=int(k) / 100.0)
        for k, v in sorted(percentiles.items(), key=lambda x: int(x[0]))
    ]

    # Create NumericDistribution from question properties
    dist = NumericDistribution.from_question(percentile_objects, question)

    # Get the 201-point CDF
    cdf_points = dist.get_cdf()

    # Extract just the percentile values (cumulative probabilities)
    cdf_values = [p.percentile for p in cdf_points]

    return cdf_values


def create_slug(question: MetaculusQuestion) -> str:
    """
    Create a filesystem-safe slug from question.

    Format: <question-text-slug>-<question-id>
    Example: "will-ai-achieve-agi-12345"

    Args:
        question: Question to create slug from

    Returns:
        Filesystem-safe slug string
    """
    url = question.page_url or ""
    id_match = re.search(r"/questions/(\d+)", url)
    question_id = id_match.group(1) if id_match else str(question.id_of_question)

    text_slug = re.sub(r"[^a-z0-9]+", "-", question.question_text.lower())[:50]
    text_slug = text_slug.strip("-")

    return f"{text_slug}-{question_id}"


def create_output_dir(question: MetaculusQuestion, research_dir: Path) -> Path:
    """
    Create timestamped output directory for forecast.

    Structure:
    research/questions/<slug>/<timestamp>/
    ├── research/
    ├── analysis/
    ├── critique/
    └── forecast/

    Args:
        question: Question being forecasted
        research_dir: Base research directory (e.g., Path("research/questions"))

    Returns:
        Path to created output directory
    """
    slug = create_slug(question)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    output_dir = research_dir / slug / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create subdirectories for each subagent
    (output_dir / "research").mkdir(exist_ok=True)
    (output_dir / "analysis").mkdir(exist_ok=True)
    (output_dir / "critique").mkdir(exist_ok=True)
    (output_dir / "forecast").mkdir(exist_ok=True)

    return output_dir


def format_question_details(question: MetaculusQuestion) -> str:
    """
    Format question details for agent prompt.

    Creates a markdown section with:
    - Question text and URL
    - Question type (binary, numeric, multiple choice)
    - Type-specific parameters (bounds, options, etc.)
    - Community prediction (if available)
    - Resolution criteria and fine print

    Args:
        question: Question to format

    Returns:
        Formatted markdown string
    """
    sections = []

    # Basic info
    sections.append(f"**Question**: {question.question_text}")
    sections.append(f"**URL**: {question.page_url}")
    sections.append(f"**Question ID**: {question.id_of_question}")

    # Question type and type-specific details
    if isinstance(question, BinaryQuestion):
        sections.append("**Type**: Binary (Yes/No)")
        if question.community_prediction_at_access_time:
            sections.append(f"**Community Prediction**: {question.community_prediction_at_access_time:.1%}")

    elif isinstance(question, DiscreteQuestion):
        sections.append("**Type**: Discrete (integer values)")
        lower = question.lower_bound
        upper = question.upper_bound
        range_size = upper - lower
        sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
        sections.append(f"**Lower Bound**: {lower} ({'open - can go below' if getattr(question, 'open_lower_bound', False) else 'closed'})")
        sections.append(f"**Upper Bound**: {upper} ({'open - can exceed' if getattr(question, 'open_upper_bound', False) else 'closed'})")
        if hasattr(question, 'unit_of_measure') and question.unit_of_measure:
            sections.append(f"**Units**: {question.unit_of_measure}")
        sections.append(f"\n**Distribution Guidance**: Create a smooth distribution. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")

    elif isinstance(question, NumericQuestion):
        sections.append("**Type**: Numeric")
        lower = question.lower_bound
        upper = question.upper_bound
        range_size = upper - lower
        sections.append(f"**Range**: [{lower}, {upper}] ({range_size} unit range)")
        sections.append(f"**Lower Bound**: {lower} ({'OPEN - values can go below' if question.open_lower_bound else 'CLOSED - values must be ≥ this'})")
        sections.append(f"**Upper Bound**: {upper} ({'OPEN - values can exceed' if question.open_upper_bound else 'CLOSED - values must be ≤ this'})")
        if question.unit_of_measure:
            sections.append(f"**Units**: {question.unit_of_measure}")
        sections.append(f"\n**Distribution Guidance**: Create a smooth distribution across this range. Don't cluster all probability in a narrow band. A reasonable 10th-90th spread might be ~{range_size*0.3:.0f}-{range_size*0.5:.0f} units depending on your uncertainty.")

    elif isinstance(question, MultipleChoiceQuestion):
        sections.append("**Type**: Multiple Choice")
        sections.append("**Options**:")
        for opt in question.options:
            sections.append(f"  - {opt}")

    # Background and resolution criteria
    if hasattr(question, 'background_info') and question.background_info:
        sections.append(f"\n**Background**:\n{question.background_info}")

    if question.resolution_criteria:
        sections.append(f"\n**Resolution Criteria**:\n{question.resolution_criteria}")

    # Fine print
    if question.fine_print:
        sections.append(f"\n**Fine Print**:\n{question.fine_print}")

    return "\n".join(sections)
