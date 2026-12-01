"""Entry point for the auto-job-application package.

Run with:
    uv run apply --workflow search_and_apply --query "Python Developer" --limit 5
    uv run apply --workflow apply_urls --urls https://example.com/job/1
    python -m auto_job_application --help
"""

import argparse
import asyncio
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langgraph.checkpoint.base import BaseCheckpointSaver

from .container import DEFAULT_CONFIG_PATH, ApplicationContainer, maybe_await
from .models.enums import WorkflowName
from .models.workflow import WorkflowState
from .services.logger import LoggerService
from .workflows import BaseWorkflow

logger = LoggerService().setup()


async def load_workflow(name: str, container: ApplicationContainer) -> BaseWorkflow:
    """Validates ``name`` and resolves the corresponding workflow from ``container.workflows``."""
    if name not in set(WorkflowName):
        available = ", ".join(sorted(WorkflowName))
        raise ValueError(f"Unknown workflow '{name}'. Available workflows: {available}")

    workflows_map: dict[str, BaseWorkflow] = await maybe_await(container.workflows())
    workflow: BaseWorkflow = workflows_map[name]
    return workflow


async def init_container(
    *,
    max_tabs: int = 1,
    tenant_id: str = "main",
    config_path: Path = DEFAULT_CONFIG_PATH,
    container: ApplicationContainer | None = None,
) -> ApplicationContainer:
    """
    Loads environment/YAML config, validates API keys, initializes container resources,
    and preloads resumes and knowledge base documents.
    """
    load_dotenv()
    active_container = container or ApplicationContainer()
    if config_path.is_file():
        active_container.config.from_yaml(config_path)

    active_container.config.browser.tenant_id.from_value(tenant_id)
    active_container.config.browser.max_tabs.from_value(max(1, max_tabs))

    logger.info("Verifying configuration...")
    active_container.app_config().validate_api_keys(raise_on_error=True)
    logger.info("Configuration is valid.")

    await maybe_await(active_container.init_resources())
    try:
        storage = active_container.resume_storage_service()
        storage.load_resumes()

        kb = await maybe_await(active_container.knowledge_base())
        kb.load_from_directory()
        return active_container
    except Exception:
        await maybe_await(active_container.shutdown_resources())
        raise


async def run_workflow(
    workflow: BaseWorkflow,
    initial_state: WorkflowState,
    *,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    config: dict[str, Any] | None = None,
) -> WorkflowState:
    """Executes a ready ``workflow`` and returns the final WorkflowState."""
    return await workflow.run(initial_state, checkpointer=checkpointer, config=config)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parses command-line arguments for workflow selection and parameters."""
    parser = argparse.ArgumentParser(
        prog="apply",
        description="Run automated job search and application workflows.",
    )
    parser.add_argument(
        "--workflow",
        choices=sorted(WorkflowName),
        default=WorkflowName.APPLY_URLS,
        help=f"Workflow to execute (default: {WorkflowName.APPLY_URLS}).",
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
    container = await init_container(max_tabs=max(1, args.max_tabs))
    try:
        initial_state = WorkflowState(
            query=args.query,
            target_urls=list(args.urls),
            max_jobs=max(1, args.limit),
        )
        workflow = await load_workflow(args.workflow, container)
        logger.info(f"Starting workflow '{args.workflow}' (max_tabs={args.max_tabs})...")
        final_state = await run_workflow(workflow, initial_state)

        succeeded = sum(1 for r in final_state.results if r.success)
        logger.info(
            f"Workflow '{args.workflow}' finished: "
            f"{len(final_state.fit_jobs)} fitting job(s), "
            f"{succeeded}/{len(final_state.results)} application(s) succeeded."
        )
        return final_state
    finally:
        await maybe_await(container.shutdown_resources())


def main(argv: list[str] | None = None) -> None:
    """Sync entry point for the `apply` console script."""
    args = parse_args(argv)
    asyncio.run(_async_main(args))


if __name__ == "__main__":
    main()
