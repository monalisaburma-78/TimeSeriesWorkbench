"""Ingestion service — the module's public facade.

Coordinates loader selection (via :class:`LoaderFactory`) and execution, exposing
a small, ergonomic API. This is the seam other modules and the UI depend on; they
never instantiate loaders directly.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tsaistudio.common.base import BaseService
from tsaistudio.data.ingestion.factory import LoaderFactory
from tsaistudio.data.ingestion.models import IngestionRequest, LoadedDataset


class IngestionService(BaseService):
    """Facade over the data-ingestion module.

    Args:
        factory: Loader factory to use; a default one is created when omitted
            (dependency-injection friendly).
    """

    def __init__(self, factory: LoaderFactory | None = None) -> None:
        super().__init__()
        self._factory = factory or LoaderFactory()

    # -- Primary API -------------------------------------------------------- #
    def load(self, request: IngestionRequest) -> LoadedDataset:
        """Load any supported source described by ``request``.

        Raises:
            UnsupportedSourceError: If no loader supports the request.
            DataIngestionError: On read failures.
            ValidationError: On empty datasets, missing targets, etc.
        """
        loader = self._factory.get_loader(request)
        return loader.load(request)

    # -- Convenience wrappers ---------------------------------------------- #
    def load_file(
        self,
        path: str | Path,
        *,
        target_column: str | None = None,
        datetime_columns: list[str] | None = None,
        max_file_size_mb: float | None = None,
        name: str | None = None,
        on_duplicate_columns: str = "warn",
        **options: Any,
    ) -> LoadedDataset:
        """Load a CSV/Excel/Parquet file (loader chosen by extension)."""
        request = IngestionRequest(
            path=path,
            target_column=target_column,
            datetime_columns=datetime_columns,
            max_file_size_mb=max_file_size_mb,
            name=name,
            on_duplicate_columns=on_duplicate_columns,
            options=options,
        )
        return self.load(request)

    def load_sql(
        self,
        connection: str | None = None,
        *,
        engine: Any | None = None,
        query: str | None = None,
        table: str | None = None,
        target_column: str | None = None,
        datetime_columns: list[str] | None = None,
        name: str | None = None,
        on_duplicate_columns: str = "warn",
        **options: Any,
    ) -> LoadedDataset:
        """Load from a SQL source via a connection URL or a pre-built engine."""
        request = IngestionRequest(
            connection=connection,
            engine=engine,
            query=query,
            table=table,
            target_column=target_column,
            datetime_columns=datetime_columns,
            name=name,
            on_duplicate_columns=on_duplicate_columns,
            options=options,
        )
        return self.load(request)

    def available_loaders(self) -> list[str]:
        """Return the names of the loaders this service can dispatch to."""
        return self._factory.available_loaders()
