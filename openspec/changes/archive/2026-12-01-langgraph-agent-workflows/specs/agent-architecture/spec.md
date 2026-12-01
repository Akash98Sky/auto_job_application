# Spec Delta

## ADDED Requirements

### Requirement: Independent Agent Boundaries
Each autonomous agent class SHALL operate independently without requiring concrete instances of other agent classes in its constructor or public methods, communicating exclusively through typed Pydantic models, primitive values, or narrow callable/protocol interfaces.

#### Scenario: Instantiating JobSearchAgent without KnowledgeBaseAgent
- **WHEN** `JobSearchAgent` is initialized with only a browser session and optional LLM
- **THEN** it initializes successfully and can run job searches and fit analyses using a caller-provided `profile_summary` string

#### Scenario: Instantiating JobApplicationAgent without KnowledgeBaseAgent or ResumeManagerAgent
- **WHEN** `JobApplicationAgent` is initialized with a browser session and optional `fact_lookup` callback, `available_file_paths`, and LLM
- **THEN** it initializes successfully and can extract job descriptions and submit applications independently

## MODIFIED Requirements

### Requirement: Standardized Public API Signatures and Type Annotations
All public APIs and methods within the agent classes MUST be fully type-annotated and documented with clear docstrings describing parameters, return values, and potential exceptions, exchanging typed Pydantic models across agent boundaries.

#### Scenario: Running Job Search and Filter
- **WHEN** `search_and_filter_jobs` is called with query, `profile_summary`, and limit arguments
- **THEN** it SHALL return a list of typed `JobFitResult` Pydantic models conforming to job fit analysis results, validating input types properly
