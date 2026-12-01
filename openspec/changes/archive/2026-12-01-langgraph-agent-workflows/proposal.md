# Proposal

## Why

Currently, `JobSearchAgent` and `JobApplicationAgent` are tightly coupled to concrete instances of `KnowledgeBaseAgent` and `ResumeManagerAgent`, and `__main__.py` hardcodes a single execution script. This prevents agents from running independently, blocks composing multiple orchestration flows (e.g., search-and-apply, apply-to-URLs, search-only), and leaves the project on `browser-use` `0.13.x` instead of `1.0.10`.

## What Changes

- **Migrate `browser-use` to `1.0.10`**: Update `pyproject.toml` (`browser-use>=1.0.10,<2.0`), lockfile, and any `Browser` / `BrowserSession` / `Agent` / `Tools` / `ChatOpenAI` integrations in `SessionPool`, `CohereCompatChatOpenAI`, `JobSearchAgent`, `JobApplicationAgent`, and `ResumeManagerAgent` for `browser-use` `1.0.10` compatibility.
- **BREAKING: Decouple all agents from each other**:
  - Remove `knowledge_base` dependency from `JobSearchAgent.__init__`; pass `profile_summary: str` directly to `analyze_job_fit()` and return typed Pydantic models from search/filter methods.
  - Remove `knowledge_base` and `resume_manager` dependencies from `JobApplicationAgent.__init__`; accept an optional `fact_lookup: Callable[[str], str] | None` callback and optional `available_file_paths: list[str] | None` (retaining `user_data/resumes/` discovery as fallback when omitted).
  - Separate job description extraction (`extract_job_description`) from application submission (`apply_to_job`) in `JobApplicationAgent`.
  - Add helper methods on `KnowledgeBaseAgent` (`get_profile_summary`) and `ResumeManagerAgent` (`list_resume_paths`) for standalone use.
- **Add Pydantic workflow domain & state models**: Introduce `JobPosting`, `JobFitResult`, `ApplyResult`, and a JSON/msgpack-serializable `WorkflowState` in `src/auto_job_application/models/workflow.py`.
- **Add LangGraph workflow orchestration layer**:
  - Add `langgraph` dependency and a `workflows/` package with `WorkflowRuntime` (non-serializable resources: `SessionPool`, agents, `asyncio.Semaphore`), reusable node factories, and a workflow registry.
  - Implement multiple composable workflows (`search_and_apply`, `apply_urls`, `search_only`) compiled statelessly (`checkpointer=None`) with explicit `checkpointer` parameter support for future `SqliteSaver` persistence.
  - Support parallel multi-tab job applications via LangGraph `Send()` within a single shared `BrowserSession` per workflow run.
- **Update CLI entry point (`__main__.py`)**: Replace the hardcoded script with CLI workflow selection (`--workflow`, `--query`, `--urls`, `--limit`, `--max-tabs`).

## Capabilities

### New Capabilities
- `workflow-orchestration`: LangGraph-based orchestration of independent agents across multiple selectable workflows (`search_and_apply`, `apply_urls`, `search_only`) with serializable Pydantic state, checkpointer extensibility, and single-session multi-tab parallel execution.

### Modified Capabilities
- `agent-architecture`: Decouple agents from concrete peer-agent dependencies so each agent operates independently using typed Pydantic models and narrow callbacks/primitives.
- `job-application-agent`: Accept injected `available_file_paths`, `fact_lookup`, and optional pre-extracted `job_description` / `resume_path`, while preserving `user_data/resumes/` discovery as a default fallback.

## Impact

- **Dependencies**: `pyproject.toml` / `uv.lock` (`browser-use>=1.0.10,<2.0`, `langgraph`).
- **Source modules**: `src/auto_job_application/agents/*`, `src/auto_job_application/models/*`, `src/auto_job_application/workflows/*` (new), `src/auto_job_application/session_pool.py`, `src/auto_job_application/llm/cohere_compat.py`, `src/auto_job_application/__main__.py`.
- **Tests**: Existing unit tests in `tests/test_job_search_agent.py` and `tests/test_job_application_agent.py` updated for decoupled signatures, plus new tests for Pydantic workflow models and LangGraph workflow execution.
