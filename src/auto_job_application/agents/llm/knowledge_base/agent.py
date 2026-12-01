from typing import Any

from ....models.enums import AgentName
from ....models.workflow import WorkflowState
from ....services.knowledge_base_store import KnowledgeBaseService
from ....services.logger import LoggerService
from ..base import BaseLLMAgent


class KnowledgeBase(BaseLLMAgent):
    """Business-logic facade and workflow node for applicant profile facts."""

    name: str = AgentName.LOAD_PROFILE

    def __init__(
        self,
        store: KnowledgeBaseService | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.store = store or KnowledgeBaseService(logger_service=logger_service)
        super().__init__(logger_service=logger_service)

    def load_from_directory(self) -> None:
        """Delegates document ingestion to the underlying KnowledgeBaseService."""
        self.store.load_from_directory()

    def query(self, question: str) -> str:
        """Queries applicant memory and returns formatted matching facts."""
        self.logger.info(f"Querying knowledge base: '{question}'")
        try:
            results = self.store.search(question, limit=5)
            if not results:
                return "No relevant information found in the knowledge base."
            return "\n".join([f"- {res}" for res in results])
        except Exception as e:
            self.logger.error(f"Failed to query knowledge base: {e}")
            return "No relevant information found in the knowledge base."

    def get_profile_summary(self) -> str:
        """Retrieves a summary of the applicant's background, skills, and experience."""
        return self.query(
            "Provide a comprehensive summary of the applicant's professional background, skills, and experience."
        )

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: populates ``profile_summary`` if missing."""
        if state.profile_summary:
            return {}
        return {"profile_summary": self.get_profile_summary()}

    async def close(self) -> None:
        """Closes the underlying KnowledgeBaseService."""
        await self.store.close()
        await super().close()
