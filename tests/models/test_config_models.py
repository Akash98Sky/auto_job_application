import pytest

from auto_job_application.models.config import (
    AppConfig,
    BrowserConfig,
    CohereConfig,
    DataConfig,
    GroqConfig,
    LLMConfig,
    NvidiaConfig,
)


def test_app_config_validates_sections() -> None:
    cfg = AppConfig.model_validate(
        {
            "data": {"resumes_dir": "custom/resumes"},
            "browser": {"max_tabs": 3},
            "llm": {
                "groq": {"api_key": "g-key"},
                "cohere": {"api_key": "c-key"},
                "nvidia": {"api_key": "n-key"},
            },
        }
    )
    assert isinstance(cfg.data, DataConfig)
    assert isinstance(cfg.browser, BrowserConfig)
    assert isinstance(cfg.llm, LLMConfig)
    assert cfg.data.resumes_dir == "custom/resumes"
    assert cfg.browser.max_tabs == 3
    assert cfg.validate_api_keys() is True


def test_app_config_missing_keys_raises() -> None:
    cfg = AppConfig(
        llm=LLMConfig(
            groq=GroqConfig(api_key="g"),
            cohere=CohereConfig(api_key="c"),
            nvidia=NvidiaConfig(api_key=""),
        )
    )
    with pytest.raises(ValueError, match="NVIDIA_API_KEY"):
        cfg.validate_api_keys(raise_on_error=True)
    assert cfg.validate_api_keys(raise_on_error=False) is False
