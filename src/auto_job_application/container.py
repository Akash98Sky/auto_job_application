from collections.abc import AsyncIterator, Iterator
import inspect
from pathlib import Path
from typing import Any

from browser_use import Browser
from dependency_injector import containers, providers

from .agents import (
    JobApplier,
    JobExtractor,
    JobFinder,
    JobFitAnalyzer,
    KnowledgeBase,
    ResumeRanker,
)
from .models.config import (
    AppConfig,
    BrowserConfig,
    DataConfig,
    LLMConfig,
    UserProfileConfig,
)
from .services import (
    BrowserSessionService,
    KnowledgeBaseService,
    LLMProviderService,
    LoggerService,
    ResumeStorageService,
)
from .workflows import ApplyUrlsWorkflow, BaseWorkflow, SearchAndApplyWorkflow, SearchOnlyWorkflow

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.yml"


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
    data_config: DataConfig,
    llm_config: LLMConfig,
    logger_service: LoggerService,
) -> AsyncIterator[KnowledgeBaseService]:
    """Async resource provider managing KnowledgeBaseService lifecycle."""
    service = KnowledgeBaseService(
        data_config=data_config,
        llm_config=llm_config,
        logger_service=logger_service,
    )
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
    """Dependency-injection container wiring YAML config, services, agent nodes, and workflows."""

    config = providers.Configuration()

    # Section-wise Pydantic config models
    data_config = providers.Factory(DataConfig.model_validate, config.data)
    browser_config = providers.Factory(BrowserConfig.model_validate, config.browser)
    llm_config = providers.Factory(LLMConfig.model_validate, config.llm)
    app_config = providers.Factory(AppConfig.model_validate, config)
    user_profile = providers.Factory(
        UserProfileConfig.model_validate_yaml,
        path=data_config.provided.profile_path,
        missing_ok=True,
    )

    # Infrastructure services
    logger_service = providers.Resource(_logger_resource)
    browser_session_service = providers.Singleton(
        BrowserSessionService,
        config=browser_config,
        logger_service=logger_service,
    )
    resume_storage_service = providers.Singleton(
        ResumeStorageService,
        config=data_config,
        logger_service=logger_service,
    )
    knowledge_base_service = providers.Resource(
        _kb_store_resource,
        data_config=data_config,
        llm_config=llm_config,
        logger_service=logger_service,
    )
    llm_provider_service = providers.Singleton(
        LLMProviderService,
        config=llm_config,
    )

    # Shared async browser resource
    browser = providers.Resource(
        _browser_resource,
        service=browser_session_service,
        tenant_id=config.browser.tenant_id,
    )

    # LLM instances
    browser_llm = providers.Factory(lambda svc: svc.get_browser_llm(), svc=llm_provider_service)
    resume_llm = providers.Factory(lambda svc: svc.get_resume_llm(), svc=llm_provider_service)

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
        JobFinder, user_profile=user_profile, logger_service=logger_service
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
        max_tabs=config.browser.max_tabs,
        logger_service=logger_service,
    )

    # Injectable workflows
    workflows = providers.Singleton(
        dict[str, BaseWorkflow],
        providers.Dict(
            {
                SearchAndApplyWorkflow.name: providers.Factory(
                    SearchAndApplyWorkflow,
                    load_profile=knowledge_base,
                    search_jobs=job_finder,
                    extract_jd=job_extractor,
                    filter_fit=job_fit_analyzer,
                    select_resume=resume_ranker,
                    apply_job=job_applier,
                ),
                ApplyUrlsWorkflow.name: providers.Factory(
                    ApplyUrlsWorkflow,
                    extract_jd=job_extractor,
                    select_resume=resume_ranker,
                    apply_job=job_applier,
                ),
                SearchOnlyWorkflow.name: providers.Factory(
                    SearchOnlyWorkflow,
                    load_profile=knowledge_base,
                    search_jobs=job_finder,
                    extract_jd=job_extractor,
                    filter_fit=job_fit_analyzer,
                ),
            }
        ),
    )
