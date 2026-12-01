from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from auto_job_application.agents.deterministic.job_finder import JobFinder
from auto_job_application.models.config import (
    JobSearchPreferences,
    UserProfileConfig,
)
from auto_job_application.models.workflow import WorkflowState


@pytest.mark.asyncio
async def test_job_finder_returns_populated_postings() -> None:
    df = pd.DataFrame(
        [
            {
                "job_url": "https://indeed.com/job/1",
                "job_url_direct": "https://company.com/careers/1",
                "title": "Python Engineer",
                "company": "Acme Corp",
                "description": "Build backend services.",
            },
            {
                "job_url": "https://linkedin.com/jobs/view/2",
                "job_url_direct": float("nan"),
                "title": "Backend Developer",
                "company": float("nan"),
                "description": float("nan"),
            },
        ]
    )
    profile = UserProfileConfig(job_search=JobSearchPreferences(sites=["indeed"], location="Remote"))
    finder = JobFinder(user_profile=profile)

    with patch("auto_job_application.agents.deterministic.job_finder.agent.scrape_jobs", return_value=df) as mock_scrape:
        postings = await finder.search_jobs("Python", limit=5)

    assert len(postings) == 2
    assert postings[0].url == "https://company.com/careers/1"
    assert postings[0].title == "Python Engineer"
    assert postings[0].company == "Acme Corp"
    assert postings[0].description == "Build backend services."
    assert postings[1].url == "https://linkedin.com/jobs/view/2"
    assert postings[1].company == ""
    assert postings[1].description == ""
    mock_scrape.assert_called_once()


@pytest.mark.asyncio
async def test_job_finder_handles_scrape_exception() -> None:
    finder = JobFinder()
    with patch(
        "auto_job_application.agents.deterministic.job_finder.agent.scrape_jobs",
        side_effect=RuntimeError("rate limited"),
    ):
        postings = await finder.search_jobs("Python", limit=5)

    assert postings == []


@pytest.mark.asyncio
async def test_job_finder_call_requires_query() -> None:
    finder = JobFinder()
    result = await finder(WorkflowState())
    assert result == {"errors": ["No search query provided for job search."]}


def test_load_user_profile_missing_file_returns_defaults(tmp_path: Path) -> None:
    profile = UserProfileConfig.model_validate_yaml(tmp_path / "nonexistent.yml", missing_ok=True)
    assert isinstance(profile, UserProfileConfig)
    assert profile.job_search.sites == ["indeed", "linkedin", "glassdoor"]
