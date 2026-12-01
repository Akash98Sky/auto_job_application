from pathlib import Path
from typing import Any

from ..logger_config import get_logger

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


class BaseAgent:
    """
    Standard Base Agent class representing the core interface and shared attributes
    for all autonomous agents in the auto_job_application system.

    Attributes:
        logger (logging.Logger): An initialized logger instance named after the inheriting class.
    """

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)
        self.logger.info(f"Initialized agent: {self.__class__.__name__}")

    def get_prompt(self, name: str, **kwargs: Any) -> str:
        """
        Loads a prompt template from ``src/auto_job_application/prompts/`` and
        applies the given keyword values.

        Args:
            name (str): Template name (with or without ``.md`` / ``.txt`` extension).
            **kwargs (Any): Values to interpolate into the template.

        Returns:
            str: Rendered prompt string.

        Raises:
            FileNotFoundError: If no matching prompt template file exists.
            KeyError: If a required template placeholder is missing from ``kwargs``.
        """
        candidates = [PROMPTS_DIR / name]
        if not Path(name).suffix:
            candidates.extend([PROMPTS_DIR / f"{name}.md", PROMPTS_DIR / f"{name}.txt"])

        template_path = next((p for p in candidates if p.is_file()), None)
        if template_path is None:
            raise FileNotFoundError(
                f"Prompt template '{name}' not found in {PROMPTS_DIR}"
            )

        template = template_path.read_text(encoding="utf-8")
        return template.format(**kwargs) if kwargs else template

    async def close(self) -> None:
        """
        Asynchronously closes active resources, releases file locks,
        and shuts down browser instances or database connections held by the agent.
        """
        self.logger.debug(f"No custom teardown defined for: {self.__class__.__name__}")
