from typing import Any

from browser_use.llm import ChatOpenAI

from ..models.config import LLMConfig


class LLMProviderService:
    """Factory service providing configured LLM clients routed by purpose."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()

    def get_llm(self, purpose: str) -> ChatOpenAI:
        """Resolves a ``ChatOpenAI`` client for ``purpose`` from ``providers`` and ``purposes``."""
        if purpose not in self.config.purposes:
            raise ValueError(f"Unknown LLM purpose '{purpose}'.")

        purpose_cfg = self.config.purposes[purpose]
        if purpose_cfg.provider not in self.config.providers:
            raise ValueError(
                f"Purpose '{purpose}' references unknown provider '{purpose_cfg.provider}'."
            )

        provider_cfg = self.config.providers[purpose_cfg.provider]
        kwargs: dict[str, Any] = {
            "base_url": provider_cfg.base_url,
            "model": purpose_cfg.model,
            "api_key": provider_cfg.api_key,
        }
        if purpose_cfg.temperature is not None:
            kwargs["temperature"] = purpose_cfg.temperature
        if purpose_cfg.reasoning_effort is not None:
            kwargs["reasoning_effort"] = purpose_cfg.reasoning_effort

        return ChatOpenAI(**kwargs)

    def get_browser_llm(self) -> ChatOpenAI:
        """Returns the configured ChatOpenAI model for browser/fit agents."""
        return self.get_llm("browser")

    def get_resume_llm(self) -> ChatOpenAI:
        """Returns the configured ChatOpenAI model for resume ranking."""
        return self.get_llm("resume")
