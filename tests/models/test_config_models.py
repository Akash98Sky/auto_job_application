import pytest

from auto_job_application.models.config import (
    AppConfig,
    BrowserConfig,
    DataConfig,
    LLMConfig,
    LLMProviderConfig,
    LLMPurposeConfig,
)
from auto_job_application.services.llm_providers import LLMProviderService


def test_app_config_validates_sections() -> None:
    cfg = AppConfig.model_validate(
        {
            "data": {"resumes_dir": "custom/resumes"},
            "browser": {"max_tabs": 3},
            "llm": {
                "providers": {
                    "groq": {"base_url": "https://api.groq.com/openai/v1", "api_key": "g-key"},
                    "cohere": {"base_url": "https://api.cohere.ai/compatibility/v1/", "api_key": "c-key"},
                    "nvidia": {"base_url": "https://integrate.api.nvidia.com/v1/", "api_key": ""},
                },
                "purposes": {
                    "browser": {"provider": "groq", "model": "qwen/qwen3.8-27b"},
                    "mem0_llm": {"provider": "cohere", "model": "command-a-plus-05-2026"},
                },
            },
        }
    )
    assert isinstance(cfg.data, DataConfig)
    assert isinstance(cfg.browser, BrowserConfig)
    assert isinstance(cfg.llm, LLMConfig)
    assert cfg.data.resumes_dir == "custom/resumes"
    assert cfg.browser.max_tabs == 3
    # Unreferenced nvidia has empty api_key, so validation still succeeds
    assert cfg.validate_api_keys() is True


def test_app_config_missing_referenced_key_raises() -> None:
    cfg = AppConfig(
        llm=LLMConfig(
            providers={
                "groq": LLMProviderConfig(base_url="https://api.groq.com/openai/v1", api_key=""),
            },
            purposes={
                "browser": LLMPurposeConfig(provider="groq", model="qwen/qwen3.8-27b"),
            },
        )
    )
    with pytest.raises(ValueError, match="groq"):
        cfg.validate_api_keys(raise_on_error=True)
    assert cfg.validate_api_keys(raise_on_error=False) is False


def test_llm_provider_service_unknown_purpose_raises() -> None:
    svc = LLMProviderService()
    with pytest.raises(ValueError, match="Unknown LLM purpose"):
        svc.get_llm("nonexistent")
