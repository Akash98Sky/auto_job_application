from browser_use.llm import ChatOpenAI

from ..config import (
    BROWSER_AGENT_COHERE_MODEL,
    COHERE_API_KEY,
    COHERE_BASE_URL,
    GROQ_API_KEY,
    RESUME_AGENT_GROQ_MODEL,
)
from ..llm import CohereCompatChatOpenAI


class LLMProviderService:
    """Factory service providing configured LLM clients for agents."""

    def get_browser_llm(self) -> ChatOpenAI:
        """Returns the Cohere-compatible ChatOpenAI model for browser/fit agents."""
        return CohereCompatChatOpenAI(
            base_url=COHERE_BASE_URL,
            model=BROWSER_AGENT_COHERE_MODEL,
            api_key=COHERE_API_KEY,
            reasoning_effort="low",
        )

    def get_resume_llm(self) -> ChatOpenAI:
        """Returns the Groq-backed ChatOpenAI model for resume ranking."""
        return ChatOpenAI(
            model=RESUME_AGENT_GROQ_MODEL,
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_API_KEY,
            temperature=0,
        )
