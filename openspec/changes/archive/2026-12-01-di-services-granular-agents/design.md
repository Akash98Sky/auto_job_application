# Design

## Context

See `proposal.md` for motivation and `specs/` for behavioral contracts. Following the `langgraph-agent-workflows` change, agents are already decoupled from each other's concrete classes and load prompts via `BaseAgent.get_prompt()`, but external I/O (PDF parsing, `mem0`/Qdrant vector storage, `SessionPool`, LLM construction) still lives inside agent classes and `WorkflowRuntime.create()`.

## Goals / Non-Goals

**Goals:**
- Move all external I/O and resource lifecycle management into `src/auto_job_application/services/`.
- Wire services and granular agents via `dependency-injector` (`ApplicationContainer`) with clean async resource initialization/shutdown and test overrides.
- Split multi-purpose agents into granular single-purpose business-logic classes without the `Agent` suffix (`JobFinder`, `JobFitAnalyzer`, `JobExtractor`, `JobApplier`, `ResumeRanker`, `KnowledgeBase`).

**Non-Goals:**
- Changing LangGraph workflow topologies (`search_and_apply`, `apply_urls`, `search_only`) or CLI flags.
- Adding persistent SQLite checkpointing in this change.

## Decisions

### 1. Dedicated `services/` Layer
- **Decision:** Create four focused services under `src/auto_job_application/services/`:
  - `BrowserSessionService`: Wraps `SessionPool` to start, retrieve, and close the shared `Browser` session.
  - `ResumeStorageService`: Discovers PDFs in `RESUMES_DIR`, extracts text via `pypdf`, and exposes `resumes: dict[str, str]` + `list_resume_paths()`.
  - `KnowledgeBaseService`: Owns `mem0.Memory` + Qdrant configuration, document ingestion (`load_from_directory`), `search()`, and `close()` flock cleanup.
  - `LLMProviderService`: Factory/provider for `CohereCompatChatOpenAI` (browser/fit) and Groq `ChatOpenAI` (resume ranking).
- **Rationale:** Separates external system adapters from LLM/agentic logic so either side can be mocked, swapped, or upgraded independently.

### 2. `dependency-injector` `ApplicationContainer`
- **Decision:** Define `ApplicationContainer(containers.DeclarativeContainer)` in `src/auto_job_application/container.py` using:
  - `providers.Configuration()` for directories, models, and `max_tabs`.
  - `providers.Resource` for lifecycle-managed services (`BrowserSessionService`, `KnowledgeBaseService`).
  - `providers.Singleton` for `ResumeStorageService` and `LLMProviderService`.
  - `providers.Factory` for granular agents (`JobFinder`, `JobFitAnalyzer`, `JobExtractor`, `JobApplier`, `ResumeRanker`, `KnowledgeBase`).
- **Rationale:** `dependency-injector` supports async `init_resources()` / `shutdown_resources()` and `.override(...)` for clean unit testing without `unittest.mock.patch` on internal imports.

### 3. Granular Agent Naming & Split
- **Decision:** Rename and split agents into:
  - `agents/job_finder/agent.py` -> `JobFinder` (browser search)
  - `agents/job_fit/agent.py` -> `JobFitAnalyzer` (LLM-only fit evaluation)
  - `agents/job_extractor/agent.py` -> `JobExtractor` (browser JD scraping)
  - `agents/job_applier/agent.py` -> `JobApplier` (browser form filling & submission)
  - `agents/resume_ranker/agent.py` -> `ResumeRanker` (LLM-only resume ranking)
  - `agents/knowledge_base/agent.py` -> `KnowledgeBase` (business-logic wrapper over `KnowledgeBaseService`)
- **Rationale:** Each class has one clear responsibility and receives only the services it needs (e.g., `JobFitAnalyzer` and `ResumeRanker` have no `Browser` dependency).

## Risks / Trade-offs

- **Risk:** `dependency-injector` async `Resource` providers + `mypy` strict typing may require explicit type annotations on container calls. -> **Mitigation:** Wrap container resolution in typed `WorkflowRuntime.create()` / helper accessors so callers and LangGraph nodes stay strongly typed.
- **Risk:** Renaming agent packages and classes breaks existing imports in `tests/agents/` and `workflows/`. -> **Mitigation:** Update `agents/__init__.py`, `workflows/`, and `tests/` in the same change and verify with `pytest`, `ruff`, and `mypy`.
