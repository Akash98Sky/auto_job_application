# Design

## Context

See `proposal.md` (Why) for motivation and `specs/` for behavioral requirements. The codebase currently runs `browser-use` `0.13.14`, uses `langchain-core` `1.2.x` and Pydantic v2, enforces strict `mypy` and `ruff` checks in `pyproject.toml`, and manages a single Edge profile (`./profile` / `Default`) via `SessionPool`.

## Goals / Non-Goals

**Goals:**
- Upgrade `browser-use` to `1.0.10` cleanly before introducing workflow orchestration.
- Decouple `JobSearchAgent`, `JobApplicationAgent`, `KnowledgeBaseAgent`, and `ResumeManagerAgent` into independent units communicating via Pydantic models and narrow callbacks.
- Introduce a LangGraph orchestration layer supporting multiple workflows (`search_and_apply`, `apply_urls`, `search_only`) with stateless in-memory execution (`checkpointer=None`) that is structurally ready for `SqliteSaver` checkpointing.
- Support parallel multi-tab job applications within a single shared `BrowserSession`.

**Non-Goals:**
- Implementing persistent SQLite checkpointing, `interrupt()` human-in-the-loop UI, or multi-browser/multi-profile parallel processes in this change.
- Replacing `browser-use` for inner page automation or `mem0` / Qdrant for knowledge base storage.

## Decisions

### 1. Migrate to `browser-use` `1.0.10` First
- **Decision:** Upgrade `browser-use>=1.0.10,<2.0` in `pyproject.toml` and adapt `SessionPool`, `CohereCompatChatOpenAI`, `JobSearchAgent`, `JobApplicationAgent`, and `ResumeManagerAgent` before building the workflow layer.
- **Rationale:** `1.0.10` is a major release that may alter `Browser`/`BrowserSession` initialization, `Tools` registration, `Agent` arguments, or LLM wrapper interfaces (`ChatOpenAI`, `ChatGroq`, `UserMessage`). Building LangGraph nodes on top of `0.13.x` APIs would risk rework.
- **Alternative considered:** Upgrading `browser-use` after the LangGraph refactor (rejected to avoid touching agent interfaces twice).

### 2. Separate Serializable `WorkflowState` from `WorkflowRuntime`
- **Decision:** Define `WorkflowState(BaseModel)` using only JSON/msgpack-serializable fields (`query`, `target_urls`, `profile_summary`, `discovered_jobs`, `fit_jobs`, `selected_resumes`, `results`, `max_jobs`, `errors`) with `Annotated[list[...], operator.add]` reducers for fan-out aggregation. Keep all non-serializable objects (`SessionPool`, `BrowserSession`, agent instances, `asyncio.Semaphore`) in a `WorkflowRuntime` dataclass injected into node factories at graph build time.
- **Rationale:** LangGraph checkpointers (`SqliteSaver`, `MemorySaver`) serialize state between supersteps. Keeping runtime handles out of `WorkflowState` ensures `compile(checkpointer=...)` works later with zero state refactoring.
- **Alternative considered:** Storing `BrowserSession` or agents inside `WorkflowState` with `arbitrary_types_allowed=True` (rejected because it breaks checkpoint serialization).

### 3. Single-Session Multi-Tab Parallelism via LangGraph `Send()` + `asyncio.Semaphore`
- **Decision:** Use LangGraph conditional edges returning `list[Send]` to fan out `apply_job` branches per fitting job, bounded by `asyncio.Semaphore(max_tabs)` inside `WorkflowRuntime`. Each parallel `apply_job` branch opens/targets a dedicated tab in the single `BrowserSession` rather than sharing the active tab.
- **Rationale:** Chromium/Edge locks `./profile` to one browser process, so `SessionPool` provides one `BrowserSession` per workflow run. `Send()` gives clean parallel fan-out/fan-in into `results`, while the semaphore lets callers tune concurrency (defaulting to `max_tabs=1` for safe sequential execution or `>1` for multi-tab parallelism).
- **Alternative considered:** Spawning one `BrowserSession` per job (rejected due to Edge user-data-dir lock and user requirement for a single session per run).

### 4. Narrow Callback & Path Injection for `JobApplicationAgent`
- **Decision:** Replace `knowledge_base: KnowledgeBaseAgent` with `fact_lookup: Callable[[str], str] | None = None`, and replace `resume_manager: ResumeManagerAgent` with `available_file_paths: list[str] | None = None` (falling back to scanning `user_data/resumes/` when `None`) plus `resume_path: str | None` on `apply_to_job()`. Split `extract_job_description(job_url)` into its own public method.
- **Rationale:** Keeps `JobApplicationAgent` testable and usable standalone without importing peer agents, while preserving the existing `job-application-agent` fallback behavior and avoiding duplicate page scrapes when a workflow already extracted the JD.

### 5. Reusable Node Factories & Workflow Registry
- **Decision:** Place reusable async node factories in `src/auto_job_application/workflows/nodes.py` and expose a `WORKFLOW_REGISTRY` mapping workflow names (`search_and_apply`, `apply_urls`, `search_only`) to graph builders `build_graph(runtime, checkpointer=None)`.
- **Rationale:** Multiple workflows share the same building blocks (`load_profile`, `search_jobs`, `extract_and_filter`, `select_resume`, `apply_job`) with different topologies.

## Risks / Trade-offs

- **Risk:** `browser-use` `1.0.10` introduces breaking API changes in `Browser`, `ChatOpenAI`, `ChatGroq`, or `Tools`. -> **Mitigation:** Perform the `1.0.10` upgrade and run `pytest` + `mypy` + `ruff` as the first task phase before starting agent decoupling.
- **Risk:** Concurrent `browser-use` `Agent` instances sharing one `BrowserSession` may collide on active tab focus if `browser-use` `1.0.10` mutates a session-wide `agent_focus` across tabs. -> **Mitigation:** Verify `browser-use` `1.0.10` tab-pinning / `target_id` support during the migration spike; if `browser-use` `1.0.10` does not isolate concurrent `Agent`s on one `BrowserSession`, keep `max_tabs=1` as the safe default or serialize browser-step access via the runtime semaphore/lock.
- **Risk:** Updating `JobSearchAgent` and `JobApplicationAgent` signatures breaks existing unit tests. -> **Mitigation:** Update `tests/test_job_search_agent.py` and `tests/test_job_application_agent.py` alongside the agent refactors and add workflow-level unit tests with mocked agents.

## Migration Plan

1. Upgrade `browser-use` to `1.0.10` in `pyproject.toml`, sync lockfile, and fix any `1.0.10` API changes across `SessionPool`, `llm/`, and `agents/`.
2. Add Pydantic workflow models (`models/workflow.py`) and decouple `JobSearchAgent`, `JobApplicationAgent`, `KnowledgeBaseAgent`, and `ResumeManagerAgent`.
3. Add `langgraph`, implement `workflows/` (`runtime.py`, `nodes.py`, `search_and_apply.py`, `apply_urls.py`, `search_only.py`, `__init__.py`), and update `__main__.py` CLI.
4. Update existing agent tests, add workflow tests, and verify with `pytest`, `ruff check`, and `mypy`.
