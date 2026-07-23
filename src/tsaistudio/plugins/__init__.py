"""Plugin architecture core.

All extensible capabilities (preprocessing, feature engineering, models,
metrics, explainers, reports, exporters) are plugins registered against the
central :class:`PluginRegistry`. New capabilities are added by writing a plugin
and registering it — existing code is never modified (Open/Closed Principle).
"""
from __future__ import annotations

from .base import BasePlugin, PluginMetadata, PluginKind
from .registry import PluginRegistry, registry
from .loader import PluginLoader

__all__ = [
    "BasePlugin",
    "PluginMetadata",
    "PluginKind",
    "PluginRegistry",
    "registry",
    "PluginLoader",
]
