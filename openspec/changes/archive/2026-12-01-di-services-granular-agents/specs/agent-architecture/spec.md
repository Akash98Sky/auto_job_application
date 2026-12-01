# Spec Delta

## ADDED Requirements

### Requirement: Centralized Prompt Template Loading
`BaseAgent` SHALL provide a `get_prompt(name, **kwargs)` method that loads prompt templates from `src/auto_job_application/prompts/` and formats them with supplied template variables.

#### Scenario: Rendering a valid prompt template
- **WHEN** `get_prompt("extract_job_description", job_url="https://example.com")` is called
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
- **THEN** it requires only an LLM (and `ResumeStorageService` for `ResumeRanker`) without any `Browser` dependency

## MODIFIED Requirements

### Requirement: Independent Agent Boundaries
Each autonomous agent class SHALL operate independently without requiring concrete instances of other agent classes in its constructor or public methods, receiving external capabilities only via injected services, narrow callbacks, or typed Pydantic models.

#### Scenario: Instantiating JobSearchAgent without KnowledgeBaseAgent
- **WHEN** `JobFinder` or `JobFitAnalyzer` (replacing `JobSearchAgent`) is initialized via injected services
- **THEN** each initializes without `KnowledgeBase` and exchanges typed `JobPosting` / `JobFitAnalysis` models

#### Scenario: Instantiating JobApplicationAgent without KnowledgeBaseAgent or ResumeManagerAgent
- **WHEN** `JobApplier` (replacing `JobApplicationAgent`) is initialized with a browser, LLM, and optional `fact_lookup` callback and `available_file_paths`
- **THEN** it initializes successfully without importing `KnowledgeBase` or `ResumeRanker`
