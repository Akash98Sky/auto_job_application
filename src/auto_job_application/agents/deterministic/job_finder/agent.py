import asyncio
from typing import Any

from jobspy import scrape_jobs
import pandas as pd

from ....models.config import JobSearchPreferences, UserProfileConfig
from ....models.enums import AgentName
from ....models.workflow import JobPosting, WorkflowState
from ....services.logger import LoggerService
from ...base import BaseAgent


def _clean_str(value: Any) -> str:
    """Converts a DataFrame cell value to a clean string, treating NaN/None as empty."""
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


class JobFinder(BaseAgent):
    """Discovers matching job postings deterministically using python-jobspy."""

    name: str = AgentName.SEARCH_JOBS

    def __init__(
        self,
        user_profile: UserProfileConfig | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        super().__init__(logger_service=logger_service)
        self.preferences: JobSearchPreferences = (user_profile or UserProfileConfig()).job_search

    def _build_scrape_kwargs(self, query: str, limit: int) -> dict[str, Any]:
        prefs = self.preferences
        kwargs: dict[str, Any] = {
            "site_name": prefs.sites,
            "search_term": query,
            "results_wanted": limit,
            "distance": prefs.distance,
            "is_remote": prefs.is_remote,
            "country_indeed": prefs.country_indeed,
            "linkedin_fetch_description": prefs.linkedin_fetch_description,
            "easy_apply": prefs.easy_apply,
            "verbose": 0,
        }
        if prefs.location:
            kwargs["location"] = prefs.location
        if prefs.job_type:
            kwargs["job_type"] = prefs.job_type
        if prefs.hours_old is not None:
            kwargs["hours_old"] = prefs.hours_old
        if prefs.proxies:
            kwargs["proxies"] = prefs.proxies
        return kwargs

    async def search_jobs(self, query: str, limit: int = 5) -> list[JobPosting]:
        """Searches job boards via JobSpy and returns populated JobPosting models."""
        self.logger.info(
            f"Searching jobs via JobSpy for query='{query}' (sites={self.preferences.sites}, limit={limit})"
        )
        scrape_kwargs = self._build_scrape_kwargs(query, limit)

        try:
            df: pd.DataFrame = await asyncio.to_thread(scrape_jobs, **scrape_kwargs)
        except Exception as e:
            self.logger.error(f"JobSpy search failed: {e}", exc_info=True)
            return []

        if df is None or df.empty:
            self.logger.warning("JobSpy returned no matching job postings.")
            return []

        postings: list[JobPosting] = []
        for _, row in df.iterrows():
            url = _clean_str(row.get("job_url_direct")) or _clean_str(row.get("job_url"))
            if not url.startswith("http"):
                continue
            postings.append(
                JobPosting(
                    url=url,
                    title=_clean_str(row.get("title")),
                    company=_clean_str(row.get("company")),
                    description=_clean_str(row.get("description")),
                )
            )
            if len(postings) >= limit:
                break

        self.logger.info(f"Discovered {len(postings)} job postings via JobSpy.")
        return postings

    async def __call__(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node entry point: searches for jobs matching ``state.query``."""
        if not state.query:
            return {"errors": ["No search query provided for job search."]}
        postings = await self.search_jobs(state.query, limit=state.max_jobs * 2)
        return {"discovered_jobs": postings}
