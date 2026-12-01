from typing import Any
from unittest.mock import AsyncMock, MagicMock

from langgraph.checkpoint.memory import MemorySaver
import pytest

from auto_job_application.container import ApplicationContainer
from auto_job_application.main import run_workflow, validate_workflow_name
from auto_job_application.models.llm_responses import JobFitAnalysis
from auto_job_application.models.workflow import ApplyResult, JobPosting, WorkflowState
from auto_job_application.nodes.base import BaseNode
from auto_job_application.workflows import (
    ApplyUrlsWorkflow,
    SearchAndApplyWorkflow,
    SearchOnlyWorkflow,
)


class _StubNode(BaseNode):
    def __init__(self, name: str, fn: Any) -> None:
        self.name = name
        self._fn = fn

    async def __call__(self, state: Any) -> dict[str, Any]:
        return await self._fn(state)  # type: ignore[no-any-return]


def _make_stub_nodes() -> dict[str, BaseNode]:
    async def load_profile(state: WorkflowState) -> dict[str, Any]:
        return {"profile_summary": "5 years Python & AWS"}

    async def search_jobs(state: WorkflowState) -> dict[str, Any]:
        return {
            "discovered_jobs": [
                JobPosting(url="https://example.com/jobs/1"),
                JobPosting(url="https://example.com/jobs/2"),
            ]
        }

    async def extract_jd(state: WorkflowState) -> dict[str, Any]:
        if state.discovered_jobs:
            return {
                "discovered_jobs": [
                    p.model_copy(
                        update={
                            "description": "no-fit Java role"
                            if p.url.endswith("/2")
                            else "Python backend role"
                        }
                    )
                    for p in state.discovered_jobs
                ]
            }
        from auto_job_application.models.workflow import JobFitResult

        postings = [JobPosting(url=u, description="Python backend role") for u in state.target_urls]
        return {
            "discovered_jobs": postings,
            "fit_jobs": [
                JobFitResult(job=p, is_fit=True, reasoning="Explicit URL") for p in postings
            ],
        }

    async def filter_fit(state: WorkflowState) -> dict[str, Any]:
        from auto_job_application.models.workflow import JobFitResult

        fits = []
        for p in state.discovered_jobs:
            analysis = (
                JobFitAnalysis(is_fit=False, reasoning="Mismatch")
                if "no-fit" in p.description
                else JobFitAnalysis(is_fit=True, reasoning="Strong match")
            )
            if analysis.is_fit:
                fits.append(JobFitResult(job=p, is_fit=True, reasoning=analysis.reasoning))
        return {"fit_jobs": fits}

    async def select_resume(state: WorkflowState) -> dict[str, Any]:
        return {
            "selected_resumes": {
                fr.job.url: "/resumes/python_cv.pdf" for fr in state.fit_jobs
            }
        }

    async def apply_job(payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "results": [
                ApplyResult(
                    url=payload["job_url"],
                    success=True,
                    resume_path=payload.get("resume_path"),
                    steps_taken=6,
                )
            ]
        }

    return {
        "load_profile": _StubNode("load_profile", load_profile),
        "search_jobs": _StubNode("search_jobs", search_jobs),
        "extract_jd": _StubNode("extract_jd", extract_jd),
        "filter_fit": _StubNode("filter_fit", filter_fit),
        "select_resume": _StubNode("select_resume", select_resume),
        "apply_job": _StubNode("apply_job", apply_job),
    }


@pytest.mark.asyncio
async def test_search_and_apply_workflow() -> None:
    nodes = _make_stub_nodes()
    wf = SearchAndApplyWorkflow(**nodes)  # type: ignore[arg-type]
    final_state = await run_workflow(
        "search_and_apply",
        WorkflowState(query="Python Engineer", max_jobs=5),
        workflow=wf,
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
    nodes = _make_stub_nodes()
    wf = ApplyUrlsWorkflow(
        extract_jd=nodes["extract_jd"],
        select_resume=nodes["select_resume"],
        apply_job=nodes["apply_job"],
    )
    final_state = await run_workflow(
        "apply_urls",
        WorkflowState(
            target_urls=[
                "https://example.com/jobs/1",
                "https://example.com/jobs/3",
            ],
            max_jobs=5,
        ),
        workflow=wf,
    )

    assert len(final_state.results) == 2
    assert {r.url for r in final_state.results} == {
        "https://example.com/jobs/1",
        "https://example.com/jobs/3",
    }


@pytest.mark.asyncio
async def test_search_only_workflow_with_checkpointer() -> None:
    nodes = _make_stub_nodes()
    wf = SearchOnlyWorkflow(
        load_profile=nodes["load_profile"],
        search_jobs=nodes["search_jobs"],
        extract_jd=nodes["extract_jd"],
        filter_fit=nodes["filter_fit"],
    )
    final_state = await run_workflow(
        "search_only",
        WorkflowState(query="Python Engineer", max_jobs=5),
        workflow=wf,
        checkpointer=MemorySaver(),
        config={"configurable": {"thread_id": "test-thread-1"}},
    )

    assert len(final_state.fit_jobs) == 1
    assert final_state.results == []


@pytest.mark.asyncio
async def test_run_workflow_resolves_from_container() -> None:
    nodes = _make_stub_nodes()
    container = ApplicationContainer()

    mock_kb = MagicMock()
    mock_kb.load_from_directory = MagicMock()
    mock_storage = MagicMock()
    mock_storage.load_resumes = MagicMock()

    container.knowledge_base_service.override(MagicMock(close=AsyncMock()))
    container.browser.override(MagicMock())
    container.resume_storage_service.override(mock_storage)
    container.knowledge_base.override(mock_kb)
    container.search_only_workflow.override(
        SearchOnlyWorkflow(
            load_profile=nodes["load_profile"],
            search_jobs=nodes["search_jobs"],
            extract_jd=nodes["extract_jd"],
            filter_fit=nodes["filter_fit"],
        )
    )

    try:
        final_state = await run_workflow(
            "search_only",
            WorkflowState(query="Python Engineer", max_jobs=5),
            container=container,
        )
        assert len(final_state.fit_jobs) == 1
        mock_storage.load_resumes.assert_called_once()
        mock_kb.load_from_directory.assert_called_once()
    finally:
        container.reset_override()


def test_unknown_workflow_raises() -> None:
    with pytest.raises(ValueError, match="Unknown workflow 'nonexistent'"):
        validate_workflow_name("nonexistent")
