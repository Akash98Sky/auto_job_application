from unittest.mock import AsyncMock, MagicMock

import pytest

from auto_job_application.nodes.agents.knowledge_base import KnowledgeBase


def test_knowledge_base_query_formats_results() -> None:
    store = MagicMock()
    store.search.return_value = ["Skill: Python", "Skill: Django"]

    kb = KnowledgeBase(store=store)
    result = kb.query("What are the applicant's skills?")
    assert "- Skill: Python" in result
    assert "- Skill: Django" in result
    store.search.assert_called_once_with("What are the applicant's skills?", limit=5)


def test_knowledge_base_query_empty_fallback() -> None:
    store = MagicMock()
    store.search.return_value = []

    kb = KnowledgeBase(store=store)
    assert "No relevant information" in kb.query("Unknown")


def test_knowledge_base_get_profile_summary() -> None:
    store = MagicMock()
    store.search.return_value = ["5 years Python", "AWS"]

    kb = KnowledgeBase(store=store)
    summary = kb.get_profile_summary()
    assert "5 years Python" in summary


@pytest.mark.asyncio
async def test_knowledge_base_close_delegates_to_store() -> None:
    store = MagicMock()
    store.close = AsyncMock()

    kb = KnowledgeBase(store=store)
    await kb.close()
    store.close.assert_awaited_once()
