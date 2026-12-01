import logging

import colorlog


class LoggerService:
    """Centralized logging configuration and child-logger factory service."""

    ROOT_NAME = "job_agent"

    def __init__(self, level: int = logging.INFO) -> None:
        self.level = level
        self._root_logger = colorlog.getLogger(self.ROOT_NAME)
        self._configured = False

    def setup(self) -> logging.Logger:
        """Configures colored console logging on the root logger (idempotent)."""
        if not self._configured:
            handler = colorlog.StreamHandler()
            handler.setFormatter(
                colorlog.ColoredFormatter(
                    "%(asctime)s - %(name)s - %(log_color)s%(levelname)s%(reset)s - %(message)s",
                    log_colors={
                        "DEBUG": "cyan",
                        "INFO": "green",
                        "WARNING": "yellow",
                        "ERROR": "red",
                        "CRITICAL": "red,bg_white",
                    },
                )
            )
            root = colorlog.getLogger()
            if not root.handlers:
                root.addHandler(handler)
            root.setLevel(self.level)
            logging.getLogger("browser_use").setLevel(self.level)
            self._configured = True
        return self._root_logger

    def get_logger(self, name: str | None = None) -> logging.Logger:
        """Returns the base ``job_agent`` logger or a named child logger."""
        if name is None:
            return self._root_logger
        return self._root_logger.getChild(name)
