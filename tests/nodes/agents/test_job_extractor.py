from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.nodes.agents.job_extractor import JobExtractor


@pytest.mark.asyncio
async def test_job_extractor_success() -> None:
    mock_history = MagicMock()
    mock_history.is_successful.return_value = True
    mock_history.final_result.return_value = "Senior Python Developer role."

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()

    extractor = JobExtractor(browser=MagicMock(), llm=MagicMock())
    with patch("auto_job_application.nodes.agents.job_extractor.agent.Agent", return_value=mock_agent):
        jd = await extractor.extract_job_description("https://example.com/jobs/1")

    assert jd == "Senior Python Developer role."
    mock_agent.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_job_extractor_fallback_on_error() -> None:
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(side_effect=RuntimeError("Timeout"))
    mock_agent.close = AsyncMock()

    extractor = JobExtractor(browser=MagicMock(), llm=MagicMock())
    with patch("auto_job_application.nodes.agents.job_extractor.agent.Agent", return_value=mock_agent):
        jd = await extractor.extract_job_description("https://example.com/jobs/1")

    assert jd == "General Job Description"
    mock_agent.close.assert_awaited_once()
