# workflow-orchestration Specification

## Purpose

Orchestrates independent agents across multiple composable job-application workflows with serializable state, checkpointer extensibility, and single-session multi-tab parallel execution.

## Requirements

### Requirement: Selectable Workflow Execution
The system SHALL support multiple named workflows (including `search_and_apply`, `apply_urls`, and `search_only`) selectable by name at execution time, each orchestrating independent agents without agents calling one another directly.

#### Scenario: Running the search-and-apply workflow
- **WHEN** the user invokes the `search_and_apply` workflow with a search query and limit
- **THEN** the workflow retrieves the applicant profile summary, searches for matching jobs, filters them for fit, selects the best resume per job, and submits applications for fitting jobs

#### Scenario: Running the apply-urls workflow
- **WHEN** the user invokes the `apply_urls` workflow with one or more explicit job URLs
- **THEN** the workflow skips job search and fit filtering, extracts job descriptions, selects the best resume per URL, and submits applications

#### Scenario: Unknown workflow name requested
- **WHEN** a caller requests a workflow name not registered in the workflow registry
- **THEN** the system SHALL raise a descriptive error listing available workflow names

### Requirement: Serializable and Checkpointer-Ready Workflow State
Workflow execution state SHALL consist exclusively of serializable Pydantic domain models and primitive values, keeping non-serializable runtime resources (browser sessions, agent instances, concurrency semaphores) separate from state so workflows can run statelessly or with a checkpointer.

#### Scenario: Stateless in-memory workflow execution
- **WHEN** a workflow is compiled without a checkpointer
- **THEN** it executes in-memory and returns the final `WorkflowState` containing discovered jobs, fit results, and application outcomes

#### Scenario: Checkpointer injection support
- **WHEN** a caller provides a checkpointer instance to the workflow builder
- **THEN** the workflow compiles with that checkpointer enabled without requiring changes to the state schema

### Requirement: Single-Session Multi-Tab Parallel Application
Within a single workflow run, the system SHALL reuse a single browser session while allowing concurrent job application branches to execute in parallel across separate browser tabs up to a configurable concurrency limit.

#### Scenario: Parallel application across multiple tabs
- **WHEN** multiple fitting jobs are queued for application and `max_tabs` is greater than 1
- **THEN** the workflow fans out application execution across separate tabs within the single active browser session, bounded by `max_tabs`, and aggregates all application results

#### Scenario: Browser resource cleanup after workflow completion or error
- **WHEN** a workflow finishes or raises an unhandled exception
- **THEN** the runtime SHALL close all agents and release the browser session cleanly
