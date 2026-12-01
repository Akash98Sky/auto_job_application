from typing import Any

from browser_use.llm import ChatOpenAI
from pydantic_ai import Agent as PydanticAgent

from ....models.enums import AgentName
from ....models.llm_responses import JobFitAnalysis
from ....models.workflow import JobFitResult, WorkflowState
from ....services.llm_providers import LLMProviderService
from ....services.logger import LoggerService
from ..base import BaseLLMAgent


class JobFitAnalyzer(BaseLLMAgent):
    """Evaluates whether job descriptions fit an applicant profile using an LLM."""

    name: str = AgentName.FILTER_FIT

    def __init__(
        self,
        llm: ChatOpenAI | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        super().__init__(logger_service=logger_service)
        self.llm = llm or LLMProviderService().get_browser_llm()

    async def analyze_job_fit(
        self, job_description: str, profile_summary: str = ""
    ) -> JobFitAnalysis:
        """Analyzes if ``job_description`` fits the applicant's ``profile_summary``."""
        self.logger.info("Analyzing job fit against applicant profile summary...")
        summary_text = profile_summary or "No applicant profile summary provided."
        prompt = self.get_prompt(
            "job_search_fit",
            profile_summary=summary_text,
            job_description=job_description,
        )

        try:
            fit_agent = PydanticAgent(
                model=self.llm.pydantic_model(),
                output_type=JobFitAnalysis,
            )
            response = await fit_agent.run(prompt)
            result = response.output
            self.logger.info(f"Fit analysis result: {result.is_fit} - {result.reasoning}")
            return result
        except Exception as e:
            self.logger.error(f"Error occurred during job fit analysis: {e}")
            return JobFitAnalysis(
                is_fit=True, reasoning="Defaulting to True due to analysis error."
            )

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: filters ``discovered_jobs`` for fit."""
        fit_results: list[JobFitResult] = []
        for posting in state.discovered_jobs:
            jd = posting.description or f"Job at {posting.url}"
            fit = await self.analyze_job_fit(jd, profile_summary=state.profile_summary)
            if fit.is_fit:
                fit_results.append(
                    JobFitResult(job=posting, is_fit=True, reasoning=fit.reasoning)
                )
                if len(fit_results) >= state.max_jobs:
                    break
        return {"fit_jobs": fit_results}
