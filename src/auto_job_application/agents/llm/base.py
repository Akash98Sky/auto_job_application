from abc import ABC
from pathlib import Path
from typing import Any

from ..base import BaseAgent

PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class BaseLLMAgent(BaseAgent, ABC):
    """Base class for LLM-driven autonomous agents with prompt template loading."""

    def get_prompt(self, name: str, **kwargs: Any) -> str:
        """
        Loads a prompt template from ``src/auto_job_application/prompts/`` and
        applies the given keyword values.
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
