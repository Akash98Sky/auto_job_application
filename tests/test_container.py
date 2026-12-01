from unittest.mock import AsyncMock, MagicMock

import pytest

from auto_job_application.agents import (
    JobApplier,
    JobExtractor,
    JobFinder,
    JobFitAnalyzer,
    KnowledgeBase,
    ResumeRanker,
)
from auto_job_application.container import DEFAULT_CONFIG_PATH, ApplicationContainer
from auto_job_application.workflows import (
    ApplyUrlsWorkflow,
    SearchAndApplyWorkflow,
    SearchOnlyWorkflow,
)


@pytest.mark.asyncio
async def test_application_container_resolves_agents_and_workflows() -> None:
    """Verify ApplicationContainer resolves granular agent nodes and workflows with overrides."""
    container = ApplicationContainer()
    if DEFAULT_CONFIG_PATH.is_file():
        container.config.from_yaml(str(DEFAULT_CONFIG_PATH))

    mock_browser = MagicMock()
    mock_kb_store = MagicMock()
    mock_kb_store.search.return_value = ["Skill: Python"]
    mock_kb_store.close = AsyncMock()

    mock_resume_storage = MagicMock()
    mock_resume_storage.list_resume_paths.return_value = ["/tmp/cv.pdf"]
    mock_resume_storage.resumes = {"/tmp/cv.pdf": "Python Developer"}

    mock_llm_svc = MagicMock()
    mock_llm_svc.get_browser_llm.return_value = MagicMock()
    mock_llm_svc.get_resume_llm.return_value = MagicMock()

    container.browser.override(mock_browser)
    container.knowledge_base_service.override(mock_kb_store)
    container.resume_storage_service.override(mock_resume_storage)
    container.llm_provider_service.override(mock_llm_svc)

    try:
        logger_svc = container.logger_service()
        assert logger_svc.get_logger("unit").name == "job_agent.unit"
        assert container.data_config().resumes_dir
        assert container.browser_config().max_tabs >= 1
        assert container.llm_config().providers["cohere"].base_url
        kb = container.knowledge_base()
        ranker = container.resume_ranker()
        finder = container.job_finder()
        fit = container.job_fit_analyzer()
        extractor = container.job_extractor()
        applier = container.job_applier()

        assert isinstance(kb, KnowledgeBase)
        assert isinstance(ranker, ResumeRanker)
        assert isinstance(finder, JobFinder)
        assert isinstance(fit, JobFitAnalyzer)
        assert isinstance(extractor, JobExtractor)
        assert isinstance(applier, JobApplier)
        assert kb.query("skills") == "- Skill: Python"

        workflows_map = container.workflows()
        wf1 = workflows_map["search_and_apply"]
        wf2 = workflows_map["apply_urls"]
        wf3 = workflows_map["search_only"]
        assert isinstance(wf1, SearchAndApplyWorkflow)
        assert isinstance(wf2, ApplyUrlsWorkflow)
        assert isinstance(wf3, SearchOnlyWorkflow)
    finally:
        container.reset_override()
