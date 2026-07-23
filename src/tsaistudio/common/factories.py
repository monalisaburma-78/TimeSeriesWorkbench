"""Object factories (placeholders).

Factories translate a *string identifier + parameters* into a constructed,
ready-to-use object by looking the identifier up in a registry. This keeps
construction logic in one place and out of business code.

**These are placeholders.** They define the intended interface and wiring but do
not construct real implementations yet — every ``create`` raises
``NotImplementedError`` pending the corresponding modules.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from tsaistudio.common.registries import (
    EXPORTER_REGISTRY,
    MODEL_REGISTRY,
    VISUALIZATION_REGISTRY,
)
from tsaistudio.common.registry import Registry

T = TypeVar("T")


class BaseFactory(ABC, Generic[T]):
    """Base class for registry-backed factories.

    Args:
        registry: The registry the factory resolves identifiers against.
    """

    def __init__(self, registry: Registry[type[Any]]) -> None:
        self._registry = registry

    @abstractmethod
    def create(self, identifier: str, **params: Any) -> T:
        """Construct and return an object for ``identifier``.

        TODO: resolve ``identifier`` via ``self._registry`` and instantiate with
        ``params`` (plus injected dependencies) once implementations exist.
        """
        raise NotImplementedError

    def available(self) -> list[str]:
        """Return the identifiers this factory can currently build."""
        return sorted(self._registry.keys())


class EngineFactory(BaseFactory[Any]):
    """Creates processing engines (preprocessing / feature-engineering / ...).

    TODO: implement engine construction from the appropriate registry.
    """

    def create(self, identifier: str, **params: Any) -> Any:
        raise NotImplementedError("EngineFactory.create is not implemented yet.")


class PluginFactory(BaseFactory[Any]):
    """Creates plugin instances from the plugin registry.

    TODO: resolve plugin classes and construct instances with injected deps.
    """

    def create(self, identifier: str, **params: Any) -> Any:
        raise NotImplementedError("PluginFactory.create is not implemented yet.")


class ModelFactory(BaseFactory[Any]):
    """Creates model instances from :data:`MODEL_REGISTRY`.

    TODO: instantiate the resolved model class with validated hyperparameters.
    """

    def __init__(self, registry: Registry[type[Any]] | None = None) -> None:
        super().__init__(registry or MODEL_REGISTRY)

    def create(self, identifier: str, **params: Any) -> Any:
        raise NotImplementedError("ModelFactory.create is not implemented yet.")


class ExporterFactory(BaseFactory[Any]):
    """Creates exporter instances from :data:`EXPORTER_REGISTRY`.

    TODO: instantiate the resolved exporter class.
    """

    def __init__(self, registry: Registry[type[Any]] | None = None) -> None:
        super().__init__(registry or EXPORTER_REGISTRY)

    def create(self, identifier: str, **params: Any) -> Any:
        raise NotImplementedError("ExporterFactory.create is not implemented yet.")


class VisualizerFactory(BaseFactory[Any]):
    """Creates visualizer instances from :data:`VISUALIZATION_REGISTRY`.

    TODO: instantiate the resolved visualizer class.
    """

    def __init__(self, registry: Registry[type[Any]] | None = None) -> None:
        super().__init__(registry or VISUALIZATION_REGISTRY)

    def create(self, identifier: str, **params: Any) -> Any:
        raise NotImplementedError("VisualizerFactory.create is not implemented yet.")
