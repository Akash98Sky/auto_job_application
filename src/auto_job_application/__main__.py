"""Entry point for the auto-job-application package.

Run with:
    uv run apply --workflow search_and_apply --query "Python Developer" --limit 5
    uv run apply --workflow apply_urls --urls https://example.com/job/1
    python -m auto_job_application --help
"""

import argparse
import asyncio

from auto_job_application.config import validate_config
from auto_job_application.logger_config import setup_logger
from auto_job_application.models.workflow import WorkflowState
from auto_job_application.workflows import WORKFLOW_REGISTRY, run_workflow

logger = setup_logger()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parses command-line arguments for workflow selection and parameters."""
    parser = argparse.ArgumentParser(
        prog="apply",
        description="Run automated job search and application workflows.",
    )
    parser.add_argument(
        "--workflow",
        choices=sorted(WORKFLOW_REGISTRY.keys()),
        default="apply_urls",
        help="Workflow to execute (default: apply_urls).",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Job search query (used by search_and_apply and search_only).",
    )
    parser.add_argument(
        "--urls",
        nargs="+",
        default=[],
        help="Explicit job posting URLs (used by apply_urls).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum number of jobs to process (default: 5).",
    )
    parser.add_argument(
        "--max-tabs",
        type=int,
        default=1,
        help="Maximum parallel browser tabs for applications (default: 1).",
    )
    return parser.parse_args(argv)


async def _async_main(args: argparse.Namespace) -> WorkflowState:
    logger.info("Verifying configuration...")
    validate_config(raise_on_error=True)
    logger.info("Configuration is valid.")

    initial_state = WorkflowState(
        query=args.query,
        target_urls=list(args.urls),
        max_jobs=max(1, args.limit),
    )

    logger.info(f"Starting workflow '{args.workflow}' (max_tabs={args.max_tabs})...")
    final_state = await run_workflow(
        args.workflow,
        initial_state,
        max_tabs=max(1, args.max_tabs),
    )

    succeeded = sum(1 for r in final_state.results if r.success)
    logger.info(
        f"Workflow '{args.workflow}' finished: "
        f"{len(final_state.fit_jobs)} fitting job(s), "
        f"{succeeded}/{len(final_state.results)} application(s) succeeded."
    )
    return final_state


def main(argv: list[str] | None = None) -> None:
    """Sync entry point for the `apply` console script."""
    args = parse_args(argv)
    asyncio.run(_async_main(args))


if __name__ == "__main__":
    main()
