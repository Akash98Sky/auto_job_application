from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from ..agents.base import BaseAgent
from ..models.enums import WorkflowName
from ..models.workflow import WorkflowState
from .base import BaseWorkflow


class ApplyUrlsWorkflow(BaseWorkflow):
    """Workflow: extract_jd -> select_resume -> parallel apply_job."""

    name: str = WorkflowName.APPLY_URLS

    def __init__(
        self,
        extract_jd: BaseAgent,
        select_resume: BaseAgent,
        apply_job: BaseAgent,
    ) -> None:
        self.extract_jd = extract_jd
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

        for node in (self.extract_jd, self.select_resume, self.apply_job):
            graph.add_node(node.name, node)

        graph.add_edge(START, self.extract_jd.name)
        graph.add_edge(self.extract_jd.name, self.select_resume.name)
        graph.add_conditional_edges(
            self.select_resume.name,
            self._fan_out_applications,
            [self.apply_job.name, END],
        )
        graph.add_edge(self.apply_job.name, END)

        return graph.compile(checkpointer=checkpointer)
