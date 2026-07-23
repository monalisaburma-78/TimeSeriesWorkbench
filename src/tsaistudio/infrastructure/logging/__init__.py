"""Centralized logging system.

Typical usage::

    from tsaistudio.infrastructure.logging import get_logger
    log = get_logger(__name__)
    log.info("hello")

The composition root calls :func:`configure_logging` once at startup.
"""
from __future__ import annotations

from .formatters import JsonFormatter, build_formatter
from .logger import (
    LoggerFactory,
    ROOT_LOGGER_NAME,
    configure_logging,
    get_logger,
)

__all__ = [
    "ROOT_LOGGER_NAME",
    "LoggerFactory",
    "JsonFormatter",
    "build_formatter",
    "configure_logging",
    "get_logger",
]
