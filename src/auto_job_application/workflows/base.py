from abc import ABC, abstractmethod
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from ..models.workflow import WorkflowState


class BaseWorkflow(ABC):
    """Abstract base class for LangGraph workflows composed of injectable BaseNode agents."""

    name: str = "base_workflow"

    @abstractmethod
    def build_graph(
        self,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
    ) -> CompiledStateGraph[WorkflowState, Any, Any, Any]:
        """Compiles and returns the LangGraph StateGraph for this workflow."""
        raise NotImplementedError

    async def run(
        self,
        initial_state: WorkflowState,
        *,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
        config: dict[str, Any] | None = None,
    ) -> WorkflowState:
        """Executes the compiled workflow and returns the validated final WorkflowState."""
        compiled = self.build_graph(checkpointer=checkpointer)
        raw_result = await compiled.ainvoke(initial_state, config=config)  # type: ignore[arg-type]
        return WorkflowState.model_validate(raw_result)
