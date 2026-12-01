# llm-provider-routing Specification

## Purpose

Allows configuring multiple LLM providers and routing each application purpose (browser automation, resume ranking, job fit, mem0) to a chosen provider and model in `config.yml`.

## Requirements

### Requirement: Provider Registry and Purpose Routing
The system SHALL support a `providers` map of named LLM providers (`base_url`, `api_key`) and a `purposes` map assigning each purpose (`browser`, `resume`, `job_fit`, `mem0_llm`, `mem0_embed`, `mem0_rerank`) to a `provider`, `model`, and optional inference parameters.

#### Scenario: Resolving an LLM client by purpose
- **WHEN** `LLMProviderService.get_llm("browser")` is called
- **THEN** it resolves the `browser` purpose's `provider` in `llm.providers` and returns a `ChatOpenAI` client configured with that provider's `base_url`, `api_key`, and the purpose's `model` and parameters

#### Scenario: Unknown purpose or provider requested
- **WHEN** a purpose is not configured or references an undefined provider name
- **THEN** the system raises a descriptive `ValueError` naming the missing purpose or provider
