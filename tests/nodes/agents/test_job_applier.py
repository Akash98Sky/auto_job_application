from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.models.workflow import ApplyResult
from auto_job_application.nodes.agents.job_applier import JobApplier


@pytest.mark.asyncio
async def test_job_applier_success() -> None:
    mock_history = MagicMock()
    mock_history.is_successful.return_value = True
    mock_history.number_of_steps.return_value = 7

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()

    resume_path = str(Path("user_data/resumes/test_resume.pdf").resolve())
    applier = JobApplier(
        browser=MagicMock(),
        fact_lookup=lambda q: f"Answer for {q}",
        available_file_paths=[resume_path],
        llm=MagicMock(),
    )

    with patch("auto_job_application.nodes.agents.job_applier.agent.Agent", return_value=mock_agent):
        result = await applier.apply_to_job("https://example.com/jobs/1", resume_path=resume_path)

    assert isinstance(result, ApplyResult)
    assert result.success is True
    assert result.resume_path == resume_path
    assert result.steps_taken == 7
    mock_agent.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_job_applier_no_resume() -> None:
    applier = JobApplier(browser=MagicMock(), available_file_paths=[], llm=MagicMock())
    result = await applier.apply_to_job("https://example.com/jobs/1")
    assert result.success is False
    assert result.error == "No suitable resume found."


def test_job_applier_fallback_resumes_dir() -> None:
    with patch.object(
        JobApplier,
        "_collect_available_resumes",
        return_value=[str(Path("user_data/resumes/fallback.pdf").resolve())],
    ) as mock_collect:
        applier = JobApplier(browser=MagicMock(), llm=MagicMock())

    mock_collect.assert_called_once()
    assert Path(applier.available_file_paths[0]).name == "fallback.pdf"
