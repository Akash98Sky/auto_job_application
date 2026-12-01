from pathlib import Path
from typing import Any

from browser_use.llm import ChatOpenAI
from pydantic_ai import Agent as PydanticAgent

from ....models.enums import AgentName
from ....models.workflow import WorkflowState
from ....services.llm_providers import LLMProviderService
from ....services.logger import LoggerService
from ....services.resume_storage import ResumeStorageService
from ..base import BaseLLMAgent


class ResumeRanker(BaseLLMAgent):
    """Ranks applicant resumes from ResumeStorageService against a job description."""

    name: str = AgentName.SELECT_RESUME

    def __init__(
        self,
        storage: ResumeStorageService | None = None,
        llm: ChatOpenAI | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.storage = storage or ResumeStorageService(logger_service=logger_service)
        super().__init__(logger_service=logger_service)
        self.llm = llm or LLMProviderService().get_resume_llm()

    async def get_best_resume(self, job_description: str) -> str:
        """Selects and returns the absolute path to the best-matching resume PDF."""
        resumes = self.storage.resumes
        if not resumes:
            resumes = self.storage.load_resumes()
        if not resumes:
            raise ValueError("No resumes loaded. Please load resumes before calling this method.")

        if len(resumes) == 1:
            best_resume = next(iter(resumes.keys()))
            self.logger.info(f"Only one resume found: {Path(best_resume).name}")
            return str(Path(best_resume).resolve())

        resumes_text = ""
        for i, (path, text) in enumerate(resumes.items()):
            resumes_text += f"Resume ID: {i}\nFile: {path}\nContent:\n{text[:2000]}\n\n"

        try:
            prompt = self.get_prompt(
                "resume_rank",
                resumes_text=resumes_text,
                job_description=job_description[:2000],
            )
            rank_agent = PydanticAgent(model=self.llm.pydantic_model())
            result = await rank_agent.run(prompt)

            selected_id_str = result.output.strip()
            self.logger.info(f"LLM Selected Resume ID: {selected_id_str}")

            try:
                selected_id = int(selected_id_str)
                selected_path = list(resumes.keys())[selected_id]
                return str(Path(selected_path).resolve())
            except (ValueError, IndexError):
                self.logger.warning(
                    f"Could not parse or resolve selected ID: {selected_id_str}. Falling back to default."
                )
                return str(Path(next(iter(resumes.keys()))).resolve())
        except Exception as e:
            self.logger.error(f"Error ranking resumes: {e}")
            return str(Path(next(iter(resumes.keys()))).resolve())

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: selects the best resume for each fitting job."""
        selected: dict[str, str] = dict(state.selected_resumes)
        errors: list[str] = []
        for fit_result in state.fit_jobs:
            url = fit_result.job.url
            if url in selected:
                continue
            jd = fit_result.job.description or f"Job at {url}"
            try:
                selected[url] = await self.get_best_resume(jd)
            except Exception as e:
                self.logger.warning(f"Resume selection failed for {url}: {e}")
                errors.append(f"Resume selection failed for {url}: {e}")
        return {"selected_resumes": selected, **({"errors": errors} if errors else {})}
