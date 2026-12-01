import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from auto_job_application.models.llm_responses import JobFitAnalysis
from auto_job_application.models.workflow import (
    ApplyResult,
    JobFitResult,
    JobPosting,
    WorkflowState,
)
from auto_job_application.workflows.nodes import (
    make_apply_job_node,
    make_extract_and_filter_node,
    make_extract_jd_node,
    make_load_profile_node,
    make_search_jobs_node,
    make_select_resume_node,
)


def _mock_runtime() -> MagicMock:
    runtime = MagicMock()
    runtime.semaphore = asyncio.Semaphore(2)
    runtime.knowledge_base = MagicMock()
    runtime.knowledge_base.get_profile_summary = MagicMock(return_value="5 years Python")
    runtime.resume_manager = MagicMock()
    runtime.resume_manager.get_best_resume = AsyncMock(return_value="/resumes/cv.pdf")
    runtime.search_agent = MagicMock()
    runtime.search_agent.search_jobs = AsyncMock(
        return_value=[JobPosting(url="https://example.com/1")]
    )
    runtime.search_agent.analyze_job_fit = AsyncMock(
        return_value=JobFitAnalysis(is_fit=True, reasoning="Good fit")
    )
    runtime.application_agent = MagicMock()
    runtime.application_agent.extract_job_description = AsyncMock(return_value="Python JD")
    runtime.application_agent.apply_to_job = AsyncMock(
        return_value=ApplyResult(url="https://example.com/1", success=True, steps_taken=5)
    )
    return runtime


@pytest.mark.asyncio
async def test_load_profile_node() -> None:
    runtime = _mock_runtime()
    node = make_load_profile_node(runtime)
    update = await node(WorkflowState())
    assert update == {"profile_summary": "5 years Python"}


@pytest.mark.asyncio
async def test_search_jobs_node() -> None:
    runtime = _mock_runtime()
    node = make_search_jobs_node(runtime)
    update = await node(WorkflowState(query="Python Dev", max_jobs=3))
    assert len(update["discovered_jobs"]) == 1
    assert update["discovered_jobs"][0].url == "https://example.com/1"


@pytest.mark.asyncio
async def test_extract_and_filter_node() -> None:
    runtime = _mock_runtime()
    node = make_extract_and_filter_node(runtime)
    state = WorkflowState(
        profile_summary="5 years Python",
        discovered_jobs=[JobPosting(url="https://example.com/1")],
    )
    update = await node(state)
    assert len(update["fit_jobs"]) == 1
    assert update["fit_jobs"][0].job.description == "Python JD"


@pytest.mark.asyncio
async def test_extract_jd_and_select_resume_nodes() -> None:
    runtime = _mock_runtime()
    jd_node = make_extract_jd_node(runtime)
    jd_update = await jd_node(WorkflowState(target_urls=["https://example.com/1"]))
    assert len(jd_update["fit_jobs"]) == 1

    resume_node = make_select_resume_node(runtime)
    state = WorkflowState(fit_jobs=[JobFitResult(job=JobPosting(url="https://example.com/1", description="Python JD"), is_fit=True, reasoning="Target")])
    resume_update = await resume_node(state)
    assert resume_update["selected_resumes"] == {"https://example.com/1": "/resumes/cv.pdf"}


@pytest.mark.asyncio
async def test_apply_job_node_with_send_payload() -> None:
    runtime = _mock_runtime()
    node = make_apply_job_node(runtime)
    update = await node({"job_url": "https://example.com/1", "resume_path": "/resumes/cv.pdf"})
    assert len(update["results"]) == 1
    assert update["results"][0].success is True
