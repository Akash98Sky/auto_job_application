# Tasks

## 1. YAML Config & Pydantic Section Models

- [x] 1.1 Create `config.yml` at the repository root with `data`, `browser`, and `llm` (`groq`, `cohere`, `nvidia`) sections, and ensure `pyyaml` is available in `pyproject.toml`.
- [x] 1.2 Create `src/auto_job_application/models/config.py` with `DataConfig`, `BrowserConfig`, `GroqConfig`, `CohereConfig`, `NvidiaConfig`, `LLMConfig`, and `AppConfig` (including `validate_api_keys()`), and verify with unit tests in `tests/models/test_config_models.py`.

## 2. Container, Services & Cleanup

- [x] 2.1 Update `ApplicationContainer` (`src/auto_job_application/container.py`) to load `config.yml` via `from_yaml` and inject validated section models into `BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, `LLMProviderService`, and `JobApplier`.
- [x] 2.2 Update `BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, `LLMProviderService`, and `main.py` to accept typed Pydantic config models, remove `src/auto_job_application/config.py`, and update `tests/services/test_services.py` and `tests/test_container.py`.
- [x] 2.3 Run `ruff check src tests`, `mypy src`, and `pytest tests/ -v`, confirming all checks pass with zero errors.
