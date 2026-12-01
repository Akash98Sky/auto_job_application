import pytest

from auto_job_application.nodes.agents.base import BaseAgent
from auto_job_application.nodes.base import BaseNode


class _DummyAgent(BaseAgent):
    name = "dummy"

    async def __call__(self, state: object) -> dict[str, object]:
        return {}


def test_base_agent_is_base_node() -> None:
    agent = _DummyAgent()
    assert isinstance(agent, BaseNode)
    assert agent.name == "dummy"


def test_get_prompt_renders_template() -> None:
    """Verify BaseAgent.get_prompt loads and formats a prompt template."""
    agent = _DummyAgent()
    rendered = agent.get_prompt("extract_job_description", job_url="https://example.com/job/1")
    assert "https://example.com/job/1" in rendered


def test_get_prompt_missing_template_raises() -> None:
    """Verify BaseAgent.get_prompt raises FileNotFoundError for unknown templates."""
    agent = _DummyAgent()
    with pytest.raises(FileNotFoundError):
        agent.get_prompt("nonexistent_prompt_template")


def test_get_prompt_missing_variable_raises() -> None:
    """Verify BaseAgent.get_prompt raises KeyError when required placeholders are omitted."""
    agent = _DummyAgent()
    with pytest.raises(KeyError):
        agent.get_prompt("job_search_query", query="Python")
