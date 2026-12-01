import gc
from pathlib import Path
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.services import (
    BrowserSessionService,
    KnowledgeBaseService,
    LLMProviderService,
    LoggerService,
    ResumeStorageService,
)


@pytest.mark.asyncio
async def test_browser_session_service_manages_tenant_pool() -> None:
    mock_browser = MagicMock()
    mock_browser.start = AsyncMock()
    mock_browser.kill = AsyncMock()

    with patch(
        "auto_job_application.services.browser_session.Browser",
        return_value=mock_browser,
    ) as mock_browser_cls:
        svc = BrowserSessionService()
        b1 = await svc.get_browser("tenant-1")
        b2 = await svc.get_browser("tenant-1")

        assert b1 is mock_browser
        assert b2 is mock_browser
        mock_browser_cls.assert_called_once()
        mock_browser.start.assert_awaited_once()

        await svc.close()
        mock_browser.kill.assert_awaited_once()
        assert svc._by_tenant == {}


def test_resume_storage_service_loads_and_lists() -> None:
    with (
        patch("pathlib.Path.glob", return_value=[Path("user_data/resumes/cv1.pdf")]),
        patch("auto_job_application.services.resume_storage.PdfReader") as mock_reader_cls,
    ):
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Python Developer"
        mock_reader = MagicMock()
        mock_reader.pages = [mock_page]
        mock_reader_cls.return_value = mock_reader

        svc = ResumeStorageService(resumes_dir="user_data/resumes")
        loaded = svc.load_resumes()
        assert len(loaded) == 1
        paths = svc.list_resume_paths()
        assert len(paths) == 1
        assert Path(paths[0]).is_absolute()


@pytest.mark.asyncio
async def test_knowledge_base_service_search_and_close() -> None:
    with patch("auto_job_application.services.knowledge_base_store.Memory") as mock_mem_cls:
        mock_mem = MagicMock()
        mock_mem.search.return_value = ["Skill: Python"]
        mock_mem_cls.return_value = mock_mem

        with tempfile.TemporaryDirectory() as tmpdir:
            svc = KnowledgeBaseService(data_dir=tmpdir)
            try:
                mem_config = mock_mem_cls.call_args.kwargs["config"]
                assert mem_config.llm.provider == "openai"
                assert mem_config.llm.config["model"] == "command-a-plus-05-2026"
                assert (
                    mem_config.llm.config["openai_base_url"]
                    == "https://api.cohere.ai/compatibility/v1/"
                )
                assert mem_config.embedder.provider == "openai"
                assert mem_config.embedder.config["model"] == "embed-v4.0"
                assert (
                    mem_config.embedder.config["openai_base_url"]
                    == "https://api.cohere.ai/compatibility/v1/"
                )
                results = svc.search("skills")
                assert results == ["Skill: Python"]
            finally:
                await svc.close()
                del svc
                gc.collect()


def test_llm_provider_service_creates_models() -> None:
    svc = LLMProviderService()
    assert svc.get_browser_llm() is not None
    assert svc.get_resume_llm() is not None


def test_logger_service_setup_and_get_logger() -> None:
    svc = LoggerService()
    root = svc.setup()
    child = svc.get_logger("test_child")
    assert root.name == "job_agent"
    assert child.name == "job_agent.test_child"
