# Spec Delta

## MODIFIED Requirements

### Requirement: Standardized Base Agent Interface
All agent classes in the application SHALL inherit from `BaseAgent` (providing standard name, logger, lifecycle `close()`, and `__call__`), with LLM-driven agents inheriting from `BaseLLMAgent` under `agents/llm/` and deterministic non-LLM agents under `agents/deterministic/`.

#### Scenario: Agent Initialization
- **WHEN** an agent (LLM-driven or deterministic) is instantiated
- **THEN** it SHALL set up its logger using the centralized logging module and retrieve configuration values consistently.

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
