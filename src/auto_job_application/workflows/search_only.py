from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from ..agents.base import BaseAgent
from ..models.enums import WorkflowName
from ..models.workflow import WorkflowState
from .base import BaseWorkflow


class SearchOnlyWorkflow(BaseWorkflow):
    """Workflow: load_profile -> search_jobs -> extract_jd -> filter_fit."""

    name: str = WorkflowName.SEARCH_ONLY

    def __init__(
        self,
        load_profile: BaseAgent,
        search_jobs: BaseAgent,
        extract_jd: BaseAgent,
        filter_fit: BaseAgent,
    ) -> None:
        self.load_profile = load_profile
        self.search_jobs = search_jobs
        self.extract_jd = extract_jd
        self.filter_fit = filter_fit

    def build_graph(
        self,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
    ) -> CompiledStateGraph[WorkflowState, Any, Any, Any]:
        graph: StateGraph[WorkflowState] = StateGraph(WorkflowState)

        for node in (self.load_profile, self.search_jobs, self.extract_jd, self.filter_fit):
            graph.add_node(node.name, node)

        graph.add_edge(START, self.load_profile.name)
        graph.add_edge(self.load_profile.name, self.search_jobs.name)
        graph.add_edge(self.search_jobs.name, self.extract_jd.name)
        graph.add_edge(self.extract_jd.name, self.filter_fit.name)
        graph.add_edge(self.filter_fit.name, END)

        return graph.compile(checkpointer=checkpointer)
