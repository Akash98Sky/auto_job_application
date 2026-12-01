from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.workflows.runtime import WorkflowRuntime


@pytest.mark.asyncio
async def test_workflow_runtime_create_and_close() -> None:
    """Verify WorkflowRuntime wires independent agents and closes all resources."""
    mock_pool = MagicMock()
    mock_browser = MagicMock()
    mock_pool.get_or_create = AsyncMock(return_value=mock_browser)
    mock_pool.close_all = AsyncMock()

    mock_kb = MagicMock()
    mock_kb.load_from_directory = MagicMock()
    mock_kb.query = MagicMock(return_value="facts")
    mock_kb.close = AsyncMock()

    mock_rm = MagicMock()
    mock_rm.load_resumes = MagicMock()
    mock_rm.list_resume_paths = MagicMock(return_value=["/resumes/cv.pdf"])
    mock_rm.close = AsyncMock()

    mock_search = MagicMock()
    mock_search.close = AsyncMock()

    mock_apply = MagicMock()
    mock_apply.close = AsyncMock()

    with (
        patch("auto_job_application.workflows.runtime.SessionPool", return_value=mock_pool),
        patch("auto_job_application.workflows.runtime.KnowledgeBaseAgent", return_value=mock_kb),
        patch("auto_job_application.workflows.runtime.ResumeManagerAgent", return_value=mock_rm),
        patch("auto_job_application.workflows.runtime.JobSearchAgent", return_value=mock_search),
        patch(
            "auto_job_application.workflows.runtime.JobApplicationAgent", return_value=mock_apply
        ) as mock_apply_cls,
    ):
        async with await WorkflowRuntime.create(max_tabs=3) as runtime:
            assert runtime.max_tabs == 3
            assert runtime.semaphore._value == 3
            mock_apply_cls.assert_called_once_with(
                browser=mock_browser,
                fact_lookup=mock_kb.query,
                available_file_paths=["/resumes/cv.pdf"],
            )

    mock_search.close.assert_awaited_once()
    mock_apply.close.assert_awaited_once()
    mock_kb.close.assert_awaited_once()
    mock_rm.close.assert_awaited_once()
    mock_pool.close_all.assert_awaited_once()
