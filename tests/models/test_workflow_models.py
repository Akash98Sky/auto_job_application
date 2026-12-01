from auto_job_application.models.workflow import (
    ApplyResult,
    JobFitResult,
    JobPosting,
    WorkflowState,
)


def test_workflow_models_roundtrip_json() -> None:
    """Verify workflow models serialize and deserialize cleanly for checkpointing."""
    job = JobPosting(
        url="https://example.com/jobs/1",
        title="Python Engineer",
        company="Acme",
        description="Build Python services.",
    )
    fit = JobFitResult(job=job, is_fit=True, reasoning="Strong Python match.")
    result = ApplyResult(
        url=job.url,
        success=True,
        resume_path="/tmp/resume.pdf",
        steps_taken=8,
    )
    state = WorkflowState(
        query="Python Engineer",
        profile_summary="5 years Python",
        discovered_jobs=[job],
        fit_jobs=[fit],
        selected_resumes={job.url: "/tmp/resume.pdf"},
        results=[result],
        max_jobs=3,
    )

    payload = state.model_dump_json()
    restored = WorkflowState.model_validate_json(payload)
    assert restored == state


def test_workflow_state_defaults() -> None:
    """Verify default values on WorkflowState."""
    state = WorkflowState()
    assert state.query is None
    assert state.target_urls == []
    assert state.discovered_jobs == []
    assert state.fit_jobs == []
    assert state.selected_resumes == {}
    assert state.results == []
    assert state.errors == []
    assert state.max_jobs == 5
