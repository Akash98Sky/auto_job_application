from typing import Any

from langgraph.graph._node import StateNode

from ..logger_config import get_logger
from ..models.workflow import ApplyResult, JobFitResult, JobPosting, WorkflowState
from .runtime import WorkflowRuntime

logger = get_logger(__name__)

NodeFn = StateNode[WorkflowState, None]
ApplyNodeFn = StateNode[Any, None]


def make_load_profile_node(runtime: WorkflowRuntime) -> NodeFn:
    """Creates a node that loads the applicant profile summary from the knowledge base."""

    async def load_profile(state: WorkflowState) -> dict[str, Any]:
        if state.profile_summary:
            return {}
        summary = runtime.knowledge_base.get_profile_summary()
        return {"profile_summary": summary}

    return load_profile


def make_search_jobs_node(runtime: WorkflowRuntime) -> NodeFn:
    """Creates a node that searches for job postings using JobSearchAgent."""

    async def search_jobs(state: WorkflowState) -> dict[str, Any]:
        if not state.query:
            return {"errors": ["No search query provided for job search."]}
        postings = await runtime.search_agent.search_jobs(
            state.query, limit=state.max_jobs * 2
        )
        return {"discovered_jobs": postings}

    return search_jobs


def make_extract_and_filter_node(runtime: WorkflowRuntime) -> NodeFn:
    """Creates a node that extracts job descriptions and filters postings for fit."""

    async def extract_and_filter(state: WorkflowState) -> dict[str, Any]:
        fit_results: list[JobFitResult] = []
        for posting in state.discovered_jobs[: state.max_jobs * 2]:
            description = posting.description
            if not description:
                description = await runtime.application_agent.extract_job_description(posting.url)
            enriched = posting.model_copy(update={"description": description})
            fit = await runtime.search_agent.analyze_job_fit(
                description, profile_summary=state.profile_summary
            )
            if fit.is_fit:
                fit_results.append(
                    JobFitResult(job=enriched, is_fit=True, reasoning=fit.reasoning)
                )
                if len(fit_results) >= state.max_jobs:
                    break
        return {"fit_jobs": fit_results}

    return extract_and_filter


def make_extract_jd_node(runtime: WorkflowRuntime) -> NodeFn:
    """Creates a node that scrapes job descriptions for explicit target URLs."""

    async def extract_jd(state: WorkflowState) -> dict[str, Any]:
        postings: list[JobPosting] = []
        fit_results: list[JobFitResult] = []
        for url in state.target_urls[: state.max_jobs]:
            description = await runtime.application_agent.extract_job_description(url)
            posting = JobPosting(url=url, description=description)
            postings.append(posting)
            fit_results.append(
                JobFitResult(job=posting, is_fit=True, reasoning="Explicit target URL")
            )
        return {"discovered_jobs": postings, "fit_jobs": fit_results}

    return extract_jd


def make_select_resume_node(runtime: WorkflowRuntime) -> NodeFn:
    """Creates a node that selects the best resume for each fitting job."""

    async def select_resume(state: WorkflowState) -> dict[str, Any]:
        selected: dict[str, str] = dict(state.selected_resumes)
        errors: list[str] = []
        for fit_result in state.fit_jobs:
            url = fit_result.job.url
            if url in selected:
                continue
            jd = fit_result.job.description or f"Job at {url}"
            try:
                resume_path = await runtime.resume_manager.get_best_resume(jd)
                selected[url] = resume_path
            except Exception as e:
                logger.warning(f"Resume selection failed for {url}: {e}")
                errors.append(f"Resume selection failed for {url}: {e}")
        return {"selected_resumes": selected, **({"errors": errors} if errors else {})}

    return select_resume


def make_apply_job_node(runtime: WorkflowRuntime) -> ApplyNodeFn:
    """Creates a node that applies to a single job within the runtime's tab semaphore."""

    async def apply_job(payload: dict[str, Any] | WorkflowState) -> dict[str, Any]:
        if isinstance(payload, dict):
            job_url = str(payload["job_url"])
            resume_path = payload.get("resume_path")
        else:
            if not payload.fit_jobs:
                return {"results": []}
            job_url = payload.fit_jobs[0].job.url
            resume_path = payload.selected_resumes.get(job_url)

        async with runtime.semaphore:
            result: ApplyResult = await runtime.application_agent.apply_to_job(
                job_url, resume_path=resume_path
            )
        return {"results": [result]}

    return apply_job  # type: ignore[return-value]
