# Tasks

## 1. Dependency Injection & Infrastructure Services

- [x] 1.1 Add `dependency-injector` to `pyproject.toml`, run `uv sync`, and verify `import dependency_injector` succeeds.
- [x] 1.2 Create `src/auto_job_application/services/browser_session.py` (`BrowserSessionService`), `resume_storage.py` (`ResumeStorageService`), `knowledge_base_store.py` (`KnowledgeBaseService`), `llm_providers.py` (`LLMProviderService`), and `services/__init__.py`, and verify each service with unit tests in `tests/services/`.

## 2. Granular Single-Purpose Agents

- [x] 2.1 Split `JobSearchAgent` into `JobFinder` (`src/auto_job_application/agents/job_finder/agent.py`) and `JobFitAnalyzer` (`src/auto_job_application/agents/job_fit/agent.py`), and verify with unit tests in `tests/agents/test_job_finder.py` and `tests/agents/test_job_fit.py`.
- [x] 2.2 Split `JobApplicationAgent` into `JobExtractor` (`src/auto_job_application/agents/job_extractor/agent.py`) and `JobApplier` (`src/auto_job_application/agents/job_applier/agent.py`), and verify with unit tests in `tests/agents/test_job_extractor.py` and `tests/agents/test_job_applier.py`.
- [x] 2.3 Refactor `ResumeManagerAgent` into `ResumeRanker` (`src/auto_job_application/agents/resume_ranker/agent.py`) using `ResumeStorageService` and `KnowledgeBaseAgent` into `KnowledgeBase` (`src/auto_job_application/agents/knowledge_base/agent.py`) using `KnowledgeBaseService`, update `agents/__init__.py`, and verify with unit tests in `tests/agents/test_resume_ranker.py` and `tests/agents/test_knowledge_base.py`.

## 3. DI Container, Workflow Wiring & Full Verification

- [x] 3.1 Create `src/auto_job_application/container.py` (`ApplicationContainer`), update `WorkflowRuntime` and `workflows/nodes.py` to resolve granular agents from the container, and verify container overrides and workflow execution in `tests/test_container.py` and `tests/workflows/`.
- [x] 3.2 Run `ruff check src tests`, `mypy src`, and `pytest`, confirming all checks and unit tests pass with zero errors.
