# Design

## Context

See `proposal.md` for motivation. Currently `LLMConfig` has fixed `groq`, `cohere`, and `nvidia` fields, `LLMProviderService` hardcodes `self.config.groq`, and `validate_api_keys()` checks all three keys unconditionally.

## Goals / Non-Goals

**Goals:**
- Support arbitrary named providers in `llm.providers` and purpose routing in `llm.purposes`.
- Validate only providers referenced by `llm.purposes`.
- Keep `get_browser_llm()` and `get_resume_llm()` working as convenience methods on `LLMProviderService`.

**Non-Goals:**
- Supporting non-OpenAI-compatible SDKs beyond what `ChatOpenAI` and `mem0` already support.

## Decisions

1. **`LLMProviderConfig` + `LLMPurposeConfig` in `models/config.py`**
   - `LLMProviderConfig(base_url: str, api_key: str = "")`
   - `LLMPurposeConfig(provider: str, model: str, temperature: float | None = None, reasoning_effort: str | None = None)`
   - `LLMConfig(providers: dict[str, LLMProviderConfig], purposes: dict[str, LLMPurposeConfig])` with sensible defaults for `groq`/`cohere`/`nvidia` and standard purposes so `LLMConfig()` works in unit tests without YAML.

2. **`LLMProviderService.get_llm(purpose: str)`**
   - Looks up `purpose` in `self.config.purposes`, then `purpose_cfg.provider` in `self.config.providers`.
   - Passes `temperature` / `reasoning_effort` to `ChatOpenAI` only when not `None`.
   - `get_browser_llm()` -> `self.get_llm("browser")`; `get_resume_llm()` -> `self.get_llm("resume")`; `job_fit` can use `get_llm("job_fit")` if configured, or fall back to `"browser"`.

## Risks / Trade-offs

- **Breaking `config.yml` format** -> Update `config.yml` and `tests/models/test_config_models.py` in the same change.
