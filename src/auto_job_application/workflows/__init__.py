from .apply_urls import ApplyUrlsWorkflow
from .base import BaseWorkflow
from .search_and_apply import SearchAndApplyWorkflow
from .search_only import SearchOnlyWorkflow

WORKFLOWS: tuple[type[BaseWorkflow], ...] = (
    SearchAndApplyWorkflow,
    ApplyUrlsWorkflow,
    SearchOnlyWorkflow,
)

__all__ = [
    "WORKFLOWS",
    "ApplyUrlsWorkflow",
    "BaseWorkflow",
    "SearchAndApplyWorkflow",
    "SearchOnlyWorkflow",
]
