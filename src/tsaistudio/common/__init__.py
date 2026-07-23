"""Shared kernel: cross-cutting foundation reused by every layer.

Contains the reusable building blocks that don't belong to a single layer:

    * :mod:`.base` — abstract base classes (``BaseService``, ``BaseEngine``,
      ``BaseRepository``, ``BaseValidator``, ``BaseExporter``,
      ``BaseVisualizer``, ``BaseModel``; re-exports ``BasePlugin``).
    * :mod:`.registry` / :mod:`.registries` — the generic registry and the
      process-wide named registries.
    * :mod:`.factories` — registry-backed object factories (placeholders).
    * :mod:`.constants` — centralized non-enum constants.

This package depends only on the domain and infrastructure layers, never the
other way around.
"""
from __future__ import annotations

from .base import (
    BaseComponent,
    BaseEngine,
    BaseExporter,
    BaseModel,
    BasePlugin,
    BaseRepository,
    BaseService,
    BaseValidator,
    BaseVisualizer,
)
from .factories import (
    BaseFactory,
    EngineFactory,
    ExporterFactory,
    ModelFactory,
    PluginFactory,
    VisualizerFactory,
)
from .registry import Registry

__all__ = [
    # base classes
    "BaseComponent",
    "BaseService",
    "BaseEngine",
    "BaseRepository",
    "BaseValidator",
    "BaseExporter",
    "BaseVisualizer",
    "BaseModel",
    "BasePlugin",
    # registry
    "Registry",
    # factories
    "BaseFactory",
    "EngineFactory",
    "PluginFactory",
    "ModelFactory",
    "ExporterFactory",
    "VisualizerFactory",
]
