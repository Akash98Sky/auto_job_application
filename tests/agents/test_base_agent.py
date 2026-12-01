import pytest

from auto_job_application.agents.base import BaseAgent


def test_get_prompt_renders_template() -> None:
    """Verify BaseAgent.get_prompt loads and formats a prompt template."""
    agent = BaseAgent()
    rendered = agent.get_prompt("extract_job_description", job_url="https://example.com/job/1")
    assert "https://example.com/job/1" in rendered


def test_get_prompt_missing_template_raises() -> None:
    """Verify BaseAgent.get_prompt raises FileNotFoundError for unknown templates."""
    agent = BaseAgent()
    with pytest.raises(FileNotFoundError):
        agent.get_prompt("nonexistent_prompt_template")


def test_get_prompt_missing_variable_raises() -> None:
    """Verify BaseAgent.get_prompt raises KeyError when required placeholders are omitted."""
    agent = BaseAgent()
    with pytest.raises(KeyError):
        agent.get_prompt("job_search_query", query="Python")
