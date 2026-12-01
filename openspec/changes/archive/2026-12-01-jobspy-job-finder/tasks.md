# Tasks

## 1. Dependencies & Configuration
- [x] 1.1 Add `python-jobspy` to `pyproject.toml` dependencies and sync environment.
- [x] 1.2 Add `profile_path: str = "user_data/profile.yml"` to `DataConfig` in `src/auto_job_application/models/config.py` and `config.yml`.
- [x] 1.3 Add `JobSearchPreferences` and `UserProfileConfig` Pydantic models (plus YAML loader with graceful default fallback) and create a starter `user_data/profile.yml`.

## 2. Restructure `nodes/` to `agents/`
- [x] 2.1 Rename `src/auto_job_application/nodes/` to `src/auto_job_application/agents/`, merging `BaseNode` and `BaseAgent` into `agents/base.py` and adding `BaseLLMAgent` (with `get_prompt()`) in `agents/llm/base.py`.
- [x] 2.2 Move `job_applier`, `job_extractor`, `job_fit`, `knowledge_base`, and `resume_ranker` into `agents/llm/` and update them to inherit `BaseLLMAgent`.
- [x] 2.3 Move `job_finder` into `agents/deterministic/` inheriting `BaseAgent`.
- [x] 2.4 Update all imports across `container.py`, `workflows/`, `main.py`, and `tests/`.

## 3. Implement JobSpy in `JobFinder`
- [x] 3.1 Replace `browser_use.Agent` in `JobFinder` with `jobspy.scrape_jobs()` executed via `asyncio.to_thread`, injecting `UserProfileConfig` (or `JobSearchPreferences`) and `LoggerService` instead of `Browser` and `ChatOpenAI`.
- [x] 3.2 Sanitize `pandas.DataFrame` rows (`NaN` handling, preferring `job_url_direct` over `job_url`) into `list[JobPosting]` with `url`, `title`, `company`, and `description`.
- [x] 3.3 Update `container.py` wiring for `JobFinder` and `UserProfileConfig`.

## 4. Verification
- [x] 4.1 Add/update unit tests for `JobFinder` (mocking `scrape_jobs`), `UserProfileConfig` loading/fallback, and `BaseAgent`/`BaseLLMAgent` hierarchy.
- [x] 4.2 Run `pytest`, `ruff check`, and `mypy` to verify all tests and static checks pass.
