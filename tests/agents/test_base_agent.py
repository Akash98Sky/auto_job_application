import pytest

from auto_job_application.agents.base import BaseAgent
from auto_job_application.agents.llm.base import BaseLLMAgent


class _DummyLLMAgent(BaseLLMAgent):
    name = "dummy_llm"

    async def __call__(self, state: object) -> dict[str, object]:
        return {}


def test_base_llm_agent_inherits_base_agent() -> None:
    agent = _DummyLLMAgent()
    assert isinstance(agent, BaseAgent)
    assert isinstance(agent, BaseLLMAgent)


def test_get_prompt_missing_template_raises() -> None:
    agent = _DummyLLMAgent()
    with pytest.raises(FileNotFoundError):
        agent.get_prompt("nonexistent_template_xyz")
