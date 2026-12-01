from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from ..agents.base import BaseAgent
from ..models.enums import WorkflowName
from ..models.workflow import WorkflowState
from .base import BaseWorkflow


class SearchAndApplyWorkflow(BaseWorkflow):
    """Workflow: load_profile -> search_jobs -> extract_jd -> filter_fit -> select_resume -> apply_job."""

    name: str = WorkflowName.SEARCH_AND_APPLY

    def __init__(
        self,
        load_profile: BaseAgent,
        search_jobs: BaseAgent,
        extract_jd: BaseAgent,
        filter_fit: BaseAgent,
        select_resume: BaseAgent,
        apply_job: BaseAgent,
    ) -> None:
        self.load_profile = load_profile
        self.search_jobs = search_jobs
        self.extract_jd = extract_jd
        self.filter_fit = filter_fit
        self.select_resume = select_resume
        self.apply_job = apply_job

    def _fan_out_applications(self, state: WorkflowState) -> list[Send] | str:
        if not state.fit_jobs:
            return END
        return [
            Send(
                self.apply_job.name,
                {
                    "job_url": fit_result.job.url,
                    "resume_path": state.selected_resumes.get(fit_result.job.url),
                },
            )
            for fit_result in state.fit_jobs
        ]

    def build_graph(
        self,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
    ) -> CompiledStateGraph[WorkflowState, Any, Any, Any]:
        graph: StateGraph[WorkflowState] = StateGraph(WorkflowState)

        for node in (
            self.load_profile,
            self.search_jobs,
            self.extract_jd,
            self.filter_fit,
            self.select_resume,
            self.apply_job,
        ):
            graph.add_node(node.name, node)

        graph.add_edge(START, self.load_profile.name)
        graph.add_edge(self.load_profile.name, self.search_jobs.name)
        graph.add_edge(self.search_jobs.name, self.extract_jd.name)
        graph.add_edge(self.extract_jd.name, self.filter_fit.name)
        graph.add_edge(self.filter_fit.name, self.select_resume.name)
        graph.add_conditional_edges(
            self.select_resume.name,
            self._fan_out_applications,
            [self.apply_job.name, END],
        )
        graph.add_edge(self.apply_job.name, END)

        return graph.compile(checkpointer=checkpointer)
