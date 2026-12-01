from pathlib import Path

from browser_use.llm import ChatOpenAI
from pydantic_ai import Agent as PydanticAgent
from pypdf import PdfReader

from ...config import GROQ_API_KEY, RESUME_AGENT_GROQ_MODEL, RESUMES_DIR
from ...logger_config import get_logger
from ..base import BaseAgent

logger = get_logger(__name__)


class ResumeManagerAgent(BaseAgent):
    """
    Manages loading, parsing, and ranking applicant resumes against a job description.
    Uses PyPDF for PDF parsing and Groq LLM for resume matching and ranking.

    Inherits:
        BaseAgent
    """

    def __init__(self, resumes_dir: str = RESUMES_DIR, llm: ChatOpenAI | None = None) -> None:
        """
        Initializes the ResumeManagerAgent with a specified resumes directory and LLM client.

        Args:
            resumes_dir (str): Path to the directory containing resume PDF files.
            llm (ChatOpenAI, optional): An optional pre-initialized ChatOpenAI instance.
        """
        self.resumes_dir = Path(resumes_dir)
        self.resumes_dir.mkdir(parents=True, exist_ok=True)
        self.resumes: dict[str, str] = {}  # Dictionary mapping file path to extracted text
        super().__init__()

        # Initialize an LLM for ranking, or use the one provided
        self.llm = llm or ChatOpenAI(
            model=RESUME_AGENT_GROQ_MODEL,
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_API_KEY,
            temperature=0,
        )

    def load_resumes(self) -> None:
        """
        Scans the resumes directory and extracts text from all PDF files.
        Populates self.resumes with absolute paths mapped to extracted text content.
        """
        self.logger.info(f"Loading resumes from {self.resumes_dir}...")
        for pdf_path in self.resumes_dir.glob("*.pdf"):
            try:
                reader = PdfReader(pdf_path)
                text = ""
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
                self.resumes[str(pdf_path)] = text
                self.logger.info(f"Successfully loaded resume: {pdf_path.name}")
            except Exception as e:
                self.logger.error(f"Failed to load resume {pdf_path.name}: {e}")

    @property
    def data_dir(self) -> Path:
        """
        Returns the path to the resumes directory.

        Returns:
            Path: Path to the resumes directory.
        """
        return self.resumes_dir

    def list_resume_paths(self) -> list[str]:
        """
        Returns resolved absolute paths for all loaded resumes (or PDFs in resumes_dir).

        Returns:
            list[str]: List of absolute path strings to resume PDF files.
        """
        if self.resumes:
            return [str(Path(path).resolve()) for path in self.resumes]
        if not self.resumes_dir.exists():
            return []
        return [str(pdf_path.resolve()) for pdf_path in self.resumes_dir.glob("*.pdf")]

    async def get_best_resume(self, job_description: str) -> str:
        """
        Ranks all loaded resumes against the given job description using an LLM.
        Returns the absolute file path to the best-matching resume PDF.

        Args:
            job_description (str): Text of the target job description to match against.

        Returns:
            str: Absolute path to the best-matching resume PDF file.

        Raises:
            ValueError: If no resumes have been loaded prior to calling.
        """
        if not self.resumes:
            raise ValueError("No resumes loaded. Please load resumes before calling this method.")

        if len(self.resumes) == 1:
            best_resume = next(iter(self.resumes.keys()))
            self.logger.info(f"Only one resume found: {Path(best_resume).name}")
            return str(Path(best_resume).absolute())

        resumes_text = ""
        for i, (path, text) in enumerate(self.resumes.items()):
            resumes_text += f"Resume ID: {i}\nFile: {path}\nContent:\n{text[:2000]}\n\n"  # truncating content for context length

        try:
            prompt = self.get_prompt(
                "resume_rank",
                resumes_text=resumes_text,
                job_description=job_description[:2000],
            )
            rank_agent = PydanticAgent(model=self.llm.pydantic_model())
            result = await rank_agent.run(prompt)

            selected_id_str = str(result.output).strip()
            self.logger.info(f"LLM Selected Resume ID: {selected_id_str}")

            try:
                selected_id = int(selected_id_str)
                selected_path = list(self.resumes.keys())[selected_id]
                return str(Path(selected_path).absolute())
            except (ValueError, IndexError):
                self.logger.warning(
                    f"Could not parse or resolve selected ID: {selected_id_str}. Falling back to default."
                )
                return str(Path(next(iter(self.resumes.keys()))).absolute())
        except Exception as e:
            self.logger.error(f"Error ranking resumes: {e}")
            return str(Path(next(iter(self.resumes.keys()))).absolute())


if __name__ == "__main__":
    import asyncio

    from dotenv import load_dotenv

    load_dotenv()

    async def run_test() -> None:
        rm = ResumeManagerAgent()
        rm.load_resumes()
        if rm.resumes:
            best_resume_path = await rm.get_best_resume(
                "Need a Python Django Developer with AWS experience"
            )
            logger.info(f"Best resume selected: {best_resume_path}")
        else:
            logger.warning("No resumes loaded. Place PDFs in resumes directory to test.")

    asyncio.run(run_test())
