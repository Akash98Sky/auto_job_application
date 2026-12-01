from abc import ABC, abstractmethod
from typing import Any

from ..services.logger import LoggerService


class BaseAgent(ABC):
    """Abstract base class for all executable workflow agents (LLM and deterministic)."""

    name: str = "base_agent"

    def __init__(self, logger_service: LoggerService = LoggerService()) -> None:
        self.logger = logger_service.get_logger(self.__class__.__name__)
        self.logger.info(f"Initialized agent: {self.__class__.__name__}")

    @abstractmethod
    async def __call__(self, state: Any) -> dict[str, Any]:
        """Executes the agent against the given workflow state or payload."""
        raise NotImplementedError

    async def close(self) -> None:
        """Asynchronously releases active resources held by the agent."""
        self.logger.debug(f"No custom teardown defined for: {self.__class__.__name__}")
