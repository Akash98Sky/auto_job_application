import asyncio
from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

from browser_use import Browser

from ..agents import (
    JobApplicationAgent,
    JobSearchAgent,
    KnowledgeBaseAgent,
    ResumeManagerAgent,
)
from ..logger_config import get_logger
from ..session_pool import SessionPool

logger = get_logger(__name__)


@dataclass
class WorkflowRuntime:
    """
    Non-serializable runtime container holding shared browser, agent, and concurrency resources
    for a single LangGraph workflow execution.
    """

    session_pool: SessionPool
    browser: Browser
    knowledge_base: KnowledgeBaseAgent
    resume_manager: ResumeManagerAgent
    search_agent: JobSearchAgent
    application_agent: JobApplicationAgent
    max_tabs: int = 1
    semaphore: asyncio.Semaphore = field(init=False)

    def __post_init__(self) -> None:
        self.semaphore = asyncio.Semaphore(max(1, self.max_tabs))

    @classmethod
    async def create(cls, max_tabs: int = 1, tenant_id: str = "main") -> Self:
        """
        Initializes a single shared browser session and all independent agents for a workflow run.

        Args:
            max_tabs (int): Maximum concurrent tab-level applications. Defaults to 1.
            tenant_id (str): SessionPool tenant identifier. Defaults to "main".

        Returns:
            WorkflowRuntime: Fully initialized runtime container.
        """
        session_pool = SessionPool()
        knowledge_base: KnowledgeBaseAgent | None = None
        resume_manager: ResumeManagerAgent | None = None
        search_agent: JobSearchAgent | None = None
        application_agent: JobApplicationAgent | None = None

        try:
            browser = await session_pool.get_or_create(tenant_id)

            knowledge_base = KnowledgeBaseAgent()
            knowledge_base.load_from_directory()

            resume_manager = ResumeManagerAgent()
            resume_manager.load_resumes()

            search_agent = JobSearchAgent(browser=browser)
            application_agent = JobApplicationAgent(
                browser=browser,
                fact_lookup=knowledge_base.query,
                available_file_paths=resume_manager.list_resume_paths(),
            )

            return cls(
                session_pool=session_pool,
                browser=browser,
                knowledge_base=knowledge_base,
                resume_manager=resume_manager,
                search_agent=search_agent,
                application_agent=application_agent,
                max_tabs=max_tabs,
            )
        except Exception:
            if search_agent:
                await search_agent.close()
            if application_agent:
                await application_agent.close()
            if knowledge_base:
                await knowledge_base.close()
            if resume_manager:
                await resume_manager.close()
            await session_pool.close_all()
            raise

    async def close(self) -> None:
        """Closes all agents and terminates the shared browser session."""
        logger.info("Closing WorkflowRuntime resources...")
        for resource in (
            self.search_agent,
            self.application_agent,
            self.knowledge_base,
            self.resume_manager,
        ):
            try:
                await resource.close()
            except Exception as e:
                logger.warning(f"Error closing agent {resource.__class__.__name__}: {e}")

        try:
            await self.session_pool.close_all()
        except Exception as e:
            logger.warning(f"Error closing SessionPool: {e}")

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()
