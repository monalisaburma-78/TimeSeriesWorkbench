"""Abstract base classes for data loaders.

Layout:
    * :class:`BaseDataLoader` — the template-method engine shared by every loader
      (validation -> read -> inspect -> assemble). Also satisfies the domain
      :class:`~tsaistudio.domain.interfaces.IDataReader` port.
    * :class:`FileDataLoader` — adds file existence/size checks and format-based
      ``supports``/``can_read``; concrete file loaders implement ``_read_file``.
    * :class:`SqlDataLoader` — adds SQLAlchemy engine management; concrete SQL
      loaders implement ``_read_sql``.

Concrete algorithms live in :mod:`tsaistudio.data.ingestion.readers`.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tsaistudio.common.base import BaseComponent
from tsaistudio.data.ingestion.exceptions import (
    ReaderError,
    UnsupportedSourceError,
)
from tsaistudio.data.ingestion.inspection import DatasetInspector
from tsaistudio.data.ingestion.interfaces import IDataLoader
from tsaistudio.data.ingestion.models import (
    DatasetSchema,
    IngestionRequest,
    LoadedDataset,
    SourceInfo,
)
from tsaistudio.data.ingestion.validation import IngestionValidator
from tsaistudio.domain.enums import DataSourceType, FileFormat
from tsaistudio.domain.interfaces import IDataReader

if TYPE_CHECKING:
    import pandas as pd

#: SQLAlchemy backend name -> DataSourceType.
_BACKEND_TO_SOURCE_TYPE: dict[str, DataSourceType] = {
    "sqlite": DataSourceType.SQLITE,
    "postgresql": DataSourceType.POSTGRESQL,
    "mysql": DataSourceType.MYSQL,
    "mssql": DataSourceType.SQL_SERVER,
    "snowflake": DataSourceType.SNOWFLAKE,
    "bigquery": DataSourceType.BIGQUERY,
    "databricks": DataSourceType.DATABRICKS,
}


class BaseDataLoader(BaseComponent, IDataLoader, IDataReader, ABC):
    """Template-method base implementing the shared load pipeline.

    Subclasses provide the source-specific pieces:
        * :meth:`_read_dataframe` — read the raw frame;
        * :meth:`_build_source_info` — describe the source's provenance;
        * :meth:`supports` / :meth:`_validate_request` — declare/guard eligibility.
    """

    def __init__(self) -> None:
        super().__init__()
        self._inspector = DatasetInspector()
        self._validator = IngestionValidator()

    # -- IDataLoader -------------------------------------------------------- #
    def load(self, request: IngestionRequest) -> LoadedDataset:
        """Load ``request`` end-to-end into a :class:`LoadedDataset`."""
        self._validate_request(request)
        self._pre_load(request)
        frame = self._read_dataframe(request)
        source = self._build_source_info(request)
        dataset = self._assemble(request, frame, source)
        self.logger.info(
            "Loaded %r: %d rows x %d cols from %s",
            dataset.name,
            dataset.row_count,
            dataset.column_count,
            source.source_type.value,
        )
        return dataset

    # -- IDataReader (domain port) ----------------------------------------- #
    def read(self, location: str, **options: Any) -> "pd.DataFrame":
        """Read a source at ``location`` and return the *raw* frame only.

        Convenience adapter satisfying :class:`IDataReader`; prefer :meth:`load`
        for the full standardized object.
        """
        request = self._request_from_location(location, options)
        return self._read_dataframe(request)

    # -- Template hooks (overridable) -------------------------------------- #
    def _validate_request(self, request: IngestionRequest) -> None:
        """Validate that ``request`` carries the fields this loader needs."""

    def _pre_load(self, request: IngestionRequest) -> None:
        """Cheap checks before reading (e.g. file existence/size). No-op here."""

    # -- Abstract source-specific operations ------------------------------- #
    @abstractmethod
    def supports(self, request: IngestionRequest) -> bool: ...

    @abstractmethod
    def _read_dataframe(self, request: IngestionRequest) -> "pd.DataFrame": ...

    @abstractmethod
    def _build_source_info(self, request: IngestionRequest) -> SourceInfo: ...

    @abstractmethod
    def _request_from_location(self, location: str, options: dict[str, Any]) -> IngestionRequest:
        """Build an :class:`IngestionRequest` from a bare ``location`` string."""

    # -- Shared assembly ---------------------------------------------------- #
    def _assemble(
        self,
        request: IngestionRequest,
        frame: "pd.DataFrame",
        source: SourceInfo,
    ) -> LoadedDataset:
        """Validate, inspect and package a raw frame into a :class:`LoadedDataset`."""
        self._validator.validate_not_empty(frame)
        self._validator.validate_schema(frame)

        duplicates = self._inspector.find_duplicate_columns(frame)
        self._validator.handle_duplicate_columns(duplicates, request.on_duplicate_columns)
        self._validator.validate_target_column(frame, request.target_column)

        datetime_columns = self._inspector.detect_datetime_columns(
            frame, request.datetime_columns
        )
        schema: DatasetSchema = self._inspector.build_schema(frame, datetime_columns)
        frequency = self._inspector.infer_frequency(frame, datetime_columns)
        metadata = self._inspector.build_metadata(frame, duplicates)

        return LoadedDataset(
            dataframe=frame,
            metadata=metadata,
            schema=schema,
            source=source,
            datetime_columns=datetime_columns,
            inferred_frequency=frequency,
            target_column=request.target_column,
            name=request.resolved_name(),
        )


# --------------------------------------------------------------------------- #
# File loaders
# --------------------------------------------------------------------------- #
class FileDataLoader(BaseDataLoader, ABC):
    """Base for file-backed loaders (CSV, Excel, Parquet)."""

    source_type: DataSourceType = DataSourceType.FILE
    #: File formats this loader handles; override in subclasses.
    supported_formats: tuple[FileFormat, ...] = ()

    def supports(self, request: IngestionRequest) -> bool:
        """True when the request is a file whose format this loader handles."""
        if not request.is_file:
            return False
        fmt = self._detect_format(request.path)  # type: ignore[arg-type]
        return fmt in self.supported_formats

    def can_read(self, location: str) -> bool:
        """True when ``location``'s extension matches a supported format."""
        return self._detect_format(location) in self.supported_formats

    def _validate_request(self, request: IngestionRequest) -> None:
        if request.path is None:
            raise UnsupportedSourceError(
                f"{type(self).__name__} requires a file 'path'."
            )

    def _pre_load(self, request: IngestionRequest) -> None:
        path = self._validator.validate_file_exists(request.path)  # type: ignore[arg-type]
        self._validator.validate_file_size(path, request.max_file_size_mb)

    def _build_source_info(self, request: IngestionRequest) -> SourceInfo:
        path = Path(request.path).expanduser().resolve()  # type: ignore[arg-type]
        return SourceInfo(
            source_type=self.source_type,
            location=str(path),
            file_format=self._detect_format(path),
            file_size_bytes=path.stat().st_size if path.is_file() else None,
            encoding=self._resolve_encoding(request),
        )

    def _request_from_location(self, location: str, options: dict[str, Any]) -> IngestionRequest:
        return IngestionRequest(path=location, options=options)

    def _read_dataframe(self, request: IngestionRequest) -> "pd.DataFrame":
        import pandas as pd

        path = Path(request.path).expanduser()  # type: ignore[arg-type]
        try:
            return self._read_file(path, request)
        except ReaderError:
            raise
        except pd.errors.EmptyDataError as exc:
            from tsaistudio.data.ingestion.exceptions import EmptyDatasetError

            raise EmptyDatasetError(
                f"File contains no data: {path}.",
                path=str(path),
            ) from exc
        except Exception as exc:  # normalize any reader failure
            raise ReaderError(
                f"Failed reading {path} via {type(self).__name__}.",
                cause=exc,
                path=str(path),
            ) from exc

    # -- overridable helpers ------------------------------------------------ #
    def _resolve_encoding(self, request: IngestionRequest) -> str | None:
        """Encoding recorded in source info; only text formats override this."""
        return None

    @staticmethod
    def _detect_format(path: str | Path) -> FileFormat | None:
        from tsaistudio.common.constants import EXTENSION_TO_FILE_FORMAT

        return EXTENSION_TO_FILE_FORMAT.get(Path(path).suffix.lower())

    @abstractmethod
    def _read_file(self, path: Path, request: IngestionRequest) -> "pd.DataFrame":
        """Read ``path`` into a DataFrame using ``request.options``."""


# --------------------------------------------------------------------------- #
# SQL loaders
# --------------------------------------------------------------------------- #
class SqlDataLoader(BaseDataLoader, ABC):
    """Base for SQL-backed loaders (SQLite, generic SQLAlchemy)."""

    def supports(self, request: IngestionRequest) -> bool:
        """True when the request is a SQL source this loader accepts."""
        return request.is_sql and self._accepts_backend(self._backend_name(request))

    def can_read(self, location: str) -> bool:
        """True when ``location`` is a SQLAlchemy URL this loader accepts."""
        try:
            from sqlalchemy.engine import make_url

            backend = make_url(location).get_backend_name()
        except Exception:
            return False
        return self._accepts_backend(backend)

    def _validate_request(self, request: IngestionRequest) -> None:
        if not request.is_sql:
            raise UnsupportedSourceError(
                f"{type(self).__name__} requires a 'connection' or 'engine'."
            )
        if not request.query and not request.table:
            raise UnsupportedSourceError(
                "A SQL request requires either 'query' or 'table'."
            )

    def _read_dataframe(self, request: IngestionRequest) -> "pd.DataFrame":
        engine, created = self._get_engine(request)
        try:
            return self._read_sql(engine, request)
        except Exception as exc:
            raise ReaderError(
                f"Failed executing SQL read via {type(self).__name__}.",
                cause=exc,
            ) from exc
        finally:
            if created:  # only dispose engines we created
                engine.dispose()

    def _build_source_info(self, request: IngestionRequest) -> SourceInfo:
        backend = self._backend_name(request)
        if backend and backend not in _BACKEND_TO_SOURCE_TYPE:
            _logger.warning(
                "Unknown SQL backend %r; source_type will be recorded as SQLITE. "
                "Add it to _BACKEND_TO_SOURCE_TYPE in base_loader.py.",
                backend,
            )
        source_type = _BACKEND_TO_SOURCE_TYPE.get(backend, DataSourceType.SQLITE)
        return SourceInfo(
            source_type=source_type,
            location=self._safe_location(request),
            query=request.query,
            table=request.table,
        )

    def _request_from_location(self, location: str, options: dict[str, Any]) -> IngestionRequest:
        table = options.pop("table", None)
        query = options.pop("query", None)
        return IngestionRequest(connection=location, table=table, query=query, options=options)

    # -- engine / helpers --------------------------------------------------- #
    def _get_engine(self, request: IngestionRequest) -> tuple[Any, bool]:
        """Return ``(engine, created)`` — reusing a supplied engine when present."""
        if request.engine is not None:
            return request.engine, False
        from sqlalchemy import create_engine

        return create_engine(request.connection), True  # type: ignore[arg-type]

    @staticmethod
    def _backend_name(request: IngestionRequest) -> str:
        try:
            if request.engine is not None:
                return request.engine.url.get_backend_name()
            from sqlalchemy.engine import make_url

            return make_url(request.connection).get_backend_name()  # type: ignore[arg-type]
        except Exception:
            return ""

    @staticmethod
    def _safe_location(request: IngestionRequest) -> str:
        """A password-redacted URL string for provenance/logging."""
        try:
            if request.engine is not None:
                return request.engine.url.render_as_string(hide_password=True)
            from sqlalchemy.engine import make_url

            return make_url(request.connection).render_as_string(hide_password=True)  # type: ignore[arg-type]
        except Exception:
            return str(request.connection or request.engine)

    def _read_sql(self, engine: Any, request: IngestionRequest) -> "pd.DataFrame":
        """Execute the read against ``engine`` (query or whole table).

        Concrete and shared: identical across SQL backends. Override only for
        backend-specific behaviour.
        """
        import pandas as pd

        options = dict(request.options)
        if request.query:
            return pd.read_sql_query(request.query, engine, **options)
        return pd.read_sql_table(request.table, engine, **options)

    @abstractmethod
    def _accepts_backend(self, backend: str) -> bool:
        """Whether this loader handles the given SQLAlchemy backend name."""
