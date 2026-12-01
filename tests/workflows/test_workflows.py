import asyncio
from unittest.mock import AsyncMock, MagicMock

from langgraph.checkpoint.memory import MemorySaver
import pytest

from auto_job_application.models.llm_responses import JobFitAnalysis
from auto_job_application.models.workflow import ApplyResult, JobPosting, WorkflowState
from auto_job_application.workflows import get_workflow_builder, run_workflow


def _build_mock_runtime(max_tabs: int = 2) -> MagicMock:
    runtime = MagicMock()
    runtime.max_tabs = max_tabs
    runtime.semaphore = asyncio.Semaphore(max_tabs)
    runtime.close = AsyncMock()

    runtime.knowledge_base = MagicMock()
    runtime.knowledge_base.get_profile_summary = MagicMock(return_value="5 years Python & AWS")

    runtime.resume_manager = MagicMock()
    runtime.resume_manager.get_best_resume = AsyncMock(return_value="/resumes/python_cv.pdf")

    runtime.search_agent = MagicMock()
    runtime.search_agent.search_jobs = AsyncMock(
        return_value=[
            JobPosting(url="https://example.com/jobs/1"),
            JobPosting(url="https://example.com/jobs/2"),
        ]
    )

    async def fake_fit(jd: str, profile_summary: str = "") -> JobFitAnalysis:
        if "no-fit" in jd:
            return JobFitAnalysis(is_fit=False, reasoning="Mismatch")
        return JobFitAnalysis(is_fit=True, reasoning="Strong match")

    runtime.search_agent.analyze_job_fit = AsyncMock(side_effect=fake_fit)

    async def fake_extract(url: str) -> str:
        return "no-fit Java role" if url.endswith("/2") else "Python backend role"

    async def fake_apply(url: str, resume_path: str | None = None) -> ApplyResult:
        return ApplyResult(
            url=url,
            success=True,
            resume_path=resume_path,
            steps_taken=6,
        )

    runtime.application_agent = MagicMock()
    runtime.application_agent.extract_job_description = AsyncMock(side_effect=fake_extract)
    runtime.application_agent.apply_to_job = AsyncMock(side_effect=fake_apply)

    return runtime


@pytest.mark.asyncio
async def test_search_and_apply_workflow() -> None:
    """Verify search_and_apply filters non-fitting jobs and applies to fitting jobs."""
    runtime = _build_mock_runtime(max_tabs=2)
    final_state = await run_workflow(
        "search_and_apply",
        WorkflowState(query="Python Engineer", max_jobs=5),
        runtime=runtime,
    )

    assert final_state.profile_summary == "5 years Python & AWS"
    assert len(final_state.discovered_jobs) == 2
    assert len(final_state.fit_jobs) == 1
    assert final_state.fit_jobs[0].job.url == "https://example.com/jobs/1"
    assert len(final_state.results) == 1
    assert final_state.results[0].success is True
    assert final_state.results[0].resume_path == "/resumes/python_cv.pdf"


@pytest.mark.asyncio
async def test_apply_urls_workflow_parallel_tabs() -> None:
    """Verify apply_urls fans out across multiple target URLs and aggregates results."""
    runtime = _build_mock_runtime(max_tabs=2)
    final_state = await run_workflow(
        "apply_urls",
        WorkflowState(
            target_urls=[
                "https://example.com/jobs/1",
                "https://example.com/jobs/3",
            ],
            max_jobs=5,
        ),
        runtime=runtime,
    )

    assert len(final_state.results) == 2
    assert {r.url for r in final_state.results} == {
        "https://example.com/jobs/1",
        "https://example.com/jobs/3",
    }
    assert all(r.success for r in final_state.results)


@pytest.mark.asyncio
async def test_search_only_workflow() -> None:
    """Verify search_only discovers and filters jobs without calling apply_to_job."""
    runtime = _build_mock_runtime()
    final_state = await run_workflow(
        "search_only",
        WorkflowState(query="Python Engineer", max_jobs=5),
        runtime=runtime,
    )

    assert len(final_state.fit_jobs) == 1
    assert final_state.results == []
    runtime.application_agent.apply_to_job.assert_not_awaited()


@pytest.mark.asyncio
async def test_workflow_with_memory_checkpointer() -> None:
    """Verify WorkflowState is serializable and works with a LangGraph checkpointer."""
    runtime = _build_mock_runtime()
    checkpointer = MemorySaver()
    final_state = await run_workflow(
        "search_only",
        WorkflowState(query="Python Engineer", max_jobs=5),
        runtime=runtime,
        checkpointer=checkpointer,
        config={"configurable": {"thread_id": "test-thread-1"}},
    )

    assert len(final_state.fit_jobs) == 1


def test_unknown_workflow_raises() -> None:
    """Verify requesting an unknown workflow raises ValueError with available names."""
    with pytest.raises(ValueError, match="Unknown workflow 'nonexistent'"):
        get_workflow_builder("nonexistent")
