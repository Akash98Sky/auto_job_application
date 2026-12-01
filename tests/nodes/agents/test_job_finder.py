from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.models.workflow import JobPosting
from auto_job_application.nodes.agents.job_finder import JobFinder


@pytest.mark.asyncio
async def test_job_finder_run_job_search_success() -> None:
    mock_history = MagicMock()
    mock_history.is_successful.return_value = True
    mock_history.final_result.return_value = "https://linkedin.com/jobs/1, https://indeed.com/jobs/2"

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()

    finder = JobFinder(browser=MagicMock(), llm=MagicMock())
    with patch("auto_job_application.nodes.agents.job_finder.agent.Agent", return_value=mock_agent):
        postings = await finder.search_jobs("Python developer", limit=5)

    assert len(postings) == 2
    assert all(isinstance(p, JobPosting) for p in postings)
    assert postings[0].url == "https://linkedin.com/jobs/1"
    mock_agent.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_job_finder_empty_results() -> None:
    mock_history = MagicMock()
    mock_history.is_successful.return_value = False

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()

    finder = JobFinder(browser=MagicMock(), llm=MagicMock())
    with patch("auto_job_application.nodes.agents.job_finder.agent.Agent", return_value=mock_agent):
        urls = await finder.run_job_search("Python developer", limit=5)

    assert urls == []
