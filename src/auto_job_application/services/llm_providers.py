from browser_use.llm import ChatOpenAI

from ..models.config import LLMConfig


class LLMProviderService:
    """Factory service providing configured LLM clients for agents."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()

    def get_browser_llm(self) -> ChatOpenAI:
        """Returns the Cohere-compatible ChatOpenAI model for browser/fit agents."""
        return ChatOpenAI(
            base_url=self.config.groq.base_url,
            model=self.config.groq.browser_model,
            api_key=self.config.groq.api_key,
            reasoning_effort="medium",
        )

    def get_resume_llm(self) -> ChatOpenAI:
        """Returns the Groq-backed ChatOpenAI model for resume ranking."""
        return ChatOpenAI(
            model=self.config.groq.resume_model,
            base_url=self.config.groq.base_url,
            api_key=self.config.groq.api_key,
            temperature=0,
        )
