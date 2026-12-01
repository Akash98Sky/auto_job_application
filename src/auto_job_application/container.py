from collections.abc import AsyncIterator, Iterator
import inspect
from typing import Any

from browser_use import Browser
from dependency_injector import containers, providers

from .config import KNOWLEDGE_BASE_DIR, RESUMES_DIR
from .nodes.agents import (
    JobApplier,
    JobExtractor,
    JobFinder,
    JobFitAnalyzer,
    KnowledgeBase,
    ResumeRanker,
)
from .services import (
    BrowserSessionService,
    KnowledgeBaseService,
    LLMProviderService,
    LoggerService,
    ResumeStorageService,
)
from .workflows.apply_urls import ApplyUrlsWorkflow
from .workflows.search_and_apply import SearchAndApplyWorkflow
from .workflows.search_only import SearchOnlyWorkflow


def _logger_resource() -> Iterator[LoggerService]:
    """Resource provider that configures logging on container startup."""
    service = LoggerService()
    service.setup()
    yield service


async def _browser_resource(
    service: BrowserSessionService, tenant_id: str = "main"
) -> AsyncIterator[Browser]:
    """Async resource provider managing the shared Browser lifecycle."""
    browser = await service.get_browser(tenant_id)
    try:
        yield browser
    finally:
        await service.close()


async def _kb_store_resource(
    data_dir: str, logger_service: LoggerService
) -> AsyncIterator[KnowledgeBaseService]:
    """Async resource provider managing KnowledgeBaseService lifecycle."""
    service = KnowledgeBaseService(data_dir=data_dir, logger_service=logger_service)
    try:
        yield service
    finally:
        await service.close()


async def maybe_await(value: Any) -> Any:
    """Awaits ``value`` if it is awaitable, otherwise returns it directly."""
    if inspect.isawaitable(value):
        return await value
    return value


class ApplicationContainer(containers.DeclarativeContainer):
    """Dependency-injection container wiring services, granular agent nodes, and workflows."""

    config = providers.Configuration()
    config.resumes_dir.from_value(RESUMES_DIR)
    config.knowledge_base_dir.from_value(KNOWLEDGE_BASE_DIR)
    config.tenant_id.from_value("main")
    config.max_tabs.from_value(1)

    # Infrastructure services
    logger_service = providers.Resource(_logger_resource)
    browser_session_service = providers.Singleton(
        BrowserSessionService, logger_service=logger_service
    )
    resume_storage_service = providers.Singleton(
        ResumeStorageService,
        resumes_dir=config.resumes_dir,
        logger_service=logger_service,
    )
    knowledge_base_service = providers.Resource(
        _kb_store_resource,
        data_dir=config.knowledge_base_dir,
        logger_service=logger_service,
    )
    llm_provider_service = providers.Singleton(LLMProviderService)

    # Shared async browser resource
    browser = providers.Resource(
        _browser_resource,
        service=browser_session_service,
        tenant_id=config.tenant_id,
    )

    # LLM instances
    browser_llm = providers.Factory(
        lambda svc: svc.get_browser_llm(), svc=llm_provider_service
    )
    resume_llm = providers.Factory(
        lambda svc: svc.get_resume_llm(), svc=llm_provider_service
    )

    # Granular agent nodes (BaseNode subclasses)
    knowledge_base = providers.Singleton(
        KnowledgeBase, store=knowledge_base_service, logger_service=logger_service
    )
    resume_ranker = providers.Factory(
        ResumeRanker,
        storage=resume_storage_service,
        llm=resume_llm,
        logger_service=logger_service,
    )
    job_finder = providers.Factory(
        JobFinder, browser=browser, llm=browser_llm, logger_service=logger_service
    )
    job_fit_analyzer = providers.Factory(
        JobFitAnalyzer, llm=browser_llm, logger_service=logger_service
    )
    job_extractor = providers.Factory(
        JobExtractor, browser=browser, llm=browser_llm, logger_service=logger_service
    )
    job_applier = providers.Factory(
        JobApplier,
        browser=browser,
        fact_lookup=knowledge_base.provided.query,
        available_file_paths=resume_storage_service.provided.list_resume_paths.call(),
        llm=browser_llm,
        max_tabs=config.max_tabs,
        logger_service=logger_service,
    )

    # Injectable workflows
    search_and_apply_workflow = providers.Factory(
        SearchAndApplyWorkflow,
        load_profile=knowledge_base,
        search_jobs=job_finder,
        extract_jd=job_extractor,
        filter_fit=job_fit_analyzer,
        select_resume=resume_ranker,
        apply_job=job_applier,
    )
    apply_urls_workflow = providers.Factory(
        ApplyUrlsWorkflow,
        extract_jd=job_extractor,
        select_resume=resume_ranker,
        apply_job=job_applier,
    )
    search_only_workflow = providers.Factory(
        SearchOnlyWorkflow,
        load_profile=knowledge_base,
        search_jobs=job_finder,
        extract_jd=job_extractor,
        filter_fit=job_fit_analyzer,
    )
