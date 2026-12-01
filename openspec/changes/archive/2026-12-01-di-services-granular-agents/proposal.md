# Proposal

## Why

Currently, agents still own external infrastructure and I/O concerns (PDF parsing via `pypdf`, `mem0`/Qdrant storage locks, `SessionPool` browser lifecycle, and LLM client instantiation), and several agents bundle multiple distinct reasoning steps (`JobSearchAgent` handles both searching and fit scoring; `JobApplicationAgent` handles both scraping and form submission). Extracting external resources into a `services/` layer wired via `dependency-injector` and splitting agents into granular, single-purpose business-logic classes makes every component independently testable, swappable, and cleanly composable.

## What Changes

- **Add `dependency-injector` dependency and DI container**:
  - Add `dependency-injector` to `pyproject.toml`.
  - Introduce `ApplicationContainer` (`src/auto_job_application/container.py`) managing service lifecycles (`Resource` / `Singleton`) and agent instantiation (`Factory`).
- **Introduce `services/` infrastructure layer (`src/auto_job_application/services/`)**:
  - `BrowserSessionService`: Manages `SessionPool` / `Browser` start and cleanup.
  - `ResumeStorageService`: Discovers PDF resumes, extracts text via `pypdf`, and resolves absolute paths.
  - `KnowledgeBaseService`: Manages `mem0` + Qdrant vector store ingestion, search, and file-lock release.
  - `LLMProviderService`: Provides configured LLM instances (`CohereCompatChatOpenAI`, Groq `ChatOpenAI`).
- **BREAKING: Rename and split agents into granular business-logic units (no `Agent` suffix)**:
  - `JobFinder` (`agents/job_finder/agent.py`): Browser-based job discovery only.
  - `JobFitAnalyzer` (`agents/job_fit/agent.py`): LLM-only job fit evaluation (no browser required).
  - `JobExtractor` (`agents/job_extractor/agent.py`): Browser-based job description scraping only.
  - `JobApplier` (`agents/job_applier/agent.py`): Browser-based form filling and submission only.
  - `ResumeRanker` (`agents/resume_ranker/agent.py`): LLM-only resume ranking using `ResumeStorageService`.
  - `KnowledgeBase` (`agents/knowledge_base/agent.py`): Business-logic retrieval/summarization over `KnowledgeBaseService`.
  - Ensure `BaseAgent.get_prompt()` is documented in `agent-architecture` spec.
- **Update `WorkflowRuntime` and LangGraph nodes**: Resolve granular agents and services from `ApplicationContainer` instead of manual construction.

## Capabilities

### New Capabilities
- `service-layer`: Dedicated infrastructure services (`BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, `LLMProviderService`) wired through a `dependency-injector` container for lifecycle management and test overrides.

### Modified Capabilities
- `agent-architecture`: Granular single-purpose agent classes without the `Agent` suffix, injected with services via `dependency-injector`, plus centralized prompt template loading on `BaseAgent`.
- `job-application-agent`: Narrow `JobApplier` to form completion and submission using injected `BrowserSessionService`, `LLMProviderService`, and `ResumeStorageService`, with JD extraction moved to `JobExtractor`.

## Impact

- **Dependencies**: `pyproject.toml` / `uv.lock` (`dependency-injector`).
- **Source modules**: `src/auto_job_application/services/*` (new), `src/auto_job_application/container.py` (new), `src/auto_job_application/agents/*`, `src/auto_job_application/workflows/runtime.py`, `src/auto_job_application/workflows/nodes.py`.
- **Tests**: New unit tests under `tests/services/` and `tests/test_container.py`, plus updated tests under `tests/agents/` and `tests/workflows/`.
