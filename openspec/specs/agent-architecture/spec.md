# agent-architecture Specification

## Purpose
TBD - created by syncing archived change `restructure-design-and-apis`.

## Requirements

### Requirement: Standardized Base Agent Interface
All autonomous agent classes in the application SHALL inherit from a single `BaseAgent` class to ensure consistent initialization, logging, model loading, and lifecycle management.

#### Scenario: Agent Initialization
- **WHEN** an agent is instantiated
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
Each autonomous agent class SHALL operate independently without requiring concrete instances of other agent classes in its constructor or public methods, communicating exclusively through typed Pydantic models, primitive values, or narrow callable/protocol interfaces.

#### Scenario: Instantiating JobSearchAgent without KnowledgeBaseAgent
- **WHEN** `JobSearchAgent` is initialized with only a browser session and optional LLM
- **THEN** it initializes successfully and can run job searches and fit analyses using a caller-provided `profile_summary` string

#### Scenario: Instantiating JobApplicationAgent without KnowledgeBaseAgent or ResumeManagerAgent
- **WHEN** `JobApplicationAgent` is initialized with a browser session and optional `fact_lookup` callback, `available_file_paths`, and LLM
- **THEN** it initializes successfully and can extract job descriptions and submit applications independently.

### Requirement: Resilient Error Handling
All public methods in agents SHALL handle unexpected errors gracefully and return default fallback values rather than crashing the execution flow, while logging the full exception trace with the appropriate level.

#### Scenario: Resume Manager Groq LLM Error
- **WHEN** Groq LLM fails during resume ranking
- **THEN** `get_best_resume` SHALL fallback to returning the first available resume path and log the error context.
