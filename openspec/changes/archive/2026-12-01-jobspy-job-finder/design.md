# Design

## Context

See `proposal.md` for motivation. Currently `JobFinder` lives under `src/auto_job_application/nodes/agents/job_finder/` and uses `browser_use.Agent` + `ChatOpenAI` to search job boards. Downstream, `JobExtractor.__call__` already skips browser extraction when `posting.description` is non-empty.

## Goals / Non-Goals

**Goals:**
- Replace browser-based search in `JobFinder` with `jobspy.scrape_jobs()` wrapped in `asyncio.to_thread`.
- Separate user search preferences (`user_data/profile.yml`) from infrastructure/app config (`config.yml`).
- Restructure `nodes/` into `agents/` with `agents/llm/` and `agents/deterministic/`.

**Non-Goals:**
- Natural-language LLM parsing of `state.query` into structured filters (direct `search_term` mapping + `profile.yml` defaults is sufficient).
- Keeping `browser_use.Agent` as a fallback inside `JobFinder`.

## Decisions

1. **Pure JobSpy in `JobFinder` (no browser/LLM dependencies)**
   - `JobFinder` accepts `UserProfileConfig` (or `JobSearchPreferences`) and `LoggerService` only.
   - `scrape_jobs()` is synchronous, so it runs via `asyncio.to_thread(...)` to avoid blocking the event loop.
   - `NaN` values from the returned `pandas.DataFrame` are sanitized to `""` before constructing `JobPosting`.
   - *URL selection*: Prefer `job_url_direct` when present and non-empty, falling back to `job_url`.
   - *Alternative considered*: Keeping `browser_use.Agent` as a fallback when JobSpy returns 0 results; rejected to keep `JobFinder` fast, deterministic, and free of `Browser`/`LLM` coupling.

2. **`user_data/profile.yml` for user search preferences**
   - Add `data.profile_path` (default `user_data/profile.yml`) to `DataConfig` in `models/config.py` and `config.yml`.
   - Define `JobSearchPreferences` and `UserProfileConfig` Pydantic models; load `profile.yml` with `yaml.safe_load` if present, otherwise use defaults.
   - *Alternative considered*: Adding search fields to `config.yml`; rejected because `config.yml` is for infrastructure/app configuration.

3. **`agents/` directory split (`llm/` vs `deterministic/`)**
   - Rename `src/auto_job_application/nodes/` to `src/auto_job_application/agents/`.
   - `agents/base.py`: `BaseAgent` (merges `BaseNode` + logger + `close()`).
   - `agents/llm/base.py`: `BaseLLMAgent(BaseAgent)` (adds `get_prompt()`).
   - Move `job_applier`, `job_extractor`, `job_fit`, `knowledge_base`, `resume_ranker` under `agents/llm/`.
   - Move `job_finder` under `agents/deterministic/`.

## Risks / Trade-offs

- **JobSpy rate limiting / scraping blocks** -> Support `proxies` and `hours_old` / `results_wanted` in `user_data/profile.yml`, and catch/log exceptions returning `[]`.
- **LinkedIn description fetching slowness** -> Default `linkedin_fetch_description: false` in `JobSearchPreferences`; `JobExtractor` will lazily fetch any missing descriptions via browser.
- **Large import-path refactor (`nodes/` -> `agents/`)** -> Update all imports across `container.py`, `workflows/`, `main.py`, and `tests/`, and verify with `pytest`, `ruff`, and `mypy`.
