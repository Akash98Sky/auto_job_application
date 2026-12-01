# Tasks

## 1. Config Models & `config.yml`
- [x] 1.1 Replace `GroqConfig`/`CohereConfig`/`NvidiaConfig` with `LLMProviderConfig`, `LLMPurposeConfig`, and updated `LLMConfig` (`providers` + `purposes`) in `src/auto_job_application/models/config.py`.
- [x] 1.2 Update `AppConfig.validate_api_keys()` to validate only providers referenced in `llm.purposes` (and verify referenced providers exist).
- [x] 1.3 Update `config.yml` to the new `llm.providers` + `llm.purposes` structure.

## 2. Services & Container Wiring
- [x] 2.1 Update `LLMProviderService` in `src/auto_job_application/services/llm_providers.py` to implement `get_llm(purpose: str)` and delegate `get_browser_llm()` / `get_resume_llm()`.
- [x] 2.2 Update `KnowledgeBaseService` and `container.py` to resolve `mem0_llm`, `mem0_embed`, and `mem0_rerank` from `LLMConfig`.

## 3. Verification
- [x] 3.1 Update/add unit tests in `tests/models/test_config_models.py`, `tests/test_container.py`, and `LLMProviderService` tests.
- [x] 3.2 Run `pytest`, `ruff check`, and `mypy` to verify all tests and static checks pass.
