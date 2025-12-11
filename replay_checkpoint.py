#!/usr/bin/env python3
"""
Replay from a checkpoint with a different monitor prompt.

This script enables A/B testing of monitor prompt variants by forking
from saved checkpoints and continuing with different critique prompts.

Usage:
    # From local checkpoint file
    python replay_checkpoint.py \
        --checkpoint-dir research/questions/12345/2025-01-01/checkpoints/iter_2 \
        --prompt-variant adversarial

    # From database (works across machines)
    python replay_checkpoint.py \
        --from-db \
        --session-id 2c871e01-920d-43d0-babf-96d90a36b212 \
        --iteration 2 \
        --monitor-prompt "Focus heavily on base rates..."

    # List available checkpoints for a question
    python replay_checkpoint.py --list-checkpoints --question-id 12345

    # Run parallel A/B test with multiple variants
    python replay_checkpoint.py \
        --from-db \
        --session-id 2c871e01-... \
        --iteration 2 \
        --variants baseline,adversarial,base_rates

Examples:
    # Replay from iteration 2 with adversarial critique
    python replay_checkpoint.py --checkpoint-dir ./checkpoints/iter_2 --prompt-variant adversarial

    # Replay with custom prompt
    python replay_checkpoint.py --checkpoint-dir ./checkpoints/iter_2 \
        --monitor-prompt "Act as a skeptical reviewer. Challenge all assumptions."
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

# Ensure src is in path
sys.path.insert(0, str(Path(__file__).parent))


# Define prompt variants for easy selection
MONITOR_PROMPT_VARIANTS = {
    "baseline": None,  # Use default system prompt
    "base_rates": """You are a reasoning monitor for forecasting agents.

Focus heavily on BASE RATES and REFERENCE CLASSES in your review.

For every forecast, check:
- Did the agent establish appropriate base rates?
- What reference class did they use? Is it appropriate?
- Did they adjust properly from the base rate?
- Is there anchoring on the base rate without sufficient adjustment?
- Did they find historical frequencies for similar events?

If base rate analysis is missing or flawed, this is a CRITICAL issue.
Require the agent to:
1. Identify an appropriate reference class
2. Find the base rate for that class
3. List factors that adjust up/down from base rate
4. Show explicit calculation of adjustment

Be specific about what base rate data to find and how to use it.""",

    "adversarial": """You are a skeptical devil's advocate reviewing forecasts.

Your job is to find FLAWS in reasoning. Assume the forecast is wrong until proven right.

For each forecast, actively try to break the argument:
- What evidence would DISPROVE this forecast?
- What has the agent NOT considered?
- What assumptions are they making implicitly?
- Where are they overconfident? Where might they be wrong?
- What's the strongest counterargument?

Challenge everything. If you can't find flaws, the reasoning is probably sound.
If you find flaws, explain how to fix them.

Don't accept hand-wavy reasoning. Demand specifics and numbers.""",

    "calibration": """You are a calibration-focused monitor for forecasting agents.

Focus on UNCERTAINTY QUANTIFICATION and CALIBRATION:
- Is the confidence level justified by the evidence quality?
- Are error bars / confidence intervals appropriate?
- Is the agent accounting for unknown unknowns?
- Are they using precise probabilities when evidence only supports ranges?
- Would a well-calibrated forecaster be this confident?

Watch for:
- Overconfidence: high confidence with weak evidence
- Underconfidence: low confidence despite strong evidence
- False precision: e.g., "73.2%" when evidence only supports "70-80%"
- Missing uncertainty: not acknowledging what they don't know

Require explicit reasoning about uncertainty levels.""",

    "evidence_balance": """You are a monitor focused on EVIDENCE BALANCE.

Check that the agent has considered BOTH sides fairly:

1. DISCONFIRMING EVIDENCE
   - Did they actively seek evidence AGAINST their conclusion?
   - Did they consider scenarios where they'd be wrong?
   - Did they steelman the opposing view?

2. CONFIRMATION BIAS
   - Are they selectively citing supporting evidence?
   - Did they dismiss contradicting evidence without good reason?
   - Are they interpreting ambiguous evidence favorably?

3. EVIDENCE QUALITY
   - What's the strongest evidence FOR the forecast?
   - What's the strongest evidence AGAINST the forecast?
   - How does the evidence balance out?

Require a fair hearing of both sides before approving.""",
}


async def list_checkpoints_for_question(question_id: int) -> list[dict]:
    """List all checkpoints saved for a question in the database."""
    try:
        from src.db.neon import get_db_pool, list_checkpoints_for_question as db_list

        pool = await get_db_pool()
        if not pool:
            print("Database not available")
            return []

        return await db_list(question_id)
    except Exception as e:
        print(f"Error listing checkpoints: {e}")
        return []


async def load_checkpoint_from_db(session_id: str, iteration: int) -> dict | None:
    """Load a checkpoint from the database."""
    try:
        from src.db.neon import load_session_checkpoint
        return await load_session_checkpoint(session_id, iteration)
    except Exception as e:
        print(f"Error loading checkpoint from DB: {e}")
        return None


def load_checkpoint_from_file(checkpoint_dir: Path) -> dict:
    """Load a checkpoint from local files."""
    from src.utils.checkpoints import load_checkpoint_from_file as load_file
    checkpoint = load_file(checkpoint_dir)
    return {
        "session_id": checkpoint.session_id,
        "iteration": checkpoint.iteration,
        "timestamp": checkpoint.timestamp,
        "question_id": checkpoint.question_id,
        "forecast": checkpoint.forecast,
        "main_conversation_jsonl": checkpoint.main_conversation_jsonl,
        "subagent_jsonls": checkpoint.subagent_jsonls,
    }


async def restore_checkpoint_to_filesystem(checkpoint: dict) -> Path:
    """Restore checkpoint files to Claude's projects directory for replay."""
    from src.utils.checkpoints import restore_checkpoint_to_filesystem as restore_fs
    from src.utils.checkpoints import SessionCheckpoint

    # Convert dict to SessionCheckpoint
    sc = SessionCheckpoint(
        session_id=checkpoint["session_id"],
        iteration=checkpoint["iteration"],
        timestamp=checkpoint.get("timestamp", ""),
        question_id=checkpoint["question_id"],
        forecast=checkpoint["forecast"],
        main_conversation_jsonl=checkpoint["main_conversation_jsonl"],
        subagent_jsonls=checkpoint["subagent_jsonls"],
    )

    return await restore_fs(sc)


async def replay_from_checkpoint(
    checkpoint: dict,
    monitor_prompt: str | None = None,
    prompt_variant: str | None = None,
    max_turns: int = 10,
    output_dir: Path | None = None,
) -> dict:
    """
    Fork from a saved checkpoint and continue with different monitor prompt.

    Args:
        checkpoint: Checkpoint data dict
        monitor_prompt: Custom monitor system prompt (overrides variant)
        prompt_variant: Named prompt variant to use
        max_turns: Maximum conversation turns for the forked session
        output_dir: Directory to save replay results

    Returns:
        dict with replay results
    """
    from claude_agent_sdk import query, ClaudeAgentOptions, HookMatcher, ResultMessage
    from src.monitors.reasoning_monitor import ReasoningMonitor
    from src.clients.metaculus import MetaculusClient

    # Determine the monitor prompt to use
    if monitor_prompt:
        system_prompt_override = monitor_prompt
    elif prompt_variant and prompt_variant in MONITOR_PROMPT_VARIANTS:
        system_prompt_override = MONITOR_PROMPT_VARIANTS[prompt_variant]
    else:
        system_prompt_override = None  # Use default

    # Restore checkpoint files to filesystem
    print(f"Restoring checkpoint to filesystem...")
    project_dir = await restore_checkpoint_to_filesystem(checkpoint)
    print(f"  Restored to: {project_dir}")

    # Load question from Metaculus
    print(f"Loading question {checkpoint['question_id']}...")
    client = MetaculusClient()
    question = client.get_question_by_id(checkpoint["question_id"])

    # Create monitor with variant prompt
    monitor = ReasoningMonitor(
        question=question,
        model="claude-opus-4-5",
        enabled=True,
        output_dir=output_dir,
    )

    # Override the system prompt if specified
    # This is a bit of a hack - we'd need to add proper system_prompt_override support
    # For now, we'll modify the CRITIC_SYSTEM_PROMPT module-level variable
    if system_prompt_override:
        import src.monitors.reasoning_monitor as monitor_module
        original_prompt = monitor_module.CRITIC_SYSTEM_PROMPT
        monitor_module.CRITIC_SYSTEM_PROMPT = system_prompt_override
        print(f"Using custom monitor prompt ({len(system_prompt_override)} chars)")
    else:
        original_prompt = None
        print("Using default monitor prompt")

    try:
        # Create forked session options
        session_id = checkpoint["session_id"]
        print(f"\nForking from session {session_id[:8]}... iteration {checkpoint['iteration']}")

        options = ClaudeAgentOptions(
            resume=session_id,           # Continue from checkpoint
            fork_session=True,           # Don't modify original
            max_turns=max_turns,
            hooks={
                "PreToolUse": [
                    HookMatcher(
                        matcher="mcp__forecaster__submit_forecast",
                        hooks=[monitor.hook]
                    )
                ]
            },
        )

        # Run forked session
        result = {
            "checkpoint_session_id": session_id,
            "checkpoint_iteration": checkpoint["iteration"],
            "prompt_variant": prompt_variant or "custom" if monitor_prompt else "baseline",
            "forked_session_id": None,
            "forecast": None,
            "cost_usd": 0,
            "tokens": {},
        }

        print(f"\nStarting forked session...")
        print("=" * 60)

        async for message in query(
            prompt="Continue with your forecast revision based on the feedback.",
            options=options
        ):
            if isinstance(message, ResultMessage):
                result["forked_session_id"] = message.session_id
                result["cost_usd"] = message.total_cost_usd
                result["tokens"] = message.usage
                print(f"\nForked session complete: {message.session_id[:8]}...")

        print("=" * 60)

        # Get final forecast from monitor's submission history
        if monitor.submission_history:
            result["forecast"] = monitor.submission_history[-1]

        return result

    finally:
        # Restore original prompt
        if original_prompt is not None:
            import src.monitors.reasoning_monitor as monitor_module
            monitor_module.CRITIC_SYSTEM_PROMPT = original_prompt

        # Cleanup replay directory
        from src.utils.checkpoints import cleanup_replay_directory
        cleanup_replay_directory(checkpoint["session_id"])


async def run_parallel_variants(
    checkpoint: dict,
    variants: list[str],
    max_turns: int = 10,
    output_dir: Path | None = None,
) -> list[dict]:
    """Run multiple prompt variants in parallel."""
    tasks = []
    for variant in variants:
        task = replay_from_checkpoint(
            checkpoint=checkpoint,
            prompt_variant=variant,
            max_turns=max_turns,
            output_dir=output_dir / variant if output_dir else None,
        )
        tasks.append(task)

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Filter out exceptions and log them
    valid_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"Variant {variants[i]} failed: {result}")
        else:
            valid_results.append(result)

    return valid_results


async def cmd_list(args):
    """List checkpoints for a question."""
    checkpoints = await list_checkpoints_for_question(args.question_id)

    if not checkpoints:
        print(f"No checkpoints found for question {args.question_id}")
        return 1

    print(f"Checkpoints for question {args.question_id}:")
    print("-" * 80)
    for cp in checkpoints:
        print(f"  Session: {cp['session_id'][:16]}...")
        print(f"  Iteration: {cp['iteration']}")
        print(f"  Timestamp: {cp['timestamp']}")
        print(f"  Forecast: {json.dumps(cp['forecast'], indent=4)[:100]}...")
        print("-" * 80)

    return 0


async def cmd_replay(args):
    """Replay from a checkpoint."""

    # Load checkpoint
    if args.from_db:
        if not args.session_id or args.iteration is None:
            print("Error: --session-id and --iteration required with --from-db")
            return 1
        print(f"Loading checkpoint from database...")
        checkpoint = await load_checkpoint_from_db(args.session_id, args.iteration)
        if not checkpoint:
            print(f"Checkpoint not found: session={args.session_id} iteration={args.iteration}")
            return 1
    else:
        if not args.checkpoint_dir:
            print("Error: --checkpoint-dir required (or use --from-db)")
            return 1
        print(f"Loading checkpoint from {args.checkpoint_dir}...")
        checkpoint = load_checkpoint_from_file(Path(args.checkpoint_dir))

    print(f"Loaded checkpoint:")
    print(f"  Session: {checkpoint['session_id'][:16]}...")
    print(f"  Iteration: {checkpoint['iteration']}")
    print(f"  Question: {checkpoint['question_id']}")

    # Determine output directory
    output_dir = Path(args.output_dir) if args.output_dir else None

    # Run replay
    if args.variants:
        # Parallel variant testing
        variants = [v.strip() for v in args.variants.split(",")]
        invalid = [v for v in variants if v not in MONITOR_PROMPT_VARIANTS]
        if invalid:
            print(f"Error: Unknown variants: {invalid}")
            print(f"Available: {list(MONITOR_PROMPT_VARIANTS.keys())}")
            return 1

        print(f"\nRunning {len(variants)} variants in parallel: {variants}")
        results = await run_parallel_variants(
            checkpoint=checkpoint,
            variants=variants,
            max_turns=args.max_turns,
            output_dir=output_dir,
        )

        print("\n" + "=" * 60)
        print("PARALLEL REPLAY RESULTS")
        print("=" * 60)
        for result in results:
            print(f"\nVariant: {result['prompt_variant']}")
            print(f"  Forked session: {result['forked_session_id'][:16] if result['forked_session_id'] else 'N/A'}...")
            print(f"  Cost: ${result['cost_usd']:.4f}")
            if result['forecast']:
                print(f"  Forecast: {json.dumps(result['forecast'])[:100]}...")
    else:
        # Single replay
        result = await replay_from_checkpoint(
            checkpoint=checkpoint,
            monitor_prompt=args.monitor_prompt,
            prompt_variant=args.prompt_variant,
            max_turns=args.max_turns,
            output_dir=output_dir,
        )

        print("\n" + "=" * 60)
        print("REPLAY RESULT")
        print("=" * 60)
        print(f"Original session: {result['checkpoint_session_id'][:16]}...")
        print(f"Original iteration: {result['checkpoint_iteration']}")
        print(f"Prompt variant: {result['prompt_variant']}")
        print(f"Forked session: {result['forked_session_id'][:16] if result['forked_session_id'] else 'N/A'}...")
        print(f"Cost: ${result['cost_usd']:.4f}")
        print(f"Tokens: {result['tokens']}")
        if result['forecast']:
            print(f"Final forecast: {json.dumps(result['forecast'], indent=2)}")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Replay from checkpoint with different monitor prompts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Available prompt variants:
  baseline       - Use default monitor prompt
  base_rates     - Focus heavily on base rates and reference classes
  adversarial    - Skeptical devil's advocate approach
  calibration    - Focus on uncertainty quantification
  evidence_balance - Ensure fair consideration of both sides

Examples:
  %(prog)s --checkpoint-dir ./checkpoints/iter_2 --prompt-variant adversarial
  %(prog)s --from-db --session-id abc123 --iteration 2 --prompt-variant base_rates
  %(prog)s --list-checkpoints --question-id 12345
  %(prog)s --from-db --session-id abc123 --iteration 2 --variants baseline,adversarial,base_rates
        """
    )

    # Checkpoint source options (mutually exclusive group)
    source_group = parser.add_argument_group("Checkpoint source")
    source_group.add_argument(
        "--checkpoint-dir",
        type=str,
        help="Local checkpoint directory (e.g., ./checkpoints/iter_2)"
    )
    source_group.add_argument(
        "--from-db",
        action="store_true",
        help="Load checkpoint from database instead of local files"
    )
    source_group.add_argument(
        "--session-id",
        type=str,
        help="Session ID (required with --from-db)"
    )
    source_group.add_argument(
        "--iteration",
        type=int,
        help="Iteration number (required with --from-db)"
    )

    # List checkpoints option
    parser.add_argument(
        "--list-checkpoints",
        action="store_true",
        help="List available checkpoints for a question"
    )
    parser.add_argument(
        "--question-id",
        type=int,
        help="Question ID (for --list-checkpoints)"
    )

    # Monitor prompt options
    prompt_group = parser.add_argument_group("Monitor prompt")
    prompt_group.add_argument(
        "--prompt-variant",
        type=str,
        choices=list(MONITOR_PROMPT_VARIANTS.keys()),
        help="Named prompt variant to use"
    )
    prompt_group.add_argument(
        "--monitor-prompt",
        type=str,
        help="Custom monitor system prompt (overrides --prompt-variant)"
    )
    prompt_group.add_argument(
        "--variants",
        type=str,
        help="Comma-separated list of variants for parallel A/B test"
    )

    # Replay options
    replay_group = parser.add_argument_group("Replay options")
    replay_group.add_argument(
        "--max-turns",
        type=int,
        default=10,
        help="Maximum turns for forked session (default: 10)"
    )
    replay_group.add_argument(
        "--output-dir",
        type=str,
        help="Directory to save replay results"
    )

    args = parser.parse_args()

    # Handle list-checkpoints command
    if args.list_checkpoints:
        if not args.question_id:
            print("Error: --question-id required with --list-checkpoints")
            return 1
        return asyncio.run(cmd_list(args))

    # Handle replay command
    if not args.checkpoint_dir and not args.from_db:
        parser.print_help()
        return 1

    return asyncio.run(cmd_replay(args))


if __name__ == "__main__":
    sys.exit(main())
