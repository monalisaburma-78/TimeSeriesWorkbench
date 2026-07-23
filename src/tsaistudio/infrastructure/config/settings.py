"""Centralized application configuration and its layered loader.

:class:`AppConfig` is the single aggregate object every module reads settings
from. It is assembled by :func:`load_config` which merges, in increasing order
of precedence:

    1. Built-in defaults (the ``Field(default=...)`` values on each config model)
    2. A YAML config file (default: ``configs/default.yaml``)
    3. A ``.env`` file (loaded into the process environment)
    4. Environment variables prefixed ``TSAISTUDIO_`` (highest precedence)

Nested keys use a double-underscore delimiter, e.g.::

    TSAISTUDIO_DATABASE__URL=sqlite:///custom.db
    TSAISTUDIO_LOGGING__LEVEL=DEBUG
    TSAISTUDIO_ENVIRONMENT__DEBUG=true

This mirrors ``pydantic-settings`` semantics without requiring that (optional)
dependency to be installed.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from tsaistudio.infrastructure.config.database_config import DatabaseConfig
from tsaistudio.infrastructure.config.dbt_config import DbtConfig
from tsaistudio.infrastructure.config.environment import PROJECT_ROOT, EnvironmentConfig
from tsaistudio.infrastructure.config.logging_config import LoggingConfig
from tsaistudio.infrastructure.config.ml_config import MLConfig

#: Environment-variable prefix and nesting delimiter.
ENV_PREFIX = "TSAISTUDIO_"
ENV_NESTED_DELIMITER = "__"

#: Default locations (overridable via :func:`load_config` arguments).
DEFAULT_CONFIG_FILE = PROJECT_ROOT / "configs" / "default.yaml"
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"


class AppConfig(BaseModel):
    """The aggregate application configuration.

    Groups the domain-specific config sections. Access nested settings via
    attributes, e.g. ``config.database.url`` or ``config.logging.level``.
    """

    app_name: str = Field(default="TimeSeriesAIStudio")
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    dbt: DbtConfig = Field(default_factory=DbtConfig)
    ml: MLConfig = Field(default_factory=MLConfig)


# --------------------------------------------------------------------------- #
# Loader helpers
# --------------------------------------------------------------------------- #
def _load_env_file(env_file: Path) -> None:
    """Load ``env_file`` into ``os.environ`` without overriding existing vars.

    Uses ``python-dotenv`` when available; otherwise falls back to a minimal
    ``KEY=VALUE`` parser (ignores blanks and ``#`` comments).
    """
    if not env_file.exists():
        return
    try:  # prefer python-dotenv when installed
        from dotenv import load_dotenv

        load_dotenv(dotenv_path=env_file, override=False)
        return
    except Exception:  # pragma: no cover - fallback path
        pass

    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _load_yaml_file(config_file: Path) -> dict[str, Any]:
    """Return the parsed YAML config mapping, or ``{}`` when absent/empty."""
    if not config_file.exists():
        return {}
    import yaml

    data = yaml.safe_load(config_file.read_text(encoding="utf-8"))
    return data or {}


def _collect_env_overrides() -> dict[str, Any]:
    """Build a nested override mapping from ``TSAISTUDIO_``-prefixed env vars.

    ``TSAISTUDIO_DATABASE__URL=x`` becomes ``{"database": {"url": "x"}}``.
    """
    overrides: dict[str, Any] = {}
    for name, value in os.environ.items():
        if not name.startswith(ENV_PREFIX):
            continue
        path = name[len(ENV_PREFIX) :].lower().split(ENV_NESTED_DELIMITER)
        cursor = overrides
        for part in path[:-1]:
            cursor = cursor.setdefault(part, {})  # type: ignore[assignment]
        cursor[path[-1]] = value
    return overrides


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` into ``base`` (override wins)."""
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(
    config_file: Path | None = None,
    env_file: Path | None = None,
) -> AppConfig:
    """Assemble an :class:`AppConfig` from all configured sources.

    Args:
        config_file: YAML file to read; defaults to ``configs/default.yaml``.
        env_file: ``.env`` file to load; defaults to project-root ``.env``.

    Returns:
        A validated :class:`AppConfig`.

    Raises:
        ConfigurationError: If validation of the merged configuration fails.
    """
    from tsaistudio.infrastructure.exceptions import ConfigurationError

    _load_env_file(env_file or DEFAULT_ENV_FILE)

    file_values = _load_yaml_file(config_file or DEFAULT_CONFIG_FILE)
    env_values = _collect_env_overrides()
    merged = _deep_merge(file_values, env_values)

    try:
        return AppConfig(**merged)
    except Exception as exc:  # pydantic ValidationError and friends
        raise ConfigurationError(
            "Failed to build application configuration.", cause=exc
        ) from exc


@lru_cache
def get_settings() -> AppConfig:
    """Return the process-wide, cached :class:`AppConfig`.

    Call :func:`reload_settings` after mutating the environment in tests.
    """
    return load_config()


def reload_settings() -> AppConfig:
    """Clear the cache and rebuild settings (primarily for tests)."""
    get_settings.cache_clear()
    return get_settings()
