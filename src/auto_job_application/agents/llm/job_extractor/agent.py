from typing import Any

from browser_use import Agent, Browser
from browser_use.llm import ChatOpenAI

from ....models.enums import AgentName
from ....models.workflow import JobFitResult, JobPosting, WorkflowState
from ....services.llm_providers import LLMProviderService
from ....services.logger import LoggerService
from ..base import BaseLLMAgent


class JobExtractor(BaseLLMAgent):
    """Extracts job descriptions from target URLs using browser automation."""

    name: str = AgentName.EXTRACT_JD

    def __init__(
        self,
        browser: Browser,
        llm: ChatOpenAI | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.browser = browser
        super().__init__(logger_service=logger_service)
        self.llm = llm or LLMProviderService().get_browser_llm()

    async def extract_job_description(self, job_url: str) -> str:
        """Navigates to ``job_url`` and extracts the core job description text."""
        extract_instructions = self.get_prompt("extract_job_description", job_url=job_url)

        self.logger.info(f"Extracting job description from: {job_url}")
        extractor_agent = Agent(
            task=extract_instructions,
            llm=self.llm,
            browser=self.browser,
        )

        try:
            extract_history = await extractor_agent.run(max_steps=5)
            job_description = (
                extract_history.final_result()
                if extract_history.is_successful()
                else "General Job Description"
            )
        except Exception as e:
            self.logger.error(f"Failed to extract job description: {e}")
            job_description = "General Job Description"
        finally:
            await extractor_agent.close()

        return job_description or "General Job Description"

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """
        LangGraph node entry point:
        - If ``discovered_jobs`` exist, enriches any missing descriptions.
        - Otherwise scrapes ``target_urls`` and populates both ``discovered_jobs`` and ``fit_jobs``.
        """
        if state.discovered_jobs:
            enriched: list[JobPosting] = []
            for posting in state.discovered_jobs[: state.max_jobs * 2]:
                description = posting.description or await self.extract_job_description(
                    posting.url
                )
                enriched.append(posting.model_copy(update={"description": description}))
            return {"discovered_jobs": enriched}

        postings: list[JobPosting] = []
        fit_results: list[JobFitResult] = []
        for url in state.target_urls[: state.max_jobs]:
            description = await self.extract_job_description(url)
            posting = JobPosting(url=url, description=description)
            postings.append(posting)
            fit_results.append(
                JobFitResult(job=posting, is_fit=True, reasoning="Explicit target URL")
            )
        return {"discovered_jobs": postings, "fit_jobs": fit_results}
