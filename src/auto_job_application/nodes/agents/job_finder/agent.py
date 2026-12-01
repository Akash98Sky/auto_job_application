from typing import Any

from browser_use import Agent, Browser
from browser_use.llm import ChatOpenAI

from ....models.enums import AgentName
from ....models.workflow import JobPosting, WorkflowState
from ....services.llm_providers import LLMProviderService
from ....services.logger import LoggerService
from ..base import BaseAgent


class JobFinder(BaseAgent):
    """Discovers matching job postings using browser automation."""

    name: str = AgentName.SEARCH_JOBS

    def __init__(
        self,
        browser: Browser,
        llm: ChatOpenAI | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.browser = browser
        super().__init__(logger_service=logger_service)
        self.llm = llm or LLMProviderService().get_browser_llm()

    async def run_job_search(self, query: str, limit: int = 5) -> list[str]:
        """Runs browser automation to search job boards for openings matching ``query``."""
        self.logger.info(f"Initiating browser job search for query: '{query}'")
        search_instructions = self.get_prompt("job_search_query", query=query, limit=limit)

        search_agent = Agent(
            task=search_instructions,
            llm=self.llm,
            browser=self.browser,
        )

        try:
            history = await search_agent.run()
            result = history.final_result() if history.is_successful() else ""
        finally:
            await search_agent.close()

        if not result:
            self.logger.warning("No job URLs extracted during browser search.")
            return []

        urls = [url.strip() for url in result.split(",") if url.strip().startswith("http")]
        self.logger.info(f"Successfully discovered {len(urls)} job URLs.")
        return urls[:limit]

    async def search_jobs(self, query: str, limit: int = 5) -> list[JobPosting]:
        """Searches for job postings matching ``query`` and returns JobPosting models."""
        urls = await self.run_job_search(query, limit=limit)
        return [JobPosting(url=url) for url in urls]

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: searches for jobs matching ``state.query``."""
        if not state.query:
            return {"errors": ["No search query provided for job search."]}
        postings = await self.search_jobs(state.query, limit=state.max_jobs * 2)
        return {"discovered_jobs": postings}
