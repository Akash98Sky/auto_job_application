from abc import ABC, abstractmethod
from typing import Any


class BaseNode(ABC):
    """Abstract base class for all executable workflow nodes."""

    name: str = "base_node"

    @abstractmethod
    async def __call__(self, state: Any) -> dict[str, Any]:
        """Executes the node against the given workflow state or payload."""
        raise NotImplementedError
