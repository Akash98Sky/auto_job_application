# jobspy-job-discovery Specification

## Purpose

Provides deterministic, multi-board job discovery using structured user search preferences without requiring browser automation or LLM inference.

## Requirements

### Requirement: Deterministic Multi-Board Job Discovery
The system SHALL discover job postings matching a search query by querying configured job boards programmatically without launching a browser or invoking an LLM, returning typed `JobPosting` records populated with URL, title, company, and description when available.

#### Scenario: Successful job search with descriptions
- **WHEN** a job search is executed with a valid query and limit
- **THEN** the system returns up to the requested number of `JobPosting` models with non-empty URLs and populated title, company, and description fields where provided by the job board

#### Scenario: Graceful handling of search failures or empty results
- **WHEN** the underlying job board scraper raises an exception or returns no matching postings
- **THEN** the system logs the error or warning and returns an empty list rather than crashing the workflow

### Requirement: User Search Profile Configuration
The system SHALL load user-facing job search preferences (such as target job boards, location, remote filter, country, job type, posting age, and proxies) from a dedicated user profile YAML file, falling back to sensible defaults if the file is absent.

#### Scenario: Loading search preferences from user profile
- **WHEN** `user_data/profile.yml` exists with a `job_search` section
- **THEN** job discovery uses those configured preferences alongside the workflow query

#### Scenario: Missing user profile file
- **WHEN** `user_data/profile.yml` does not exist
- **THEN** job discovery uses default search preferences without raising a file-not-found error
