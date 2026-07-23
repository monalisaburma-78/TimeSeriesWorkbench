"""Plugin discovery / loading.

Discovers plugins from (a) internal packages and (b) Python entry points, so
third parties can ship plugins as separate distributions.
"""
from __future__ import annotations

from typing import Any

from .registry import PluginRegistry, registry as default_registry


class PluginLoader:
    """Discovers and registers plugins into a :class:`PluginRegistry`."""

    #: setuptools entry-point group third-party plugins advertise under.
    ENTRY_POINT_GROUP = "tsaistudio.plugins"

    def __init__(self, registry: PluginRegistry | None = None) -> None:
        self._registry = registry or default_registry

    def load_builtin(self) -> None:
        """Import internal plugin packages so their classes self-register.

        TODO: import tsaistudio.ml.models.*, preprocessing.*, etc.
        """
        raise NotImplementedError

    def load_entry_points(self) -> None:
        """Discover third-party plugins via ``importlib.metadata`` entry points.

        TODO: iterate entry points in ``ENTRY_POINT_GROUP`` and register them.
        """
        raise NotImplementedError

    def load_all(self) -> Any:
        """Load builtin + entry-point plugins and return the registry."""
        # TODO: call load_builtin() then load_entry_points().
        raise NotImplementedError
