"""Centralized logging system.

Public API:
    * :func:`configure_logging` — idempotently install handlers on the root
      ``tsaistudio`` logger from a :class:`LoggingConfig`.
    * :func:`get_logger` — the logger factory returning module-scoped loggers.
    * :class:`LoggerFactory` — object-oriented wrapper for DI registration.

Design:
    All application loggers are children of a single root logger named
    ``tsaistudio``. Handlers are attached only to that root; child loggers
    propagate to it. This keeps configuration in exactly one place and makes
    ``get_logger(__name__)`` cheap and side-effect free.
"""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from typing import TYPE_CHECKING

from tsaistudio.infrastructure.logging.formatters import build_formatter

if TYPE_CHECKING:  # avoid importing config at module import time (no cycles)
    from tsaistudio.infrastructure.config.logging_config import LoggingConfig

#: Name of the application's root logger. All module loggers hang off this.
ROOT_LOGGER_NAME = "tsaistudio"

#: Guard so repeated calls don't stack duplicate handlers.
_CONFIGURED = False


def configure_logging(config: "LoggingConfig | None" = None, *, force: bool = False) -> logging.Logger:
    """Install console and rotating-file handlers on the root app logger.

    Idempotent: subsequent calls are no-ops unless ``force=True``.

    Args:
        config: Logging settings. When ``None``, the active
            :class:`LoggingConfig` is read from application settings.
        force: Reconfigure even if logging was already configured.

    Returns:
        The configured root ``tsaistudio`` logger.
    """
    global _CONFIGURED

    if config is None:
        from tsaistudio.infrastructure.config import get_settings

        config = get_settings().logging

    root = logging.getLogger(ROOT_LOGGER_NAME)

    if _CONFIGURED and not force:
        return root

    # Reset any previously-attached handlers before (re)configuring.
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    root.setLevel(config.level.to_logging_level())
    root.propagate = False  # don't double-log through the Python root logger

    formatter = build_formatter(config.fmt, config.datefmt, json_format=config.json_format)

    if config.console_enabled:
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        root.addHandler(console)

    if config.file_enabled:
        config.log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            filename=config.log_file_path,
            maxBytes=config.max_bytes,
            backupCount=config.backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    _CONFIGURED = True
    return root


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a module-scoped logger under the ``tsaistudio`` root.

    Prefer ``get_logger(__name__)`` at module top level. Passing ``None`` returns
    the root application logger.

    Note:
        This does **not** call :func:`configure_logging`; the composition root is
        responsible for configuring logging once at startup. Unconfigured loggers
        still work (they simply have no handlers yet).
    """
    if name is None or name == ROOT_LOGGER_NAME:
        return logging.getLogger(ROOT_LOGGER_NAME)
    # Namespace external module paths under the app root logger.
    if name.startswith(ROOT_LOGGER_NAME + ".") or name == ROOT_LOGGER_NAME:
        return logging.getLogger(name)
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")


class LoggerFactory:
    """Object-oriented logger factory, convenient for DI registration.

    Wrapping :func:`get_logger` behind an instance lets services depend on an
    injected factory rather than a module-level function (testability / DIP).
    """

    def __init__(self, config: "LoggingConfig | None" = None, *, auto_configure: bool = False) -> None:
        self._config = config
        if auto_configure:
            configure_logging(config)

    def configure(self, *, force: bool = False) -> logging.Logger:
        """Configure the root logger using this factory's config."""
        return configure_logging(self._config, force=force)

    def get_logger(self, name: str | None = None) -> logging.Logger:
        """Return a module-scoped logger (see :func:`get_logger`)."""
        return get_logger(name)
