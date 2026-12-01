# Proposal

## Why

Configuration is currently hardcoded as flat module-level constants in `src/auto_job_application/config.py`, and services/container read individual globals instead of typed configuration objects. Replacing `config.py` with a declarative `config.yml` loaded via `ApplicationContainer.config.from_yaml(...)` and validated into section-wise Pydantic models (`Model.model_validate(...)`) centralizes settings, enables clean environment-variable interpolation, and gives every service strongly-typed config injection.

## What Changes

- **BREAKING: Replace `src/auto_job_application/config.py` with `config.yml` + Pydantic config models**:
  - Add `config.yml` at the repository root with structured sections (`data`, `browser`, `llm.groq`, `llm.cohere`, `llm.nvidia`) and `${ENV_VAR}` placeholders for API keys.
  - Create `src/auto_job_application/models/config.py` with section-wise Pydantic models (`DataConfig`, `BrowserConfig`, `GroqConfig`, `CohereConfig`, `NvidiaConfig`, `LLMConfig`, `AppConfig`) and API-key validation.
  - Remove `src/auto_job_application/config.py`.
- **Wire YAML + Pydantic config models in `ApplicationContainer`**:
  - Load `config.yml` into `ApplicationContainer.config.from_yaml(...)` (after `load_dotenv()`).
  - Instantiate section models via `providers.Factory(SectionModel.model_validate, config.<section>)` and inject them into `BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, `LLMProviderService`, and `JobApplier`.
- **Update `main.py` validation**: Validate `AppConfig` / API keys from the loaded container config rather than importing `config.py`.

## Capabilities

### Modified Capabilities
- `config-validation`: Load configuration from `config.yml` into `ApplicationContainer` and validate section-wise Pydantic models, preserving mandatory API-key verification.

## Impact

- **Config & Models**: `config.yml` (new), `src/auto_job_application/models/config.py` (new), `src/auto_job_application/config.py` (removed).
- **Container, Services & Entry Point**: `src/auto_job_application/container.py`, `src/auto_job_application/services/*`, `src/auto_job_application/main.py`.
- **Tests**: New unit tests in `tests/models/test_config_models.py`, plus updated tests in `tests/services/test_services.py` and `tests/test_container.py`.
