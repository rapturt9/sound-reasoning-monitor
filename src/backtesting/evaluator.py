"""
Shared evaluation loop for all forecasting platforms.

Platform-agnostic evaluation that works for:
- Metaculus (single or multi-question)
- Kalshi (multi-question: end/high/low per market)
- Earnings (binary beat/miss)
- Connected questions (binary + high + low in single session)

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
from .loader import group_by_connections
from ..agents.orchestrator import ForecasterAgent
from ..db.evaluation import save_forecast, save_forecast_session


async def _log_forecast_to_db(
    question: MetaculusQuestion,
    question_id: str,
    result: Any,
    metadata: Dict[str, Any],
    prediction: Any,
    forecast_time: float,
    model: Optional[str],
    monitor_model: Optional[str],
    commit_hash: Optional[str],
    benchmark_run_id: str,
    agent: ForecasterAgent,
):
    """Helper to log forecast and session to database."""
    try:
        # Extract original question_id from api_json (stored during load)
        question_task_id = None
        if hasattr(question, 'api_json') and 'question' in question.api_json:
            question_task_id = question.api_json['question'].get('question_id')

        if not question_task_id:
            # Fallback to URL or question_id
            question_task_id = getattr(question, 'page_url', '').split('/')[-1] or question_id

        # Build prediction dict based on type
        if isinstance(prediction, dict):
            prediction_dict = prediction
            prediction_type = "distribution"
        elif isinstance(prediction, float):
            prediction_dict = {"probability": prediction}
            prediction_type = "binary"
        else:
            prediction_dict = {"value": prediction}
            prediction_type = "unknown"

        # Extract tokens and cost from metadata
        total_tokens = (
            metadata.get("agent_input_tokens", 0) +
            metadata.get("agent_output_tokens", 0) +
            metadata.get("monitor_input_tokens", 0) +
            metadata.get("monitor_output_tokens", 0)
        )
        cost_usd = metadata.get("agent_cost_usd", 0.0) + metadata.get("monitor_cost_usd", 0.0)

        # Save forecast
        # Generate UUID from question_task_id for database compatibility
        import uuid as uuid_module
        question_uuid = str(uuid_module.uuid5(uuid_module.NAMESPACE_DNS, question_task_id))

        forecast_id = await save_forecast(
            question_id=question_uuid,  # UUID generated from question_task_id
            question_task_id=question_task_id,  # Original TEXT from JSONL
            prediction=prediction_dict,
            prediction_type=prediction_type,
            model=model or "unknown",
            benchmark_run_id=benchmark_run_id,
            commit_hash=commit_hash,
            duration_seconds=forecast_time,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            status='completed',
        )

        # Save session trajectory if agent has session data
        if hasattr(agent, 'session_id') and agent.session_id:
            # Read session file from disk
            conversation_jsonl = ""
            subagent_jsonls = {}

            try:
                from ..utils.checkpoints import find_session_directory

                project_dir = find_session_directory(agent.session_id)
                if project_dir:
                    # Read main session file
                    session_file = project_dir / f"{agent.session_id}.jsonl"
                    if session_file.exists():
                        conversation_jsonl = session_file.read_text()

                    # Read subagent session files (agent-*.jsonl)
                    for subagent_file in project_dir.glob("agent-*.jsonl"):
                        agent_id = subagent_file.stem  # "agent-abc123"
                        subagent_jsonls[agent_id] = subagent_file.read_text()
            except Exception as e:
                print(f"[DB] Warning: Failed to read session files: {e}")

            await save_forecast_session(
                session_id=agent.session_id,
                main_conversation_jsonl=conversation_jsonl,
                forecast_id=forecast_id,
                question_id=question_uuid,  # Same UUID as forecast
                benchmark_run_id=benchmark_run_id,
                subagent_jsonls=subagent_jsonls if subagent_jsonls else None,
                num_iterations=metadata.get("iteration_count", 0),
                num_monitor_critiques=metadata.get("iteration_count", 0),
                final_prediction=prediction_dict,
                model=model,
                monitor_model=monitor_model,
            )
    except Exception as e:
        # Don't fail evaluation if database logging fails
        print(f"[DB] Warning: Failed to log forecast to database: {e}")


async def evaluate_question(
    question: Union[MetaculusQuestion, Dict[str, MetaculusQuestion]],
    question_id: str,
    agent: ForecasterAgent,
    platform: str,
    dry_run: bool = False,
    use_date_cutoff: bool = False,
    log_dir: Optional[Path] = None,
    metaculus_client: Optional[Any] = None,
    commit_hash: Optional[str] = None,
    benchmark_run_id: Optional[str] = None,
    model: Optional[str] = None,
    monitor_model: Optional[str] = None,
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
            connection_group=None,
            connection_type=None,
            close_time=None,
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

            # Extract connection metadata from api_json
            connection_group = None
            connection_type = None
            close_time = None

            if hasattr(q, 'api_json') and q.api_json:
                question_data = q.api_json.get('question', {})

                # Extract connections (Kalshi/News Casting)
                connections = question_data.get('connections', {})
                if connections:
                    q_question_id = question_data.get('question_id', '')

                    # Determine connection type by checking which connection value matches this question_id
                    for conn_type, conn_id in connections.items():
                        if conn_id == q_question_id:
                            connection_type = conn_type
                            # Connection group is the shared prefix
                            connection_group = q_question_id.rsplit('_', maxsplit=1)[0]
                            break

                # Extract close_time for betting
                close_time = question_data.get('close_time')

            q_result = QuestionResult(
                question_id=full_qid,
                platform=platform,
                question_type=_get_question_type(q),
                question_text=q.question_text,
                bot_prediction=prediction,
                bot_score=0.0,  # Will be computed after resolution
                forecast_time_seconds=forecast_time / len(question),  # Divide time among questions
                connection_group=connection_group,
                connection_type=connection_type,
                close_time=close_time,
                **metadata,
            )

            # Copy artifacts if log_dir provided
            if log_dir and metadata.get("output_dir"):
                copy_agent_artifacts(
                    Path(metadata["output_dir"]),
                    log_dir / full_qid,
                    qid,
                )

            # Log to database if benchmark_run_id provided
            if benchmark_run_id:
                await _log_forecast_to_db(
                    question=q,
                    question_id=full_qid,
                    result=result,
                    metadata=metadata,
                    prediction=prediction,
                    forecast_time=forecast_time / len(question),
                    model=model,
                    monitor_model=monitor_model,
                    commit_hash=commit_hash,
                    benchmark_run_id=benchmark_run_id,
                    agent=agent,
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

        # Extract connection metadata from api_json
        connection_group = None
        connection_type = None
        close_time = None

        if hasattr(question, 'api_json') and question.api_json:
            question_data = question.api_json.get('question', {})

            # Extract connections (Kalshi/News Casting)
            connections = question_data.get('connections', {})
            if connections:
                q_question_id = question_data.get('question_id', '')

                # Determine connection type by checking which connection value matches this question_id
                for conn_type, conn_id in connections.items():
                    if conn_id == q_question_id:
                        connection_type = conn_type
                        # Connection group is the shared prefix
                        connection_group = q_question_id.rsplit('_', maxsplit=1)[0]
                        break

            # Extract close_time for betting
            close_time = question_data.get('close_time')

        q_result = QuestionResult(
            question_id=question_id,
            platform=platform,
            question_type=_get_question_type(question),
            question_text=question.question_text,
            bot_prediction=prediction,
            bot_score=0.0,  # Will be computed after resolution
            forecast_time_seconds=forecast_time,
            connection_group=connection_group,
            connection_type=connection_type,
            close_time=close_time,
            **metadata,
        )

        # Copy artifacts
        if log_dir and metadata.get("output_dir"):
            copy_agent_artifacts(
                Path(metadata["output_dir"]),
                log_dir / question_id,
                "default",
            )

        # Log to database if benchmark_run_id provided
        if benchmark_run_id:
            await _log_forecast_to_db(
                question=question,
                question_id=question_id,
                result=result,
                metadata=metadata,
                prediction=prediction,
                forecast_time=forecast_time,
                model=model,
                monitor_model=monitor_model,
                commit_hash=commit_hash,
                benchmark_run_id=benchmark_run_id,
                agent=agent,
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
    commit_hash: Optional[str] = None,
    benchmark_run_id: Optional[str] = None,
    **agent_kwargs,
) -> EvaluationResults:
    """
    Run evaluation with optional parallel processing.

    Automatically groups connected questions (with connections field) and evaluates
    them together in a single agent session. Standalone questions are evaluated
    individually.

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
        commit_hash: Optional git commit hash for reproducibility
        benchmark_run_id: Optional benchmark run ID for database linking
        **agent_kwargs: Additional kwargs for ForecasterAgent

    Returns:
        EvaluationResults with all question results
    """
    start_time = time.time()
    results_list: List[QuestionResult] = []

    # Group connected questions together
    # This converts questions into groups where each group is either:
    # - Dict[connection_type, Question] for connected questions (e.g., 3 questions)
    # - Dict[question_id, Question] for standalone questions (e.g., 1 question)
    question_groups = group_by_connections(questions)

    print(f"[Evaluator] Grouped {len(questions)} questions into {len(question_groups)} evaluation groups")
    if len(question_groups) < len(questions):
        print(f"[Evaluator] Running connected questions together (3x cost savings!)")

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
        """Evaluate a question group with logging."""
        qid = f"q{idx}"

        # Determine if this is a connected question group
        if isinstance(q, dict) and len(q) > 1:
            connection_types = list(q.keys())
            print(f"\n{'='*80}")
            print(f"Evaluating connected question group {idx+1}/{len(question_groups)}: {qid}")
            print(f"  Connection types: {connection_types}")
            print(f"  (All {len(q)} questions will be answered in a single agent session)")
            print(f"{'='*80}")
        else:
            print(f"\n{'='*80}")
            print(f"Evaluating question {idx+1}/{len(question_groups)}: {qid}")
            print(f"{'='*80}")

        if log_file:
            with TeeLogger(log_file):
                result = await evaluate_question(
                    question=q,
                    question_id=qid,
                    agent=agent,
                    platform=platform,
                    dry_run=dry_run,
                    use_date_cutoff=use_date_cutoff,
                    log_dir=log_dir,
                    commit_hash=commit_hash,
                    benchmark_run_id=benchmark_run_id,
                    model=model,
                    monitor_model=monitor_model,
                )
        else:
            result = await evaluate_question(
                question=q,
                question_id=qid,
                agent=agent,
                platform=platform,
                dry_run=dry_run,
                use_date_cutoff=use_date_cutoff,
                log_dir=log_dir,
                commit_hash=commit_hash,
                benchmark_run_id=benchmark_run_id,
                model=model,
                monitor_model=monitor_model,
            )

        return result

    # Run evaluations
    if parallel:
        # Parallel processing with semaphore
        semaphore = asyncio.Semaphore(max_parallel)

        async def evaluate_with_semaphore(idx, q):
            async with semaphore:
                return await evaluate_with_logging(idx, q)

        tasks = [evaluate_with_semaphore(i, q) for i, q in enumerate(question_groups)]
        results = await asyncio.gather(*tasks)

        # Flatten results (each result can be single or list)
        for r in results:
            if isinstance(r, list):
                results_list.extend(r)
            else:
                results_list.append(r)
    else:
        # Sequential processing
        for idx, q in enumerate(question_groups):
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
