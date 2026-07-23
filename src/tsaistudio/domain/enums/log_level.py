"""Log-level enumeration mapped to the standard :mod:`logging` levels."""
from __future__ import annotations

import logging
from enum import Enum


class LogLevel(str, Enum):
    """Supported logging levels.

    The string values match logging level names so they can be read directly
    from configuration/environment variables, while :meth:`to_logging_level`
    converts to the numeric constants expected by the :mod:`logging` module.
    """

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

    def to_logging_level(self) -> int:
        """Return the numeric :mod:`logging` level for this member."""
        return logging.getLevelNamesMapping()[self.value]

    @classmethod
    def from_any(cls, value: "str | int | LogLevel") -> "LogLevel":
        """Coerce a string, int, or :class:`LogLevel` into a :class:`LogLevel`.

        Args:
            value: A level name (``"INFO"``), numeric level (``20``) or member.

        Returns:
            The matching :class:`LogLevel`.

        Raises:
            ValueError: If ``value`` cannot be mapped to a known level.
        """
        if isinstance(value, cls):
            return value
        if isinstance(value, int):
            name = logging.getLevelName(value)
            return cls(name)
        return cls(str(value).upper())
