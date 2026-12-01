from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from ..models.workflow import WorkflowState
from .apply_urls import build_apply_urls_graph
from .runtime import WorkflowRuntime
from .search_and_apply import build_search_and_apply_graph
from .search_only import build_search_only_graph

WorkflowBuilder = Callable[
    [WorkflowRuntime, BaseCheckpointSaver[Any] | None],
    CompiledStateGraph[WorkflowState, Any, Any, Any],
]

WORKFLOW_REGISTRY: dict[str, WorkflowBuilder] = {
    "search_and_apply": build_search_and_apply_graph,
    "apply_urls": build_apply_urls_graph,
    "search_only": build_search_only_graph,
}


def get_workflow_builder(name: str) -> WorkflowBuilder:
    """
    Retrieves a registered workflow graph builder by name.

    Args:
        name (str): Registered workflow identifier.

    Returns:
        WorkflowBuilder: Callable that compiles the workflow StateGraph.

    Raises:
        ValueError: If ``name`` is not in ``WORKFLOW_REGISTRY``.
    """
    if name not in WORKFLOW_REGISTRY:
        available = ", ".join(sorted(WORKFLOW_REGISTRY.keys()))
        raise ValueError(f"Unknown workflow '{name}'. Available workflows: {available}")
    return WORKFLOW_REGISTRY[name]


async def run_workflow(
    name: str,
    initial_state: WorkflowState,
    *,
    runtime: WorkflowRuntime | None = None,
    max_tabs: int = 1,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    config: dict[str, Any] | None = None,
) -> WorkflowState:
    """
    Executes a named LangGraph workflow and returns the final WorkflowState.

    Args:
        name (str): Name of the workflow in ``WORKFLOW_REGISTRY``.
        initial_state (WorkflowState): Initial Pydantic workflow state.
        runtime (WorkflowRuntime, optional): Pre-initialized runtime for testing/injection.
            When omitted, creates and closes a WorkflowRuntime automatically.
        max_tabs (int): Max concurrent tab applications when creating a runtime.
        checkpointer (BaseCheckpointSaver, optional): Optional LangGraph checkpointer.
        config (dict[str, Any], optional): Optional LangGraph runnable config (e.g. thread_id).

    Returns:
        WorkflowState: Final validated Pydantic state returned by the workflow.
    """
    builder = get_workflow_builder(name)
    owns_runtime = runtime is None
    active_runtime = runtime or await WorkflowRuntime.create(max_tabs=max_tabs)

    try:
        compiled = builder(active_runtime, checkpointer)
        raw_result = await compiled.ainvoke(initial_state, config=config)  # type: ignore[arg-type]
        return WorkflowState.model_validate(raw_result)
    finally:
        if owns_runtime:
            await active_runtime.close()


__all__ = [
    "WORKFLOW_REGISTRY",
    "WorkflowBuilder",
    "WorkflowRuntime",
    "build_apply_urls_graph",
    "build_search_and_apply_graph",
    "build_search_only_graph",
    "get_workflow_builder",
    "run_workflow",
]
