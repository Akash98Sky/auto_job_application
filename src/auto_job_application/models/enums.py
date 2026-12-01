from enum import StrEnum


class WorkflowName(StrEnum):
    """Canonical workflow identifiers."""

    SEARCH_AND_APPLY = "search_and_apply"
    APPLY_URLS = "apply_urls"
    SEARCH_ONLY = "search_only"


class AgentName(StrEnum):
    """Canonical agent node identifiers."""

    LOAD_PROFILE = "load_profile"
    SEARCH_JOBS = "search_jobs"
    EXTRACT_JD = "extract_jd"
    FILTER_FIT = "filter_fit"
    SELECT_RESUME = "select_resume"
    APPLY_JOB = "apply_job"
