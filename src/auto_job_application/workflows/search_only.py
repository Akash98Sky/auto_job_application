from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from ..models.workflow import WorkflowState
from .nodes import (
    make_extract_and_filter_node,
    make_load_profile_node,
    make_search_jobs_node,
)
from .runtime import WorkflowRuntime


def build_search_only_graph(
    runtime: WorkflowRuntime,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> CompiledStateGraph[WorkflowState, Any, Any, Any]:
    """Builds the search -> fit filter discovery-only LangGraph workflow."""
    graph: StateGraph[WorkflowState] = StateGraph(WorkflowState)

    graph.add_node("load_profile", make_load_profile_node(runtime))
    graph.add_node("search_jobs", make_search_jobs_node(runtime))
    graph.add_node("extract_and_filter", make_extract_and_filter_node(runtime))

    graph.add_edge(START, "load_profile")
    graph.add_edge("load_profile", "search_jobs")
    graph.add_edge("search_jobs", "extract_and_filter")
    graph.add_edge("extract_and_filter", END)

    return graph.compile(checkpointer=checkpointer)
