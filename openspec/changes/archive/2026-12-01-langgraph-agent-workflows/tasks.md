# Tasks

## 1. Migrate to `browser-use` 1.0.10

- [x] 1.1 Update `pyproject.toml` to require `browser-use>=1.0.10,<2.0` (and add `langgraph>=0.3.0`), run `uv sync`, and verify `uv run python -c "import browser_use, langgraph"` succeeds.
- [x] 1.2 Audit and update `SessionPool`, `CohereCompatChatOpenAI`, `JobSearchAgent`, `JobApplicationAgent`, and `ResumeManagerAgent` for `browser-use` `1.0.10` API changes (including verifying how `browser-use` `1.0.10` handles multi-tab isolation on a single `BrowserSession`), and verify with `uv run pytest`, `uv run ruff check src tests`, and `uv run mypy`.

## 2. Pydantic Workflow Models & Agent Decoupling

- [x] 2.1 Create `src/auto_job_application/models/workflow.py` defining serializable `JobPosting`, `JobFitResult`, `ApplyResult`, and `WorkflowState` Pydantic models (with `operator.add` reducers for list aggregation), and verify model validation and JSON serialization with unit tests in `tests/test_workflow_models.py`.
- [x] 2.2 Add `get_profile_summary() -> str` to `KnowledgeBaseAgent` and `list_resume_paths() -> list[str]` to `ResumeManagerAgent`, and verify with unit tests in `tests/test_knowledge_base.py` and `tests/test_resume_manager.py`.
- [x] 2.3 Decouple `JobSearchAgent` from `KnowledgeBaseAgent` (accept `profile_summary: str` in `analyze_job_fit()` and `search_and_filter_jobs()`, return `list[JobPosting]` / `list[JobFitResult]`), update `tests/test_job_search_agent.py`, and verify all tests in that file pass.
- [x] 2.4 Decouple `JobApplicationAgent` from `KnowledgeBaseAgent` and `ResumeManagerAgent` (accept optional `fact_lookup` callable and `available_file_paths`, extract `extract_job_description(job_url)` as a standalone method, accept optional `resume_path` in `apply_to_job()`, and return `ApplyResult`), update `tests/test_job_application_agent.py`, and verify all tests in that file pass.

## 3. LangGraph Orchestration & Workflows

- [x] 3.1 Create `src/auto_job_application/workflows/runtime.py` (`WorkflowRuntime`) to manage `SessionPool`, single-session browser lifecycle, independent agent initialization, `asyncio.Semaphore(max_tabs)`, and async resource cleanup, and verify lifecycle cleanup in unit tests.
- [x] 3.2 Create `src/auto_job_application/workflows/nodes.py` with reusable LangGraph async node factories (`load_profile`, `search_jobs`, `extract_and_filter`, `extract_jd`, `select_resume`, `apply_job`), and verify each node's state transitions in unit tests with mocked agents.
- [x] 3.3 Implement `search_and_apply.py` (with `Send()` fan-out for parallel multi-tab `apply_job` execution), `apply_urls.py`, `search_only.py`, and `src/auto_job_application/workflows/__init__.py` (`WORKFLOW_REGISTRY` and `run_workflow(..., checkpointer=None)`), and verify all three workflows end-to-end with mocked browser/LLM responses in `tests/test_workflows.py`.

## 4. CLI Entry Point & Full Verification

- [x] 4.1 Update `src/auto_job_application/__main__.py` to parse `--workflow`, `--query`, `--urls`, `--limit`, and `--max-tabs` CLI arguments and execute the selected workflow via `run_workflow()`, and verify CLI argument parsing and help output with `uv run apply --help` and unit tests.
- [x] 4.2 Run the full verification suite (`uv run pytest`, `uv run ruff check src tests`, and `uv run mypy`) and confirm all checks pass with zero errors.
