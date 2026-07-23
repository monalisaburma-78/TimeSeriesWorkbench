"""Ingestion port: the loader abstraction.

:class:`IDataLoader` is the contract the :class:`~tsaistudio.data.ingestion.factory.LoaderFactory`
and :class:`~tsaistudio.data.ingestion.ingestion_service.IngestionService` depend
on. Concrete loaders implement it (via :class:`BaseDataLoader`), so new source
types are added without changing the factory or service (Open/Closed).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from tsaistudio.data.ingestion.models import IngestionRequest, LoadedDataset


class IDataLoader(ABC):
    """Loads a single kind of source into a standardized :class:`LoadedDataset`."""

    @abstractmethod
    def supports(self, request: IngestionRequest) -> bool:
        """Return ``True`` if this loader can satisfy ``request``."""
        raise NotImplementedError

    @abstractmethod
    def load(self, request: IngestionRequest) -> LoadedDataset:
        """Load the source described by ``request`` and return a dataset bundle."""
        raise NotImplementedError
