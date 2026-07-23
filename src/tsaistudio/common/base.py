"""Reusable abstract base classes shared across layers.

These extend the pure domain *ports* (``tsaistudio.domain.interfaces``) with
cross-cutting behaviour every concrete implementation wants — chiefly a
module-scoped logger and lifecycle hooks — while leaving all domain-specific
methods abstract. Concrete implementations live in their respective layers and
inherit from these.

Relationship to interfaces:
    * ``IRepository`` (port)  ->  :class:`BaseRepository` (template base)
    * ``IDataValidator``      ->  :class:`BaseValidator`
    * ``IExporter``           ->  :class:`BaseExporter`
    * ``IVisualizer``         ->  :class:`BaseVisualizer`
    * ``IModel``              ->  :class:`BaseModel`

No business logic is implemented here.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from tsaistudio.domain.interfaces import (
    IDataValidator,
    IExporter,
    IModel,
    IRepository,
    IVisualizer,
)
from tsaistudio.infrastructure.logging import get_logger

# Re-exported for discoverability; the canonical definition lives in plugins.
from tsaistudio.plugins.base import BasePlugin  # noqa: F401

T = TypeVar("T")
TIn = TypeVar("TIn")
TOut = TypeVar("TOut")


class BaseComponent(ABC):
    """Root mixin giving every foundation component a lazily-created logger."""

    def __init__(self) -> None:
        self._logger: logging.Logger | None = None

    @property
    def logger(self) -> logging.Logger:
        """A logger named ``tsaistudio.<module>.<ClassName>``."""
        if self._logger is None:
            self._logger = get_logger(f"{type(self).__module__}.{type(self).__name__}")
        return self._logger


class BaseService(BaseComponent, ABC):
    """Base class for application-layer services (use-case coordinators).

    Services orchestrate domain/infra collaborators. They receive dependencies
    via the constructor (injected by the DI container) — never construct them
    internally.
    """

    def initialize(self) -> None:
        """Optional startup hook (open resources, warm caches). No-op by default."""

    def shutdown(self) -> None:
        """Optional teardown hook (release resources). No-op by default."""


class BaseEngine(BaseComponent, ABC, Generic[TIn, TOut]):
    """Template-method base for processing engines (preprocessing, ML, dbt, ...).

    Subclasses implement :meth:`_execute`; :meth:`run` wraps it with ``setup`` /
    ``teardown`` hooks so cross-cutting concerns stay in one place.
    """

    def setup(self) -> None:
        """Prepare the engine before execution. No-op by default."""

    def teardown(self) -> None:
        """Clean up after execution. No-op by default."""

    @abstractmethod
    def _execute(self, data: TIn, **kwargs: Any) -> TOut:
        """Core engine logic. Implemented by subclasses.

        TODO: implement in concrete engines.
        """
        raise NotImplementedError

    def run(self, data: TIn, **kwargs: Any) -> TOut:
        """Execute the engine end-to-end (``setup`` -> ``_execute`` -> ``teardown``)."""
        self.setup()
        try:
            return self._execute(data, **kwargs)
        finally:
            self.teardown()


class BaseRepository(BaseComponent, IRepository[T], ABC):
    """Template base for persistence repositories.

    Inherits the :class:`IRepository` CRUD contract and adds a logger. All CRUD
    methods remain abstract — implement them against a concrete store.
    """


class BaseValidator(BaseComponent, IDataValidator, ABC):
    """Template base for data validators (adds a logger to :class:`IDataValidator`)."""


class BaseExporter(BaseComponent, IExporter, ABC):
    """Template base for exporters (adds a logger to :class:`IExporter`)."""


class BaseVisualizer(BaseComponent, IVisualizer, ABC):
    """Template base for visualizers (adds a logger to :class:`IVisualizer`)."""


class BaseModel(BaseComponent, IModel, ABC):
    """Template base for model plugins.

    Adds a logger and a simple ``is_fitted`` lifecycle flag on top of the
    :class:`IModel` fit/predict contract. Concrete algorithms are provided by
    plugins in the ML layer.
    """

    def __init__(self) -> None:
        super().__init__()
        #: Set to ``True`` by concrete implementations at the end of ``fit``.
        self.is_fitted: bool = False

    def _check_is_fitted(self) -> None:
        """Raise if ``predict`` is called before ``fit``.

        Raises:
            ModelError: If the model has not been fitted.
        """
        if not self.is_fitted:
            from tsaistudio.infrastructure.exceptions import ModelError

            raise ModelError(f"{type(self).__name__} must be fitted before predict().")
