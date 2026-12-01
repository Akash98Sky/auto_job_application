from typing import Literal

from pydantic import BaseModel, Field

from .base import YamlBaseModel


class DataConfig(BaseModel):
    """Directory paths for applicant knowledge base, resumes, and user profile."""

    knowledge_base_dir: str = "user_data/knowledge_base"
    resumes_dir: str = "user_data/resumes"
    profile_path: str = "user_data/profile.yml"


class JobSearchPreferences(BaseModel):
    """User-facing job search preferences for JobSpy."""

    sites: list[str] = Field(default_factory=lambda: ["indeed", "linkedin", "glassdoor"])
    location: str | None = None
    country_indeed: str = "USA"
    is_remote: bool = False
    job_type: Literal["fulltime", "parttime", "internship", "contract"] | None = None
    hours_old: int | None = 72
    distance: int = 50
    linkedin_fetch_description: bool = False
    easy_apply: bool = False
    proxies: list[str] = Field(default_factory=list)


class UserProfileConfig(YamlBaseModel):
    """User profile configuration loaded from user_data/profile.yml."""

    job_search: JobSearchPreferences = Field(default_factory=JobSearchPreferences)


class BrowserConfig(BaseModel):
    """Browser executable, profile, and concurrency settings."""

    executable_path: str = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
    user_data_dir: str = "./profile"
    profile_dir: str = "Default"
    tenant_id: str = "main"
    max_tabs: int = Field(default=1, ge=1)


class LLMProviderConfig(BaseModel):
    """Connection configuration for a single OpenAI-compatible LLM provider."""

    base_url: str
    api_key: str = ""


class LLMPurposeConfig(BaseModel):
    """Routing configuration assigning a provider and model to a specific purpose."""

    provider: str
    model: str
    temperature: float | None = None
    reasoning_effort: str | None = None


def _default_providers() -> dict[str, LLMProviderConfig]:
    return {
        "groq": LLMProviderConfig(base_url="https://api.groq.com/openai/v1"),
        "cohere": LLMProviderConfig(base_url="https://api.cohere.ai/compatibility/v1/"),
        "nvidia": LLMProviderConfig(base_url="https://integrate.api.nvidia.com/v1/"),
    }


def _default_purposes() -> dict[str, LLMPurposeConfig]:
    return {
        "browser": LLMPurposeConfig(
            provider="groq", model="qwen/qwen3.8-27b", reasoning_effort="medium"
        ),
        "resume": LLMPurposeConfig(
            provider="groq", model="llama-3.1-8b-instant", temperature=0.0
        ),
        "mem0_llm": LLMPurposeConfig(provider="cohere", model="command-a-plus-05-2026"),
        "mem0_embed": LLMPurposeConfig(provider="cohere", model="embed-v4.0"),
        "mem0_rerank": LLMPurposeConfig(provider="cohere", model="rerank-v4.0-fast"),
    }


class LLMConfig(BaseModel):
    """Registry of LLM providers and purpose-based model routing."""

    providers: dict[str, LLMProviderConfig] = Field(default_factory=_default_providers)
    purposes: dict[str, LLMPurposeConfig] = Field(default_factory=_default_purposes)


class AppConfig(YamlBaseModel):
    """Root application configuration model."""

    data: DataConfig = Field(default_factory=DataConfig)
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)

    def validate_api_keys(self, raise_on_error: bool = True) -> bool:
        """Validates that every provider referenced by ``llm.purposes`` exists and has an API key."""
        errors: list[str] = []
        checked_providers: set[str] = set()

        for purpose_name, purpose_cfg in self.llm.purposes.items():
            provider_name = purpose_cfg.provider
            if provider_name not in self.llm.providers:
                errors.append(
                    f"Purpose '{purpose_name}' references unknown provider '{provider_name}'"
                )
                continue
            if provider_name in checked_providers:
                continue
            checked_providers.add(provider_name)
            if not self.llm.providers[provider_name].api_key:
                errors.append(f"Provider '{provider_name}' (used by '{purpose_name}') has an empty api_key")

        if errors:
            msg = "Configuration validation failed: " + "; ".join(errors)
            if raise_on_error:
                raise ValueError(msg)
            return False
        return True
