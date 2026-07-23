"""Shared pytest fixtures.

TODO: add fixtures for a temporary SQLite database, a fresh PluginRegistry,
sample dataframes, and a configured DI container.
"""
from __future__ import annotations

import pytest

from tsaistudio.plugins import PluginRegistry


@pytest.fixture()
def registry() -> PluginRegistry:
    """Return an isolated, empty plugin registry for a test."""
    return PluginRegistry()
