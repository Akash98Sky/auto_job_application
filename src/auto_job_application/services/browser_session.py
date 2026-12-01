import asyncio
import atexit
from pathlib import Path
from typing import Any

from browser_use import Browser

from ..models.config import BrowserConfig
from .logger import LoggerService


class BrowserSessionService:
    """Manages a multi-tenant pool of browser-use Browser instances and orphan cleanup."""

    def __init__(
        self,
        config: BrowserConfig | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.config = config or BrowserConfig()
        self.logger = logger_service.get_logger(self.__class__.__name__)
        self._by_tenant: dict[str, Browser] = {}
        self._cleanup_tasks: set[asyncio.Task[Any]] = set()
        self.logger.info("BrowserSessionService initialized successfully.")
        atexit.register(self.close_all_sync)

    def close_all_sync(self) -> None:
        """Synchronously kills all active browser sessions on interpreter exit."""
        if not self._by_tenant:
            return

        self.logger.info("BrowserSessionService shutting down; killing active browser processes...")
        for tenant_id in list(self._by_tenant.keys()):
            browser = self._by_tenant.pop(tenant_id, None)
            if not browser:
                continue
            try:
                self.logger.info(f"Sync-killing browser session for tenant: '{tenant_id}'...")
                try:
                    loop = asyncio.get_running_loop()
                    if loop.is_running():
                        task = loop.create_task(browser.kill())
                        self._cleanup_tasks.add(task)
                        task.add_done_callback(self._cleanup_tasks.discard)
                    else:
                        asyncio.run(browser.kill())
                except RuntimeError:
                    asyncio.run(browser.kill())
            except Exception as e:
                self.logger.debug(f"Sync-killing failed for tenant '{tenant_id}': {e}")
        self._by_tenant.clear()

    async def get_browser(self, tenant_id: str = "main") -> Browser:
        """Retrieves an active Browser instance for ``tenant_id`` or starts a new one."""
        if tenant_id not in self._by_tenant:
            self.logger.info(f"Creating new browser session for tenant: '{tenant_id}'...")
            try:
                browser = Browser(
                    kind='chromium',
                    executable_path=self.config.executable_path,
                    user_data_dir=Path(self.config.user_data_dir).resolve(),
                    keep_alive=True,
                )
                await browser.start()
                self._by_tenant[tenant_id] = browser
                self.logger.info(f"Browser session started for tenant: '{tenant_id}'.")
            except Exception as e:
                self.logger.error(
                    f"Failed to initialize browser session for tenant '{tenant_id}': {e}"
                )
                raise
        return self._by_tenant[tenant_id]

    async def close_tenant(self, tenant_id: str) -> None:
        """Closes and terminates the browser session for ``tenant_id``."""
        browser = self._by_tenant.pop(tenant_id, None)
        if browser:
            self.logger.info(f"Closing browser session for tenant: '{tenant_id}'...")
            try:
                await browser.kill()
                self.logger.info(
                    f"Successfully terminated browser session for tenant: '{tenant_id}'."
                )
            except Exception as e:
                self.logger.warning(
                    f"Error while killing browser session for tenant '{tenant_id}': {e}"
                )

    async def close(self) -> None:
        """Closes all active browser sessions managed by this service."""
        self.logger.info("Closing all active browser sessions in BrowserSessionService...")
        for tenant_id in list(self._by_tenant.keys()):
            await self.close_tenant(tenant_id)
        self._by_tenant.clear()
