# Spec Delta

## MODIFIED Requirements

### Requirement: Startup API Key Validation
The system SHALL validate at startup that every LLM provider referenced by `llm.purposes` has a non-empty `api_key`, without failing on unreferenced providers.

#### Scenario: Unreferenced provider has empty API key
- **WHEN** `nvidia` is defined in `llm.providers` with an empty `api_key` and no entry in `llm.purposes` references `nvidia`
- **THEN** `validate_api_keys()` succeeds

#### Scenario: Referenced provider has empty API key
- **WHEN** a purpose in `llm.purposes` references `groq` and `groq.api_key` is empty
- **THEN** `validate_api_keys(raise_on_error=True)` raises a `ValueError` naming `groq`
