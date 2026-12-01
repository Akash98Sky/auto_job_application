# agent-architecture Specification

## Purpose
TBD - created by syncing archived change `restructure-design-and-apis`.

## Requirements

### Requirement: Standardized Base Agent Interface
All agent classes in the application SHALL inherit from `BaseAgent` (providing standard name, logger, lifecycle `close()`, and `__call__`), with LLM-driven agents inheriting from `BaseLLMAgent` under `agents/llm/` and deterministic non-LLM agents under `agents/deterministic/`.

#### Scenario: Agent Initialization
- **WHEN** an agent (LLM-driven or deterministic) is instantiated
- **THEN** it SHALL set up its logger using the centralized logging module and retrieve configuration values consistently.

### Requirement: Resource Cleanup and Lifecycle Management
The `BaseAgent` class and any agent utilizing external resources (such as vector databases, file locks, or active browser sessions) MUST implement an asynchronous `close()` method to properly release all resources.

#### Scenario: Closing Agents and Releasing Vector Store Locks
- **WHEN** the `close()` method is called on a `KnowledgeBaseAgent`
- **THEN** the agent SHALL terminate active database connections and release any lock files held on the storage directory.

### Requirement: Standardized Public API Signatures and Type Annotations
All public APIs and methods within the agent classes MUST be fully type-annotated and documented with clear docstrings describing parameters, return values, and potential exceptions, exchanging typed Pydantic models across agent boundaries.

#### Scenario: Running Job Search and Filter
- **WHEN** `search_and_filter_jobs` is called with query, `profile_summary`, and limit arguments
- **THEN** it SHALL return a list of typed `JobFitResult` Pydantic models conforming to job fit analysis results, validating input types properly

### Requirement: Independent Agent Boundaries
Each autonomous agent class SHALL operate independently without requiring concrete instances of other agent classes in its constructor or public methods, receiving external capabilities only via injected services, narrow callbacks, or typed Pydantic models.

#### Scenario: Instantiating JobSearchAgent without KnowledgeBaseAgent
- **WHEN** `JobFinder` or `JobFitAnalyzer` (replacing `JobSearchAgent`) is initialized via injected services
- **THEN** each initializes without `KnowledgeBase` and exchanges typed `JobPosting` / `JobFitAnalysis` models

#### Scenario: Instantiating JobApplicationAgent without KnowledgeBaseAgent or ResumeManagerAgent
- **WHEN** `JobApplier` (replacing `JobApplicationAgent`) is initialized with a browser, LLM, and optional `fact_lookup` callback and `available_file_paths`
- **THEN** it initializes successfully without importing `KnowledgeBase` or `ResumeRanker`

### Requirement: Centralized Prompt Template Loading
`BaseLLMAgent` SHALL provide a `get_prompt(name, **kwargs)` method that loads prompt templates from `src/auto_job_application/prompts/` and formats them with supplied template variables.

#### Scenario: Rendering a valid prompt template
- **WHEN** `get_prompt("extract_job_description", job_url="https://example.com")` is called on an LLM agent
- **THEN** it loads the template file and returns the rendered string with `job_url` interpolated

#### Scenario: Missing prompt template raises FileNotFoundError
- **WHEN** `get_prompt("nonexistent_template")` is called
- **THEN** it raises `FileNotFoundError`

#### Scenario: Missing placeholder variable raises KeyError
- **WHEN** `get_prompt` is called without a required placeholder argument
- **THEN** it raises `KeyError`

### Requirement: Granular Single-Purpose Agent Responsibilities
Agents SHALL be split into focused, single-purpose business-logic classes without the `Agent` suffix (`JobFinder`, `JobFitAnalyzer`, `JobExtractor`, `JobApplier`, `ResumeRanker`, `KnowledgeBase`), each receiving only the services it requires.

#### Scenario: LLM-only agents do not require a browser session
- **WHEN** `JobFitAnalyzer` or `ResumeRanker` is instantiated
- **THEN** it requires only an LLM (and `ResumeStorageService` for `ResumeRanker`) without any `Browser` dependency.

### Requirement: Resilient Error Handling
All public methods in agents SHALL handle unexpected errors gracefully and return default fallback values rather than crashing the execution flow, while logging the full exception trace with the appropriate level.

#### Scenario: Resume Manager Groq LLM Error
- **WHEN** Groq LLM fails during resume ranking
- **THEN** `get_best_resume` SHALL fallback to returning the first available resume path and log the error context.
