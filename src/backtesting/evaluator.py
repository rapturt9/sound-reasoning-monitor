"""
Shared evaluation loop for all forecasting platforms.

Platform-agnostic evaluation that works for:
- Metaculus (single or multi-question)
- Kalshi (multi-question: end/high/low per market)
- Earnings (binary beat/miss)

Core principle: Everything operates on Question or Dict[str, Question].
"""

import asyncio
import time
from pathlib import Path
from typing import Union, Dict, List, Optional, Any
from datetime import datetime

from forecasting_tools import MetaculusQuestion

from .models import QuestionResult, EvaluationResults
from .utils import extract_metadata_from_result, copy_agent_artifacts, TeeLogger
from ..agents.orchestrator import ForecasterAgent


async def evaluate_question(
    question: Union[MetaculusQuestion, Dict[str, MetaculusQuestion]],
    question_id: str,
    agent: ForecasterAgent,
    platform: str,
    dry_run: bool = False,
    use_date_cutoff: bool = False,
    log_dir: Optional[Path] = None,
    metaculus_client: Optional[Any] = None,
) -> Union[QuestionResult, List[QuestionResult]]:
    """
    Evaluate a single question or multi-question dict.

    Args:
        question: MetaculusQuestion or Dict[str, MetaculusQuestion]
        question_id: Base ID for this question (e.g., "q1", "market_SPY")
        agent: ForecasterAgent instance
        platform: Platform name ("metaculus", "kalshi", "earnings")
        dry_run: If True, skip API submission
        use_date_cutoff: If True, enforce date cutoff for backtesting
        log_dir: Optional directory to save logs
        metaculus_client: Optional client for Metaculus API submission

    Returns:
        QuestionResult for single question, or List[QuestionResult] for multi-question
    """
    is_multi = isinstance(question, dict)

    # Time the forecast
    start_time = time.time()

    # Run agent
    try:
        result = await agent.run(
            question=question,
            use_date_cutoff=use_date_cutoff,
            metaculus_client=metaculus_client,
            dry_run=dry_run,
        )
    except Exception as e:
        # Return error result
        error_result = QuestionResult(
            question_id=question_id,
            platform=platform,
            question_type="unknown",
            bot_prediction=0.0,
            bot_score=float('inf'),
            error=str(e),
        )
        return error_result if not is_multi else [error_result]

    forecast_time = time.time() - start_time

    # Extract results for each question
    if is_multi:
        # Multi-question: create QuestionResult for each sub-question
        results = []
        for qid, q in question.items():
            full_qid = f"{question_id}_{qid}"  # e.g., "market_SPY_end"
            metadata = extract_metadata_from_result(result, qid)

            # Get prediction from result
            prediction = getattr(result, qid, {}).get("probability", 0.0)

            q_result = QuestionResult(
                question_id=full_qid,
                platform=platform,
                question_type=_get_question_type(q),
                question_text=q.question_text,
                bot_prediction=prediction,
                bot_score=0.0,  # Will be computed after resolution
                forecast_time_seconds=forecast_time / len(question),  # Divide time among questions
                **metadata,
            )

            # Copy artifacts if log_dir provided
            if log_dir and metadata.get("output_dir"):
                copy_agent_artifacts(
                    Path(metadata["output_dir"]),
                    log_dir / full_qid,
                    qid,
                )

            results.append(q_result)

        return results
    else:
        # Single question
        metadata = extract_metadata_from_result(result, "default")

        # Get prediction
        if hasattr(result, 'probability'):
            prediction = result.probability
        elif hasattr(result, 'percentiles'):
            prediction = result.percentiles
        elif hasattr(result, 'options'):
            prediction = result.options
        else:
            prediction = 0.0

        q_result = QuestionResult(
            question_id=question_id,
            platform=platform,
            question_type=_get_question_type(question),
            question_text=question.question_text,
            bot_prediction=prediction,
            bot_score=0.0,  # Will be computed after resolution
            forecast_time_seconds=forecast_time,
            **metadata,
        )

        # Copy artifacts
        if log_dir and metadata.get("output_dir"):
            copy_agent_artifacts(
                Path(metadata["output_dir"]),
                log_dir / question_id,
                "default",
            )

        return q_result


async def run_evaluation(
    questions: List[Union[MetaculusQuestion, Dict[str, MetaculusQuestion]]],
    model: str,
    monitor_model: str,
    platform: str,
    log_dir: Optional[Path] = None,
    dry_run: bool = False,
    use_date_cutoff: bool = True,
    parallel: bool = False,
    max_parallel: int = 3,
    **agent_kwargs,
) -> EvaluationResults:
    """
    Run evaluation with optional parallel processing.

    Args:
        questions: List of questions (each can be single or multi-question dict)
        model: Model name for forecaster
        monitor_model: Model name for reasoning monitor
        platform: Platform name ("metaculus", "kalshi", "earnings")
        log_dir: Optional directory to save logs
        dry_run: If True, skip API submission
        use_date_cutoff: If True, enforce date cutoff for backtesting
        parallel: If True, run questions in parallel
        max_parallel: Maximum parallel tasks
        **agent_kwargs: Additional kwargs for ForecasterAgent

    Returns:
        EvaluationResults with all question results
    """
    start_time = time.time()
    results_list: List[QuestionResult] = []

    # Create agent
    agent = ForecasterAgent(
        model=model,
        monitor_model=monitor_model,
        **agent_kwargs,
    )

    # Set up logging if log_dir provided
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "evaluation.log"
    else:
        log_file = None

    async def evaluate_with_logging(idx: int, q: Union[MetaculusQuestion, Dict[str, MetaculusQuestion]]):
        """Evaluate a question with logging."""
        qid = f"q{idx}"

        if log_file:
            with TeeLogger(log_file):
                print(f"\n{'='*80}")
                print(f"Evaluating question {idx+1}/{len(questions)}: {qid}")
                print(f"{'='*80}")
                result = await evaluate_question(
                    question=q,
                    question_id=qid,
                    agent=agent,
                    platform=platform,
                    dry_run=dry_run,
                    use_date_cutoff=use_date_cutoff,
                    log_dir=log_dir,
                )
        else:
            print(f"\nEvaluating question {idx+1}/{len(questions)}: {qid}")
            result = await evaluate_question(
                question=q,
                question_id=qid,
                agent=agent,
                platform=platform,
                dry_run=dry_run,
                use_date_cutoff=use_date_cutoff,
                log_dir=log_dir,
            )

        return result

    # Run evaluations
    if parallel:
        # Parallel processing with semaphore
        semaphore = asyncio.Semaphore(max_parallel)

        async def evaluate_with_semaphore(idx, q):
            async with semaphore:
                return await evaluate_with_logging(idx, q)

        tasks = [evaluate_with_semaphore(i, q) for i, q in enumerate(questions)]
        results = await asyncio.gather(*tasks)

        # Flatten results (each result can be single or list)
        for r in results:
            if isinstance(r, list):
                results_list.extend(r)
            else:
                results_list.append(r)
    else:
        # Sequential processing
        for idx, q in enumerate(questions):
            result = await evaluate_with_logging(idx, q)

            if isinstance(result, list):
                results_list.extend(result)
            else:
                results_list.append(result)

    total_time = time.time() - start_time

    # Create evaluation results
    eval_results = EvaluationResults(
        platform=platform,
        model=model,
        monitor_model=monitor_model,
        results=results_list,
        total_time_seconds=total_time,
    )

    # Compute aggregate stats
    eval_results.compute_stats()

    return eval_results


def _get_question_type(question: MetaculusQuestion) -> str:
    """Get question type string from question object."""
    from forecasting_tools import BinaryQuestion, NumericQuestion, MultipleChoiceQuestion
    from forecasting_tools.data_models.questions import DiscreteQuestion

    if isinstance(question, BinaryQuestion):
        return "binary"
    elif isinstance(question, (NumericQuestion, DiscreteQuestion)):
        return "numeric"
    elif isinstance(question, MultipleChoiceQuestion):
        return "multiple_choice"
    else:
        return "unknown"
