"""Log formatters (plain text and JSON)."""
from __future__ import annotations

import json
import logging
from typing import Any


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON for structured log aggregation.

    Includes standard fields plus any ``extra=`` attributes attached to the
    record and full exception info when present.
    """

    #: Attributes that are part of ``LogRecord`` internals, excluded from extras.
    _RESERVED: frozenset[str] = frozenset(
        logging.makeLogRecord({}).__dict__.keys()
    ) | {"message", "asctime"}

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        # Attach user-supplied `extra=` fields.
        for key, value in record.__dict__.items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def build_formatter(fmt: str, datefmt: str, *, json_format: bool = False) -> logging.Formatter:
    """Return a :class:`logging.Formatter` for the requested style.

    Args:
        fmt: ``logging`` format string (ignored when ``json_format`` is True).
        datefmt: Timestamp format string.
        json_format: When True, return a :class:`JsonFormatter`.
    """
    if json_format:
        return JsonFormatter(datefmt=datefmt)
    return logging.Formatter(fmt=fmt, datefmt=datefmt)
