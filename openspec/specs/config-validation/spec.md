# config-validation Specification

## Purpose
TBD - created by syncing archived change `refine-agents-config-cleanup`.

## Requirements

### Requirement: Mandatory Environment Key Verification
The configuration system MUST verify that all essential environment API keys (`NVIDIA_API_KEY`, `GROQ_API_KEY`, `COHERE_API_KEY`) are present and non-empty during initialization or validation.

#### Scenario: Key Missing Startup Failure
- **WHEN** `validate_api_keys()` is called and `NVIDIA_API_KEY` (or another required key) is missing or empty
- **THEN** it SHALL raise a descriptive `ValueError` explaining which key is absent.

### Requirement: YAML Configuration Loading and Section-Wise Pydantic Models
The system SHALL load application settings from `config.yml` into `ApplicationContainer` via `from_yaml` and validate each configuration section into dedicated Pydantic models (`DataConfig`, `BrowserConfig`, `LLMConfig`, `AppConfig`) before injecting them into services and agents.

#### Scenario: Loading config.yml into section Pydantic models
- **WHEN** `ApplicationContainer` loads `config.yml`
- **THEN** each section (`data`, `browser`, `llm`) is validated via `Model.model_validate(...)` and injected into the corresponding service

#### Scenario: Environment variable interpolation in config.yml
- **WHEN** `config.yml` references `${GROQ_API_KEY}` or `${COHERE_API_KEY}`
- **THEN** `from_yaml` resolves the values from the process environment (after `.env` loading)
