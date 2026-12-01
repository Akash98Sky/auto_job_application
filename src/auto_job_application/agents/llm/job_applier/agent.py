import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from browser_use import Agent, Browser, Tools
from browser_use.llm import ChatOpenAI

from ....models.enums import AgentName
from ....models.workflow import ApplyResult, WorkflowState
from ....services.llm_providers import LLMProviderService
from ....services.logger import LoggerService
from ..base import BaseLLMAgent


class JobApplier(BaseLLMAgent):
    """Fills and submits job applications via browser automation."""

    name: str = AgentName.APPLY_JOB

    def __init__(
        self,
        browser: Browser,
        fact_lookup: Callable[[str], str] | None = None,
        available_file_paths: list[str] | None = None,
        llm: ChatOpenAI | None = None,
        max_tabs: int = 1,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.browser = browser
        self.fact_lookup = fact_lookup
        self.semaphore = asyncio.Semaphore(max(1, max_tabs))
        super().__init__(logger_service=logger_service)
        self.llm = llm or LLMProviderService().get_browser_llm()

        if available_file_paths is not None:
            self.available_file_paths = [str(Path(p).resolve()) for p in available_file_paths]
        else:
            self.available_file_paths = self._collect_available_resumes()

    def _collect_available_resumes(self) -> list[str]:
        """Fallback discovery of PDF resumes in ``user_data/resumes/``."""
        resumes_dir = Path("user_data/resumes")
        if not resumes_dir.exists():
            self.logger.warning(
                f"Resumes directory not found at {resumes_dir.resolve()}. "
                "Job applications may fail if resume upload is required."
            )
            return []

        pdf_files = list(resumes_dir.glob("*.pdf"))
        if not pdf_files:
            self.logger.warning(
                f"No PDF files found in {resumes_dir.resolve()}. "
                "Job applications may fail if resume upload is required."
            )
            return []

        available_paths = [str(pdf_file.resolve()) for pdf_file in pdf_files]
        self.logger.info(f"Collected {len(available_paths)} resume file(s): {available_paths}")
        return available_paths

    def _build_tools(self) -> Tools:
        """Registers the ``query_knowledge_base`` tool for on-demand applicant fact lookup."""
        tools = Tools()
        lookup = self.fact_lookup

        @tools.action(
            "Query the applicant's knowledge base to retrieve facts about their "
            "background, education, employment history, skills, or any other personal "
            "information needed to fill the job application form.",
        )
        def query_knowledge_base(question: str) -> str:
            if lookup is None:
                return "No knowledge base lookup configured."
            return lookup(question)

        return tools

    async def apply_to_job(
        self, job_url: str, resume_path: str | None = None
    ) -> ApplyResult:
        """Applies to the job at ``job_url`` using ``resume_path`` or the default resume."""
        self.logger.info(f"Initiating job application at URL: {job_url}")

        if resume_path:
            selected_resume = str(Path(resume_path).resolve())
        elif self.available_file_paths:
            selected_resume = self.available_file_paths[0]
        else:
            self.logger.error("No suitable resume found; aborting application process.")
            return ApplyResult(
                url=job_url,
                success=False,
                error="No suitable resume found.",
            )

        self.logger.info(f"Using matched resume PDF path: {selected_resume}")
        base_instructions = self.get_prompt(
            "apply_to_job", job_url=job_url, resume_path=selected_resume
        )

        application_agent = Agent(
            task=base_instructions,
            llm=self.llm,
            tools=self._build_tools(),
            browser=self.browser,
        )

        try:
            history = await application_agent.run(max_steps=20)
            return ApplyResult(
                url=job_url,
                success=bool(history.is_successful()),
                resume_path=selected_resume,
                steps_taken=history.number_of_steps(),
            )
        except Exception as e:
            self.logger.error(f"Job application failed for {job_url}: {e}")
            return ApplyResult(
                url=job_url,
                success=False,
                resume_path=selected_resume,
                error=str(e),
            )
        finally:
            await application_agent.close()

    async def __call__(self, payload: dict[str, Any] | WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: applies to a job within the tab semaphore."""
        if isinstance(payload, dict):
            job_url = str(payload["job_url"])
            resume_path = payload.get("resume_path")
        else:
            if not payload.fit_jobs:
                return {"results": []}
            job_url = payload.fit_jobs[0].job.url
            resume_path = payload.selected_resumes.get(job_url)

        async with self.semaphore:
            result = await self.apply_to_job(job_url, resume_path=resume_path)
        return {"results": [result]}
