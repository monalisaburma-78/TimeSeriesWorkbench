"""Unit tests for the project foundation (config, logging, DI, registry, utils).

These assert the *contracts* of the reusable infrastructure. No business logic is
exercised (there is none yet).
"""
from __future__ import annotations

import logging

import pytest

from tsaistudio.common.base import BaseModel, BaseValidator
from tsaistudio.common.factories import ModelFactory
from tsaistudio.common.registry import Registry
from tsaistudio.domain.enums import FileFormat, LogLevel, TaskType
from tsaistudio.infrastructure.config import (
    AppConfig,
    DatabaseConfig,
    load_config,
)
from tsaistudio.infrastructure.di import Container, bootstrap_container
from tsaistudio.infrastructure.exceptions import (
    ApplicationError,
    ConfigurationError,
    DependencyInjectionError,
    ModelError,
    RegistryError,
    ValidationError,
)
from tsaistudio.infrastructure.logging import LoggerFactory, get_logger
from tsaistudio.infrastructure.utils import FileUtils, TimeUtils, ValidationUtils


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
def test_load_config_defaults() -> None:
    cfg = load_config()
    assert isinstance(cfg, AppConfig)
    assert cfg.app_name == "TimeSeriesAIStudio"
    assert cfg.ml.default_task is TaskType.FORECASTING


def test_env_override_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TSAISTUDIO_LOGGING__LEVEL", "DEBUG")
    monkeypatch.setenv("TSAISTUDIO_DATABASE__ECHO", "true")
    cfg = load_config()
    assert cfg.logging.level is LogLevel.DEBUG
    assert cfg.database.echo is True


def test_database_type_inferred_from_url() -> None:
    assert DatabaseConfig(url="postgresql://u:p@h/db").database_type.value == "postgresql"
    assert DatabaseConfig().database_type.value == "sqlite"


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
def test_get_logger_namespaced() -> None:
    assert get_logger("data.ingestion").name == "tsaistudio.data.ingestion"
    assert get_logger().name == "tsaistudio"


def test_logger_factory_configures_root() -> None:
    from tsaistudio.infrastructure.config import get_settings

    LoggerFactory(get_settings().logging).configure(force=True)
    root = logging.getLogger("tsaistudio")
    assert root.handlers  # at least one handler attached


# --------------------------------------------------------------------------- #
# Dependency injection
# --------------------------------------------------------------------------- #
def test_container_singleton_vs_factory() -> None:
    c = Container()
    c.register_singleton(int, lambda: object())  # cached
    first = c.resolve(int)
    assert c.resolve(int) is first

    counter = {"n": 0}

    def make() -> object:
        counter["n"] += 1
        return object()

    c.register_factory(str, make)
    assert c.resolve(str) is not c.resolve(str)
    assert counter["n"] == 2


def test_container_missing_binding_raises() -> None:
    with pytest.raises(DependencyInjectionError):
        Container().resolve("nope")


def test_bootstrap_registers_foundation() -> None:
    c = bootstrap_container(Container())
    assert isinstance(c.resolve(AppConfig), AppConfig)
    assert isinstance(c.resolve(LoggerFactory), LoggerFactory)


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #
def test_registry_register_get_and_duplicate() -> None:
    reg: Registry[type] = Registry("t")

    @reg.register("naive")
    class Naive: ...

    assert reg.get("naive") is Naive
    assert "naive" in reg
    with pytest.raises(RegistryError):
        reg.register("naive", Naive)
    reg.register("naive", Naive, override=True)  # allowed


def test_registry_unknown_key_raises() -> None:
    with pytest.raises(RegistryError):
        Registry("t").get("missing")


# --------------------------------------------------------------------------- #
# Exceptions
# --------------------------------------------------------------------------- #
def test_exception_chaining_and_context() -> None:
    try:
        try:
            int("x")
        except ValueError as ve:
            raise ConfigurationError("bad", cause=ve, key="PORT")
    except ApplicationError as exc:
        assert exc.__cause__ is not None
        assert exc.context["key"] == "PORT"
        assert exc.to_dict()["error"] == "ConfigurationError"


def test_exception_hierarchy_root() -> None:
    assert issubclass(ConfigurationError, ApplicationError)
    assert issubclass(ModelError, ApplicationError)


# --------------------------------------------------------------------------- #
# Base classes
# --------------------------------------------------------------------------- #
def test_base_classes_are_abstract() -> None:
    with pytest.raises(TypeError):
        BaseValidator()  # type: ignore[abstract]


def test_base_model_lifecycle_guard() -> None:
    class DummyModel(BaseModel):
        supported_tasks = (TaskType.REGRESSION,)

        def fit(self, X, y=None, **kwargs):  # type: ignore[override]
            self.is_fitted = True
            return self

        def predict(self, X, **kwargs):  # type: ignore[override]
            self._check_is_fitted()
            return []

    m = DummyModel()
    with pytest.raises(ModelError):
        m.predict([1, 2, 3])
    m.fit([1], [1])
    assert m.predict([1]) == []


# --------------------------------------------------------------------------- #
# Factories (placeholders)
# --------------------------------------------------------------------------- #
def test_model_factory_is_placeholder() -> None:
    with pytest.raises(NotImplementedError):
        ModelFactory().create("naive")


# --------------------------------------------------------------------------- #
# Utilities
# --------------------------------------------------------------------------- #
def test_file_utils() -> None:
    assert FileUtils.detect_format("x/data.parquet") is FileFormat.PARQUET
    assert FileUtils.detect_format("x/data.unknown") is None
    assert FileUtils.human_size(1536) == "1.5 KB"


def test_time_utils() -> None:
    assert TimeUtils.format_duration(3723) == "1h 02m 03s"
    assert TimeUtils.format_duration(0.25) == "250ms"
    assert len(TimeUtils.timestamp_slug()) == 15


def test_validation_utils() -> None:
    assert ValidationUtils.require_non_empty_str("ok", "x") == "ok"
    with pytest.raises(ValidationError):
        ValidationUtils.require_type(5, str, "x")
    with pytest.raises(ValidationError):
        ValidationUtils.require_in_range(11, "x", maximum=10)
