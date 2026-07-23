"""Base plugin contract and metadata."""
from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PluginKind(str, Enum):
    """The categories of pluggable capability in the platform."""

    PREPROCESSOR = "preprocessor"
    FEATURE_ENGINEER = "feature_engineer"
    MODEL = "model"
    METRIC = "metric"
    EXPLAINER = "explainer"
    VISUALIZER = "visualizer"
    REPORT = "report"
    EXPORTER = "exporter"


@dataclass(frozen=True, slots=True)
class PluginMetadata:
    """Descriptive, registry-facing metadata for a plugin.

    Attributes:
        id: Unique, stable identifier (e.g. ``"model.xgboost.regressor"``).
        kind: The :class:`PluginKind` this plugin provides.
        name: Human-friendly display name.
        version: Semantic version string.
        description: Short description shown in the UI.
        tags: Free-form discovery tags.
    """

    id: str
    kind: PluginKind
    name: str
    version: str = "0.1.0"
    description: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


class BasePlugin(ABC):
    """Mixin every concrete plugin inherits (alongside its capability interface).

    Concrete plugins must define :attr:`metadata`. The capability contract
    (e.g. :class:`IModel`) is supplied by the interface they *also* inherit.
    """

    #: Must be overridden by each concrete plugin.
    metadata: PluginMetadata

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        # TODO: optionally auto-register subclasses here once implementations land.
