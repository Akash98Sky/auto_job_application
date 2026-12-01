# service-layer Specification

## Purpose

Encapsulates external infrastructure and I/O resources—browser sessions, resume storage, vector knowledge store, and LLM clients—behind dedicated services wired via a dependency-injection container.

## Requirements

### Requirement: Dedicated Infrastructure Services
External system integrations SHALL be encapsulated in standalone service classes (`BrowserSessionService`, `ResumeStorageService`, `KnowledgeBaseService`, `LLMProviderService`) separate from agent business logic.

#### Scenario: Resume storage service extracts and lists resumes
- **WHEN** `ResumeStorageService` loads resumes from the configured directory
- **THEN** it discovers PDF files, extracts their text, and exposes resolved absolute paths without invoking any LLM

#### Scenario: Knowledge base service manages vector storage lifecycle
- **WHEN** `KnowledgeBaseService` is initialized and later closed
- **THEN** it manages document ingestion and vector search and releases all database connections and file locks on close

### Requirement: Dependency Injection Container and Overrides
All services and granular agents SHALL be wired through a central `ApplicationContainer` supporting resource initialization/shutdown and test-time provider overrides.

#### Scenario: Container initializes and shuts down resources
- **WHEN** `init_resources()` and `shutdown_resources()` are called on `ApplicationContainer`
- **THEN** async service resources such as browser sessions and vector store connections are started and cleanly released

#### Scenario: Overriding a service in unit tests
- **WHEN** a test overrides a service provider on `ApplicationContainer`
- **THEN** dependent agents resolved from the container receive the overridden mock or stub without patching module internals
