from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from ..models.workflow import WorkflowState
from .nodes import (
    make_apply_job_node,
    make_extract_and_filter_node,
    make_load_profile_node,
    make_search_jobs_node,
    make_select_resume_node,
)
from .runtime import WorkflowRuntime


def _fan_out_applications(state: WorkflowState) -> list[Send] | str:
    """Routes each fitting job to a parallel apply_job branch via LangGraph Send."""
    if not state.fit_jobs:
        return END
    return [
        Send(
            "apply_job",
            {
                "job_url": fit_result.job.url,
                "resume_path": state.selected_resumes.get(fit_result.job.url),
            },
        )
        for fit_result in state.fit_jobs
    ]


def build_search_and_apply_graph(
    runtime: WorkflowRuntime,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> CompiledStateGraph[WorkflowState, Any, Any, Any]:
    """Builds the search -> fit filter -> resume select -> parallel apply LangGraph workflow."""
    graph: StateGraph[WorkflowState] = StateGraph(WorkflowState)

    graph.add_node("load_profile", make_load_profile_node(runtime))
    graph.add_node("search_jobs", make_search_jobs_node(runtime))
    graph.add_node("extract_and_filter", make_extract_and_filter_node(runtime))
    graph.add_node("select_resume", make_select_resume_node(runtime))
    graph.add_node("apply_job", make_apply_job_node(runtime))

    graph.add_edge(START, "load_profile")
    graph.add_edge("load_profile", "search_jobs")
    graph.add_edge("search_jobs", "extract_and_filter")
    graph.add_edge("extract_and_filter", "select_resume")
    graph.add_conditional_edges("select_resume", _fan_out_applications, ["apply_job", END])
    graph.add_edge("apply_job", END)

    return graph.compile(checkpointer=checkpointer)
