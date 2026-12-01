from pathlib import Path

from pypdf import PdfReader

from ..models.config import DataConfig
from .logger import LoggerService


class ResumeStorageService:
    """Discovers resume PDFs on disk, extracts text, and resolves absolute paths."""

    def __init__(
        self,
        config: DataConfig | None = None,
        resumes_dir: str | Path | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.config = config or DataConfig()
        self.logger = logger_service.get_logger(self.__class__.__name__)
        self.resumes_dir = Path(resumes_dir or self.config.resumes_dir)
        self.resumes_dir.mkdir(parents=True, exist_ok=True)
        self.resumes: dict[str, str] = {}

    def load_resumes(self) -> dict[str, str]:
        """Scans ``resumes_dir`` for PDFs, extracts text, and caches path -> text."""
        self.logger.info(f"Loading resumes from {self.resumes_dir}...")
        self.resumes.clear()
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
        return self.resumes

    def list_resume_paths(self) -> list[str]:
        """Returns resolved absolute paths for all loaded or discovered PDFs."""
        if self.resumes:
            return [str(Path(path).resolve()) for path in self.resumes]
        if not self.resumes_dir.exists():
            return []
        return [str(pdf_path.resolve()) for pdf_path in self.resumes_dir.glob("*.pdf")]
