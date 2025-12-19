#!/usr/bin/env python3
"""
Parallel earnings dataset builder orchestrator.

Coordinates the entire earnings benchmark pipeline with parallel processing:
1. Fetch Yahoo Finance earnings calendar (Sep-Dec 2025)
2. Collect Alpaca data (parallel: 5 stocks at a time)
3. Enrich with T-3/T-2/T-1/T-0 baselines (parallel)
4. Filter clean stocks (sequential)
5. Generate JSON questions (parallel)
6. Generate TXT files (parallel)

Usage:
    python parallel_dataset_builder.py --run-all
    python parallel_dataset_builder.py --phase calendar
    python parallel_dataset_builder.py --phase collect
    python parallel_dataset_builder.py --phase enrich
    python parallel_dataset_builder.py --phase filter
    python parallel_dataset_builder.py --phase questions
    python parallel_dataset_builder.py --phase txt
"""

import sys
import argparse
import logging
import subprocess
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def run_script(script_name: str, description: str) -> bool:
    """
    Run a Python script and return success status.

    Args:
        script_name: Name of script file
        description: Description of what the script does

    Returns:
        True if successful, False otherwise
    """
    script_path = Path(__file__).parent / script_name

    logger.info(f"\n{'='*60}")
    logger.info(f"{description}")
    logger.info(f"Running: {script_name}")
    logger.info(f"{'='*60}\n")

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            check=True,
            capture_output=False
        )
        logger.info(f"\n✓ {script_name} completed successfully\n")
        return True

    except subprocess.CalledProcessError as e:
        logger.error(f"\n✗ {script_name} failed with exit code {e.returncode}\n")
        return False


def run_calendar_phase() -> bool:
    """Phase 1: Fetch Yahoo Finance earnings calendar."""
    return run_script(
        'fetch_yahoo_earnings_calendar.py',
        'PHASE 1: Fetching Yahoo Finance earnings calendar (Sep-Dec 2025)'
    )


def run_collect_phase() -> bool:
    """Phase 2: Collect Alpaca data."""
    return run_script(
        'collect_earnings_alpaca.py',
        'PHASE 2: Collecting stock data from Alpaca API'
    )


def run_enrich_phase() -> bool:
    """Phase 3: Enrich with baselines."""
    return run_script(
        'enrich_alpaca_baselines.py',
        'PHASE 3: Enriching with T-3/T-2/T-1/T-0 baselines'
    )


def run_filter_phase() -> bool:
    """Phase 4: Filter clean stocks."""
    return run_script(
        'filter_clean_alpaca_earnings.py',
        'PHASE 4: Filtering out stocks with extreme price moves'
    )


def run_questions_phase() -> bool:
    """Phase 5: Generate JSON questions."""
    return run_script(
        'generate_earnings_questions_alpaca.py',
        'PHASE 5: Generating JSON question files'
    )


def run_txt_phase() -> bool:
    """Phase 6: Generate TXT files."""
    return run_script(
        'generate_txt_from_json.py',
        'PHASE 6: Generating TXT files from JSON'
    )


def run_all_phases() -> bool:
    """Run entire pipeline."""
    logger.info("\n" + "="*80)
    logger.info("EARNINGS BENCHMARK PIPELINE - FULL RUN")
    logger.info("="*80)
    logger.info("\nThis will run all 6 phases:")
    logger.info("  1. Fetch Yahoo Finance earnings calendar")
    logger.info("  2. Collect Alpaca data")
    logger.info("  3. Enrich with baselines")
    logger.info("  4. Filter clean stocks")
    logger.info("  5. Generate JSON questions")
    logger.info("  6. Generate TXT files")
    logger.info("="*80 + "\n")

    phases = [
        ('calendar', run_calendar_phase),
        ('collect', run_collect_phase),
        ('enrich', run_enrich_phase),
        ('filter', run_filter_phase),
        ('questions', run_questions_phase),
        ('txt', run_txt_phase),
    ]

    completed_phases = []
    failed_phase = None

    for phase_name, phase_func in phases:
        if phase_func():
            completed_phases.append(phase_name)
        else:
            failed_phase = phase_name
            logger.error(f"\n✗ Pipeline FAILED at phase: {phase_name}")
            logger.error(f"Completed phases: {', '.join(completed_phases) if completed_phases else 'none'}")
            return False

    logger.info("\n" + "="*80)
    logger.info("✓ PIPELINE COMPLETED SUCCESSFULLY!")
    logger.info("="*80)
    logger.info(f"\nCompleted all {len(phases)} phases:")
    for phase_name, _ in phases:
        logger.info(f"  ✓ {phase_name}")
    logger.info("\nOutput:")
    logger.info("  - data/earnings_calendar_sep_dec_2025.json")
    logger.info("  - data/earnings_dataset_alpaca_raw.json")
    logger.info("  - data/earnings_dataset_alpaca_enriched.json")
    logger.info("  - data/earnings_dataset_alpaca_clean.json")
    logger.info("  - questions/earnings_alpaca/*.json (question files)")
    logger.info("  - questions/earnings_alpaca/*.txt (TXT files)")
    logger.info("="*80 + "\n")

    return True


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Parallel earnings dataset builder',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run entire pipeline
  python parallel_dataset_builder.py --run-all

  # Run individual phases
  python parallel_dataset_builder.py --phase calendar
  python parallel_dataset_builder.py --phase collect
  python parallel_dataset_builder.py --phase enrich
  python parallel_dataset_builder.py --phase filter
  python parallel_dataset_builder.py --phase questions
  python parallel_dataset_builder.py --phase txt
        """
    )

    parser.add_argument(
        '--run-all',
        action='store_true',
        help='Run entire pipeline (all 6 phases)'
    )

    parser.add_argument(
        '--phase',
        choices=['calendar', 'collect', 'enrich', 'filter', 'questions', 'txt'],
        help='Run a specific phase only'
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.run_all and not args.phase:
        parser.error("Please specify --run-all or --phase <phase_name>")

    # Run requested operation
    if args.run_all:
        success = run_all_phases()
    elif args.phase == 'calendar':
        success = run_calendar_phase()
    elif args.phase == 'collect':
        success = run_collect_phase()
    elif args.phase == 'enrich':
        success = run_enrich_phase()
    elif args.phase == 'filter':
        success = run_filter_phase()
    elif args.phase == 'questions':
        success = run_questions_phase()
    elif args.phase == 'txt':
        success = run_txt_phase()
    else:
        logger.error(f"Unknown phase: {args.phase}")
        success = False

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
