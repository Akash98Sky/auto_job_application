# Design

## Context

See `proposal.md` for motivation and `specs/config-validation/spec.md` for requirements. `dependency-injector` supports `config.from_yaml(path)` with `${VAR}` environment-variable interpolation, and `python-dotenv` is already a dependency.

## Goals / Non-Goals

**Goals:**
- Replace `src/auto_job_application/config.py` with `config.yml` + section-wise Pydantic models in `src/auto_job_application/models/config.py`.
- Inject validated section config models into `BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, and `LLMProviderService` via `ApplicationContainer`.

**Non-Goals:**
- Supporting multiple environment-specific YAML files (`config.prod.yml`, etc.) in this change.

## Decisions

### 1. Section-Wise Pydantic Models (`models/config.py`)
- **Decision:** Define `DataConfig`, `BrowserConfig`, `GroqConfig`, `CohereConfig`, `NvidiaConfig`, `LLMConfig`, and `AppConfig` in `src/auto_job_application/models/config.py`.
- **Rationale:** Each service receives only its own typed config model (e.g. `BrowserSessionService(config=BrowserConfig)`), keeping services decoupled from unrelated settings.

### 2. `config.from_yaml` + `Model.model_validate` in `ApplicationContainer`
- **Decision:** Call `load_dotenv()` before `config.from_yaml("config.yml")` in `ApplicationContainer`, and use `providers.Factory(SectionModel.model_validate, config.<section>)` to construct typed config objects.
- **Rationale:** `dependency-injector` resolves `${ENV_VAR}` placeholders in YAML at load time, and `model_validate` turns the resulting dict into a validated Pydantic model.

## Risks / Trade-offs

- **Risk:** `PyYAML` may not be installed as a direct dependency in `pyproject.toml` (required by `dependency-injector`'s `from_yaml`). -> **Mitigation:** Ensure `pyyaml` is available or declared in `pyproject.toml` during implementation.
