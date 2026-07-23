"""Loader selection factory.

:class:`LoaderFactory` picks the correct :class:`IDataLoader` for an
:class:`IngestionRequest` by asking each registered loader whether it
``supports`` the request. Selection is therefore based on file extension (file
sources) or the database backend / file kind (SQL sources), exactly as required.

New source types are supported by registering another loader — the factory,
service and callers stay unchanged (Open/Closed).
"""
from __future__ import annotations

from tsaistudio.data.ingestion.exceptions import UnsupportedSourceError
from tsaistudio.data.ingestion.interfaces import IDataLoader
from tsaistudio.data.ingestion.models import IngestionRequest
from tsaistudio.data.ingestion.readers import (
    CSVLoader,
    ExcelLoader,
    ParquetLoader,
    SQLAlchemyLoader,
    SQLiteLoader,
)
from tsaistudio.infrastructure.logging import get_logger

_logger = get_logger(__name__)

#: Built-in loader classes, in priority order. SQLite precedes the generic
#: SQLAlchemy loader so ``sqlite://`` sources resolve to the specialized loader.
_DEFAULT_LOADERS: tuple[type[IDataLoader], ...] = (
    CSVLoader,
    ExcelLoader,
    ParquetLoader,
    SQLiteLoader,
    SQLAlchemyLoader,
)


class LoaderFactory:
    """Creates the appropriate loader instance for a request."""

    def __init__(self, loaders: tuple[type[IDataLoader], ...] | None = None) -> None:
        self._loader_classes: list[type[IDataLoader]] = list(loaders or _DEFAULT_LOADERS)

    def register(self, loader_cls: type[IDataLoader], *, first: bool = False) -> None:
        """Register an additional loader class.

        Args:
            loader_cls: The :class:`IDataLoader` subclass to add.
            first: Insert at the front so it is considered before built-ins.
        """
        if first:
            self._loader_classes.insert(0, loader_cls)
        else:
            self._loader_classes.append(loader_cls)

    def get_loader(self, request: IngestionRequest) -> IDataLoader:
        """Return an instance of the first loader that supports ``request``.

        Raises:
            UnsupportedSourceError: If no registered loader supports the request.
        """
        for loader_cls in self._loader_classes:
            loader = loader_cls()
            if loader.supports(request):
                _logger.debug("Selected %s for request.", loader_cls.__name__)
                return loader
        raise UnsupportedSourceError(
            "No loader supports the given request.",
            path=str(request.path) if request.path else None,
            connection=request.connection,
        )

    def available_loaders(self) -> list[str]:
        """Return the names of registered loader classes (priority order)."""
        return [c.__name__ for c in self._loader_classes]
