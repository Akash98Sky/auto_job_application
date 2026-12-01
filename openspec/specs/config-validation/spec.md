# config-validation Specification

## Purpose
TBD - created by syncing archived change `refine-agents-config-cleanup`.

## Requirements

### Requirement: Startup API Key Validation
The system SHALL validate at startup that every LLM provider referenced by `llm.purposes` has a non-empty `api_key`, without failing on unreferenced providers.

#### Scenario: Unreferenced provider has empty API key
- **WHEN** `nvidia` is defined in `llm.providers` with an empty `api_key` and no entry in `llm.purposes` references `nvidia`
- **THEN** `validate_api_keys()` succeeds

#### Scenario: Referenced provider has empty API key
- **WHEN** a purpose in `llm.purposes` references `groq` and `groq.api_key` is empty
- **THEN** `validate_api_keys(raise_on_error=True)` raises a `ValueError` naming `groq`

### Requirement: YAML Configuration Loading and Section-Wise Pydantic Models
The system SHALL load application settings from `config.yml` into `ApplicationContainer` via `from_yaml` and validate each configuration section into dedicated Pydantic models (`DataConfig`, `BrowserConfig`, `LLMConfig`, `AppConfig`) before injecting them into services and agents.

#### Scenario: Loading config.yml into section Pydantic models
- **WHEN** `ApplicationContainer` loads `config.yml`
- **THEN** each section (`data`, `browser`, `llm`) is validated via `Model.model_validate(...)` and injected into the corresponding service

#### Scenario: Environment variable interpolation in config.yml
- **WHEN** `config.yml` references `${GROQ_API_KEY}` or `${COHERE_API_KEY}`
- **THEN** `from_yaml` resolves the values from the process environment (after `.env` loading)
