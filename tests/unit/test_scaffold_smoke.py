"""Smoke tests proving the architecture scaffold imports and wires correctly.

These do NOT test business logic (there is none yet). They guard the structural
contracts so module-by-module development starts from a green baseline.
"""
from __future__ import annotations

import importlib

import pytest

from tsaistudio.domain.enums import TaskType
from tsaistudio.plugins import BasePlugin, PluginKind, PluginMetadata, PluginRegistry


def test_task_type_has_four_families() -> None:
    assert {t.value for t in TaskType} == {
        "forecasting",
        "regression",
        "classification",
        "anomaly_detection",
    }


def test_core_packages_import() -> None:
    for mod in [
        "tsaistudio",
        "tsaistudio.domain.interfaces",
        "tsaistudio.infrastructure.config",
        "tsaistudio.infrastructure.logging",
        "tsaistudio.infrastructure.exceptions",
        "tsaistudio.infrastructure.di",
        "tsaistudio.plugins",
    ]:
        assert importlib.import_module(mod) is not None


def test_registry_register_and_resolve() -> None:
    reg = PluginRegistry()

    class Dummy(BasePlugin):
        metadata = PluginMetadata(id="test.dummy", kind=PluginKind.MODEL, name="Dummy")

    reg.register(Dummy)
    assert reg.get("test.dummy") is Dummy
    assert Dummy in reg.list(kind=PluginKind.MODEL)


def test_registry_rejects_duplicate_ids() -> None:
    reg = PluginRegistry()

    class A(BasePlugin):
        metadata = PluginMetadata(id="dup", kind=PluginKind.METRIC, name="A")

    class B(BasePlugin):
        metadata = PluginMetadata(id="dup", kind=PluginKind.METRIC, name="B")

    reg.register(A)
    with pytest.raises(ValueError):
        reg.register(B)
