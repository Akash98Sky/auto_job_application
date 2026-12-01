import operator
from typing import Annotated

from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    """Structured representation of a discovered or target job posting."""

    url: str = Field(description="Direct URL of the job posting or application form")
    title: str = Field(default="", description="Job title if known")
    company: str = Field(default="", description="Company name if known")
    description: str = Field(default="", description="Extracted job description text")


class JobFitResult(BaseModel):
    """Result of evaluating a job posting against the applicant's profile."""

    job: JobPosting = Field(description="Evaluated job posting")
    is_fit: bool = Field(description="Whether the job is a good fit for the applicant")
    reasoning: str = Field(description="Explanation of the fit evaluation")


class ApplyResult(BaseModel):
    """Outcome of a single job application attempt."""

    url: str = Field(description="Target job application URL")
    success: bool = Field(description="Whether the application completed successfully")
    resume_path: str | None = Field(
        default=None, description="Absolute path to the resume uploaded, if any"
    )
    steps_taken: int = Field(default=0, description="Number of browser agent steps taken")
    error: str | None = Field(default=None, description="Error message if the attempt failed")


class WorkflowState(BaseModel):
    """Serializable LangGraph state shared across workflow nodes."""

    query: str | None = Field(default=None, description="Job search query, if applicable")
    target_urls: list[str] = Field(
        default_factory=list, description="Explicit job URLs for URL-based workflows"
    )
    profile_summary: str = Field(
        default="", description="Applicant profile summary retrieved from the knowledge base"
    )
    discovered_jobs: Annotated[list[JobPosting], operator.add] = Field(
        default_factory=list, description="Discovered or scraped job postings"
    )
    fit_jobs: Annotated[list[JobFitResult], operator.add] = Field(
        default_factory=list, description="Jobs that passed fit analysis"
    )
    selected_resumes: dict[str, str] = Field(
        default_factory=dict, description="Mapping from job URL to selected resume path"
    )
    results: Annotated[list[ApplyResult], operator.add] = Field(
        default_factory=list, description="Completed application results"
    )
    errors: Annotated[list[str], operator.add] = Field(
        default_factory=list, description="Non-fatal workflow error messages"
    )
    max_jobs: int = Field(default=5, ge=1, description="Maximum number of jobs to process")
