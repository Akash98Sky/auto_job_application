from collections.abc import Callable
from pathlib import Path

from browser_use import Agent, Browser, Tools
from browser_use.llm import ChatOpenAI

from auto_job_application.config import BROWSER_AGENT_COHERE_MODEL, COHERE_API_KEY, COHERE_BASE_URL

from ...llm import CohereCompatChatOpenAI
from ...logger_config import get_logger
from ...models.workflow import ApplyResult
from ..base import BaseAgent

logger = get_logger(__name__)


class JobApplicationAgent(BaseAgent):
    """
    Responsible for extracting job descriptions and applying to jobs automatically.
    Uses browser-use Agent for page automation and an optional fact_lookup callback
    for answering applicant profile questions.

    Inherits:
        BaseAgent
    """

    def __init__(
        self,
        browser: Browser,
        fact_lookup: Callable[[str], str] | None = None,
        available_file_paths: list[str] | None = None,
        llm: ChatOpenAI | None = None,
    ) -> None:
        """
        Initializes the JobApplicationAgent with a browser instance and optional callbacks/paths.

        Args:
            browser (Browser): Active browser-use Browser instance for page automation.
            fact_lookup (Callable[[str], str], optional): Callback to query applicant facts.
            available_file_paths (list[str], optional): Pre-resolved resume file paths.
                When omitted, discovers PDFs in ``user_data/resumes/``.
            llm (ChatOpenAI, optional): Pre-initialized model instance.
        """
        self.browser = browser
        self.fact_lookup = fact_lookup
        super().__init__()

        self.llm = llm or CohereCompatChatOpenAI(
            base_url=COHERE_BASE_URL,
            model=BROWSER_AGENT_COHERE_MODEL,
            api_key=COHERE_API_KEY,
            reasoning_effort="low",
        )

        if available_file_paths is not None:
            self.available_file_paths = [str(Path(p).resolve()) for p in available_file_paths]
        else:
            self.available_file_paths = self._collect_available_resumes()

    def _collect_available_resumes(self) -> list[str]:
        """
        Discovers all PDF resume files in the user_data/resumes/ directory
        and returns their absolute paths as strings.

        Returns:
            list[str]: List of absolute paths to resume PDF files.
                Returns empty list if directory doesn't exist or no PDFs found.
        """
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
        """
        Creates a browser-use Tools configuration and registers `query_knowledge_base`
        so the browser agent can query applicant facts on demand.

        Returns:
            Tools: Browser-use Tools object with query_knowledge_base registered.
        """
        tools = Tools()
        lookup = self.fact_lookup

        @tools.action(
            "Query the applicant's knowledge base to retrieve facts about their "
            "background, education, employment history, skills, or any other personal "
            "information needed to fill the job application form.",
        )
        def query_knowledge_base(question: str) -> str:
            """
            Queries the applicant fact provider for specific information.

            Args:
                question (str): A natural-language question about the applicant.

            Returns:
                str: Relevant facts retrieved for the applicant, or a fallback message.
            """
            if lookup is None:
                return "No knowledge base lookup configured."
            return lookup(question)

        return tools

    async def extract_job_description(self, job_url: str) -> str:
        """
        Navigates to ``job_url`` and extracts the core job description text.

        Args:
            job_url (str): Absolute URL of the target job posting.

        Returns:
            str: Extracted job description text, or a default fallback string on failure.
        """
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

    async def apply_to_job(
        self, job_url: str, resume_path: str | None = None
    ) -> ApplyResult:
        """
        Applies to the job at ``job_url`` using the provided (or default) resume path.

        Args:
            job_url (str): Absolute URL of the target job application form.
            resume_path (str, optional): Absolute path to the resume PDF to upload.
                Falls back to the first available resume path if omitted.

        Returns:
            ApplyResult: Structured outcome of the job application attempt.
        """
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
