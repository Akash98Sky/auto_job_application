from browser_use import Agent, Browser
from browser_use.llm import ChatOpenAI
from pydantic_ai import Agent as PydanticAgent

from ...config import BROWSER_AGENT_COHERE_MODEL, COHERE_API_KEY, COHERE_BASE_URL
from ...logger_config import get_logger
from ...models.llm_responses import JobFitAnalysis
from ...models.workflow import JobFitResult, JobPosting
from ..base import BaseAgent

logger = get_logger(__name__)


class JobSearchAgent(BaseAgent):
    """
    Responsible for searching, analyzing, and filtering applicable job openings.
    Uses browser-use to query job listings and NVIDIA LLM to perform fit analyses
    based on the applicant's profile summary.

    Inherits:
        BaseAgent
    """

    def __init__(
        self,
        browser: Browser,
        llm: ChatOpenAI | None = None,
    ) -> None:
        """
        Initializes the JobSearchAgent with a browser session and optional LLM.

        Args:
            browser (Browser): Active browser-use Browser instance for page automation.
            llm (ChatOpenAI, optional): Pre-initialized model instance.
        """
        self.browser = browser
        super().__init__()

        # Setup LLM resources using injected model or fallback
        self.llm = llm or ChatOpenAI(
            model=BROWSER_AGENT_COHERE_MODEL,
            base_url=COHERE_BASE_URL,
            api_key=COHERE_API_KEY,
            reasoning_effort="low",
        )

    async def analyze_job_fit(
        self, job_description: str, profile_summary: str = ""
    ) -> JobFitAnalysis:
        """
        Analyzes if a job description fits the applicant based on a provided profile summary.

        Args:
            job_description (str): Full text or snippet of the target job description.
            profile_summary (str, optional): Summary of the applicant's background and skills.

        Returns:
            JobFitAnalysis: Pydantic response model containing is_fit (bool) and reasoning (str).
        """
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
            # Resilient default: return True to avoid blocking applications on LLM failures
            return JobFitAnalysis(
                is_fit=True, reasoning="Defaulting to True due to analysis error."
            )

    async def run_job_search(self, query: str, limit: int = 5) -> list[str]:
        """
        Runs browser automation to search Google/job boards for openings matching a query.

        Args:
            query (str): Job title or search query (e.g., 'Python Developer').
            limit (int, optional): Max number of job URLs to return. Defaults to 5.

        Returns:
            list[str]: Extracted application or job description URLs.
        """
        self.logger.info(f"Initiating browser job search for query: '{query}'")

        search_instructions = self.get_prompt("job_search_query", query=query, limit=limit)

        search_agent = Agent(
            task=search_instructions,
            llm=self.llm,
            browser=self.browser,
        )

        history = await search_agent.run()
        result = history.final_result() if history.is_successful() else ""

        if not result:
            self.logger.warning("No job URLs extracted during browser search.")
            return []

        urls = [url.strip() for url in result.split(",") if url.strip().startswith("http")]
        self.logger.info(f"Successfully discovered {len(urls)} job URLs.")
        return urls[:limit]

    async def search_jobs(self, query: str, limit: int = 5) -> list[JobPosting]:
        """
        Searches for job postings matching a query and returns structured JobPosting models.

        Args:
            query (str): Job title or search query (e.g., 'Python Developer').
            limit (int, optional): Max number of job postings to return. Defaults to 5.

        Returns:
            list[JobPosting]: Discovered job postings.
        """
        urls = await self.run_job_search(query, limit=limit)
        return [JobPosting(url=url) for url in urls]

    async def search_and_filter_jobs(
        self, query: str, profile_summary: str = "", limit: int = 5
    ) -> list[JobFitResult]:
        """
        Searches for jobs and filters them based on a personalized fit analysis.

        Args:
            query (str): Job search query (e.g., 'Python Developer').
            profile_summary (str, optional): Applicant profile summary for fit evaluation.
            limit (int, optional): Maximum number of fitting jobs to return. Defaults to 5.

        Returns:
            list[JobFitResult]: Fitting job results with reasoning.
        """
        self.logger.info(f"Searching and filtering jobs for query: '{query}'")

        postings = await self.search_jobs(query, limit=limit * 2)

        filtered_jobs: list[JobFitResult] = []
        for posting in postings:
            job_description = posting.description or f"Job at {posting.url}"

            fit_analysis = await self.analyze_job_fit(
                job_description, profile_summary=profile_summary
            )

            if fit_analysis.is_fit:
                filtered_jobs.append(
                    JobFitResult(
                        job=posting,
                        is_fit=fit_analysis.is_fit,
                        reasoning=fit_analysis.reasoning,
                    )
                )

        self.logger.info(
            f"Retained {len(filtered_jobs)} fitting jobs out of {len(postings)} searched."
        )
        return filtered_jobs[:limit]
