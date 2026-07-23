"""Central plugin registry (in-memory, process-wide singleton)."""
from __future__ import annotations

from typing import Iterable

from .base import BasePlugin, PluginKind, PluginMetadata


class PluginRegistry:
    """Registers and resolves plugins by id and by kind.

    The registry is deliberately tiny and dependency-free so every layer can
    depend on it. Discovery/instantiation live in :class:`PluginLoader`.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, type[BasePlugin]] = {}

    def register(self, plugin_cls: type[BasePlugin]) -> type[BasePlugin]:
        """Register ``plugin_cls``. Usable as a decorator.

        TODO: validate that ``plugin_cls.metadata`` is present and unique.
        """
        meta: PluginMetadata = getattr(plugin_cls, "metadata", None)  # type: ignore[assignment]
        if meta is None:
            raise ValueError(f"{plugin_cls!r} is missing required `metadata`.")
        if meta.id in self._by_id:
            raise ValueError(f"Duplicate plugin id: {meta.id!r}")
        self._by_id[meta.id] = plugin_cls
        return plugin_cls

    def get(self, plugin_id: str) -> type[BasePlugin]:
        """Return the plugin class registered under ``plugin_id``."""
        try:
            return self._by_id[plugin_id]
        except KeyError as exc:  # pragma: no cover - trivial
            raise KeyError(f"No plugin registered with id {plugin_id!r}") from exc

    def list(self, kind: PluginKind | None = None) -> list[type[BasePlugin]]:
        """List registered plugin classes, optionally filtered by ``kind``."""
        classes: Iterable[type[BasePlugin]] = self._by_id.values()
        if kind is None:
            return list(classes)
        return [c for c in classes if c.metadata.kind is kind]

    def clear(self) -> None:
        """Remove all registrations (primarily for tests)."""
        self._by_id.clear()


#: Process-wide default registry instance.
registry = PluginRegistry()
