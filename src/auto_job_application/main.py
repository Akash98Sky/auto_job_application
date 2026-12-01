"""Entry point for the auto-job-application package.

Run with:
    uv run apply --workflow search_and_apply --query "Python Developer" --limit 5
    uv run apply --workflow apply_urls --urls https://example.com/job/1
    python -m auto_job_application --help
"""

import argparse
import asyncio
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver

from .config import validate_config
from .container import ApplicationContainer, maybe_await
from .models.workflow import WorkflowState
from .services.logger import LoggerService
from .workflows import WORKFLOWS, BaseWorkflow

logger = LoggerService().setup()


def validate_workflow_name(name: str) -> None:
    """Raises ValueError if ``name`` is not a registered workflow."""
    valid_names = {wf.name for wf in WORKFLOWS}
    if name not in valid_names:
        available = ", ".join(sorted(valid_names))
        raise ValueError(f"Unknown workflow '{name}'. Available workflows: {available}")


async def run_workflow(
    name: str,
    initial_state: WorkflowState,
    *,
    max_tabs: int = 1,
    tenant_id: str = "main",
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    config: dict[str, Any] | None = None,
    container: ApplicationContainer | None = None,
    workflow: BaseWorkflow | None = None,
) -> WorkflowState:
    """
    Resolves a named workflow from ApplicationContainer (or uses an injected ``workflow``)
    and executes it, managing container resource initialization and shutdown.
    """
    validate_workflow_name(name)

    if workflow is not None:
        return await workflow.run(initial_state, checkpointer=checkpointer, config=config)

    active_container = container or ApplicationContainer()
    active_container.config.tenant_id.from_value(tenant_id)
    active_container.config.max_tabs.from_value(max(1, max_tabs))
    await maybe_await(active_container.init_resources())

    try:
        storage = active_container.resume_storage_service()
        storage.load_resumes()

        kb = await maybe_await(active_container.knowledge_base())
        kb.load_from_directory()

        provider_name = f"{name}_workflow"
        resolved_workflow: BaseWorkflow = await maybe_await(
            getattr(active_container, provider_name)()
        )
        return await resolved_workflow.run(
            initial_state, checkpointer=checkpointer, config=config
        )
    finally:
        await maybe_await(active_container.shutdown_resources())


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parses command-line arguments for workflow selection and parameters."""
    parser = argparse.ArgumentParser(
        prog="apply",
        description="Run automated job search and application workflows.",
    )
    parser.add_argument(
        "--workflow",
        choices=sorted(wf.name for wf in WORKFLOWS),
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
