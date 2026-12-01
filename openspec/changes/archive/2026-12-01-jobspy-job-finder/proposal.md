# Proposal

## Why

`JobFinder` currently uses `browser-use` + an LLM to search job boards, which is slow, token-expensive, brittle, and returns only bare URLs without titles, companies, or descriptions (forcing `JobExtractor` to open a browser for every single posting). Replacing browser-based job search with `python-jobspy` makes job discovery fast, deterministic, and LLM-free, while populating `JobPosting` metadata upfront so `JobExtractor` only uses the browser when a description is missing.

## What Changes

- **JobSpy-backed `JobFinder`**: Replace `browser_use.Agent` in `JobFinder` with `jobspy.scrape_jobs()` executed via `asyncio.to_thread`, returning populated `JobPosting(url, title, company, description)` models.
- **User search profile (`user_data/profile.yml`)**: Introduce a user-facing `user_data/profile.yml` configuration (with `data.profile_path` in `config.yml` and graceful Pydantic defaults) for job search preferences (`sites`, `location`, `country_indeed`, `is_remote`, `job_type`, `hours_old`, `distance`, `linkedin_fetch_description`, `easy_apply`, `proxies`).
- **Agent directory restructure (`nodes/` -> `agents/`)**: **BREAKING** internal module path change — rename `src/auto_job_application/nodes/` to `src/auto_job_application/agents/`, split into `agents/llm/` (LLM-driven agents inheriting `BaseLLMAgent`) and `agents/deterministic/` (non-LLM agents like `JobFinder` inheriting `BaseAgent`).

## Capabilities

### New Capabilities
- `jobspy-job-discovery`: Deterministic multi-board job discovery using `python-jobspy` and user search preferences loaded from `user_data/profile.yml`.

### Modified Capabilities
- `agent-architecture`: Split agent hierarchy into `BaseAgent` (shared node/logger/lifecycle) and `BaseLLMAgent` (prompt loading), organized under `agents/llm/` and `agents/deterministic/`.

## Impact

- **Dependencies**: Add `python-jobspy` to `pyproject.toml`.
- **Codebase**:
  - `src/auto_job_application/nodes/` -> `src/auto_job_application/agents/` (`llm/` and `deterministic/`).
  - `src/auto_job_application/container.py`, `workflows/`, `main.py`, and `tests/` updated for new import paths and `JobFinder` dependencies (no `Browser` or `LLM` required for `JobFinder`).
  - `src/auto_job_application/models/config.py` and `config.yml` updated with `data.profile_path`.
  - New user profile config model/loader and `user_data/profile.yml`.
