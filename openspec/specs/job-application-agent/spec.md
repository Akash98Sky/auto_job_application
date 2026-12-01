# job-application-agent Specification

## Purpose
TBD - created by syncing archived change `fix-browser-agent-file-upload`.

## Requirements

### Requirement: JobApplicationAgent collects and provides resume file paths to browser agents
`JobApplier` SHALL accept an optional `available_file_paths` list injected from `ResumeStorageService` during initialization, and when omitted SHALL automatically discover all resume PDF files in `user_data/resumes/` as a fallback and convert them to absolute paths.

#### Scenario: Agent initializes with available resumes
- **WHEN** `JobApplier` is initialized with access to the resumes directory and no injected paths
- **THEN** it collects all `.pdf` files from `user_data/resumes/` and stores absolute paths

#### Scenario: Agent initializes with injected file paths
- **WHEN** `JobApplier` is initialized with an explicit `available_file_paths` list
- **THEN** it uses those resolved absolute paths without scanning `user_data/resumes/`

#### Scenario: Extractor agent receives available file paths
- **WHEN** `JobExtractor.extract_job_description()` creates a browser agent
- **THEN** it executes with the configured browser session without requiring resume file scanning

#### Scenario: Application agent receives available file paths
- **WHEN** `JobApplier` creates a browser agent for form completion
- **THEN** it has `available_file_paths` containing all configured resume files

#### Scenario: No resumes found in directory
- **WHEN** the `user_data/resumes/` directory is empty or doesn't exist and no `available_file_paths` were injected
- **THEN** `JobApplier` logs a warning but initializes successfully with an empty `available_file_paths` list

### Requirement: Separated Description Extraction and Injected Fact Lookup
Job description extraction SHALL be handled by `JobExtractor` separately from `JobApplier` form submission, and `JobApplier` SHALL accept an optional `fact_lookup` callable for on-demand applicant memory queries during form filling.

#### Scenario: Extracting job description independently
- **WHEN** `JobExtractor.extract_job_description(job_url)` is called
- **THEN** it navigates to `job_url` and returns the extracted job description string without starting form submission

#### Scenario: Form filling with injected fact_lookup callback
- **WHEN** `JobApplier` is initialized with a `fact_lookup` callable and runs `apply_to_job(job_url, resume_path)`
- **THEN** the browser agent's `query_knowledge_base` tool delegates to `fact_lookup` rather than requiring a `KnowledgeBase` instance

#### Scenario: Form filling without fact_lookup callback
- **WHEN** `JobApplier` is initialized with `fact_lookup=None`
- **THEN** `query_knowledge_base` returns a default fallback message indicating no knowledge base lookup is configured

### Requirement: File paths must be resolved to absolute paths
The JobApplicationAgent SHALL resolve all resume file paths to absolute paths using cross-platform path resolution. On Windows, paths SHALL use the system's native path separators.

#### Scenario: Path resolution on Windows
- **WHEN** a resume file `AkashMondal_Cv26.2.pdf` exists in `user_data/resumes/`
- **THEN** it is resolved to an absolute path like `D:\\Programming\\Python\\auto_job_application\\user_data\\resumes\\AkashMondal_Cv26.2.pdf`

#### Scenario: Resume file upload uses provided path
- **WHEN** ResumeManagerAgent selects a resume file for a job application
- **THEN** the application agent can successfully upload that file because its path is in `available_file_paths`

#### Scenario: File not found error is prevented
- **WHEN** the application agent attempts to upload a resume file that was in `available_file_paths` at init time
- **THEN** the upload succeeds and no "File path is not available" error occurs
