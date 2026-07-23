"""Logging configuration consumed by :mod:`tsaistudio.infrastructure.logging`."""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from tsaistudio.domain.enums import LogLevel
from tsaistudio.infrastructure.config.environment import PROJECT_ROOT

DEFAULT_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class LoggingConfig(BaseModel):
    """Declarative logging settings.

    Drives both the console handler and the rotating file handler created by the
    logging factory. No handlers are constructed here — this is pure data.
    """

    level: LogLevel = Field(default=LogLevel.INFO, description="Root log level.")

    # Console
    console_enabled: bool = Field(default=True)

    # Rotating file
    file_enabled: bool = Field(default=True)
    log_dir: Path = Field(default=PROJECT_ROOT / "logs")
    file_name: str = Field(default="tsaistudio.log")
    max_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, description="Rotate at N bytes.")
    backup_count: int = Field(default=5, ge=0, description="Number of rotated backups to keep.")

    # Formatting
    fmt: str = Field(default=DEFAULT_LOG_FORMAT, description="Log record format string.")
    datefmt: str = Field(default=DEFAULT_DATE_FORMAT, description="Timestamp format.")
    json_format: bool = Field(default=False, description="Emit structured JSON logs.")

    @property
    def log_file_path(self) -> Path:
        """Full path to the active log file."""
        return self.log_dir / self.file_name
