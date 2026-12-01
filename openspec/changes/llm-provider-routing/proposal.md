# Proposal

## Why

`config.yml` currently couples each provider (`groq`, `cohere`, `nvidia`) to hardcoded purpose fields (`browser_model`, `resume_model`, `mem0_*`), `LLMProviderService` hardcodes `self.config.groq` in Python, and `validate_api_keys()` requires all three API keys even when a provider is unused. Separating LLM provider definitions from purpose-based model routing lets users configure any OpenAI-compatible provider and assign providers/models per purpose purely in `config.yml`.

## What Changes

- **Provider registry & purpose routing in `config.yml` / `LLMConfig`**: **BREAKING** config schema update — replace `llm.{groq,cohere,nvidia}` with `llm.providers` (map of provider name to `base_url` + `api_key`) and `llm.purposes` (map of purpose name such as `browser`, `resume`, `job_fit`, `mem0_llm`, `mem0_embed`, `mem0_rerank` to `provider`, `model`, and optional parameters like `temperature` / `reasoning_effort`).
- **Generic `LLMProviderService`**: Replace hardcoded `self.config.groq` lookups with `get_llm(purpose: str)` resolving `purposes[purpose].provider` in `providers` (keeping `get_browser_llm()` and `get_resume_llm()` as convenience wrappers).
- **Referenced-only API key validation**: Update `AppConfig.validate_api_keys()` to validate `api_key` only for providers actually referenced in `llm.purposes`, and raise a clear error if a purpose references an unknown provider.
- **`KnowledgeBaseService` wiring**: Read `mem0_llm`, `mem0_embed`, and `mem0_rerank` from the new `llm.purposes` + `llm.providers` config.

## Capabilities

### New Capabilities
- `llm-provider-routing`: Dynamic LLM provider registry and purpose-based model routing configured in `config.yml`.

### Modified Capabilities
- `config-validation`: Validate API keys only for providers referenced by active purposes, and validate that every configured purpose references a defined provider.

## Impact

- **Codebase**:
  - `config.yml`, `src/auto_job_application/models/config.py`
  - `src/auto_job_application/services/llm_providers.py`
  - `src/auto_job_application/services/knowledge_base_store.py`
  - `src/auto_job_application/container.py`
  - `tests/models/test_config_models.py`, `tests/test_container.py`, and service tests.
