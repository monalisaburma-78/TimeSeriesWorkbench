"""Value objects for the data-ingestion module.

Defines the standardized return object (:class:`LoadedDataset`) and its parts, as
well as the uniform :class:`IngestionRequest` that every loader consumes. These
carry the pandas payload and stay inside the data layer, keeping the pure-metadata
domain entity (:class:`tsaistudio.domain.entities.Dataset`) free of pandas.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tsaistudio.domain.enums import DataSourceType, FileFormat

if TYPE_CHECKING:  # imported lazily/at type-check time only
    import pandas as pd

    from tsaistudio.domain.entities import Dataset


class InferredDataType(str, Enum):
    """Logical column type inferred from a pandas dtype (automatic detection)."""

    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    CATEGORICAL = "categorical"
    STRING = "string"
    OTHER = "other"


# --------------------------------------------------------------------------- #
# Request
# --------------------------------------------------------------------------- #
@dataclass(slots=True)
class IngestionRequest:
    """A uniform description of *what* to load and *how*.

    Exactly one source must be provided: either ``path`` (file sources) or
    ``connection``/``engine`` together with ``query`` or ``table`` (SQL sources).

    Attributes:
        path: Path to a CSV/Excel/Parquet file.
        connection: SQLAlchemy database URL (e.g. ``sqlite:///data.db``).
        engine: A pre-built SQLAlchemy ``Engine`` (alternative to ``connection``).
        query: Raw SQL query to execute (SQL sources).
        table: Table name to read wholesale (SQL sources; alternative to ``query``).
        source_type: Optional explicit source type; inferred when omitted.
        options: Extra keyword options forwarded to the underlying pandas reader.
        name: Human-friendly dataset name; derived from the source when omitted.
        datetime_columns: Optional hints; auto-detection runs when omitted.
        target_column: Optional target column whose presence is validated.
        max_file_size_mb: Optional file-size ceiling (file sources).
        on_duplicate_columns: Policy for duplicate column names —
            ``"warn"`` (default), ``"error"`` or ``"ignore"``.
    """

    path: str | Path | None = None
    connection: str | None = None
    engine: Any | None = None
    query: str | None = None
    table: str | None = None
    source_type: DataSourceType | None = None
    options: dict[str, Any] = field(default_factory=dict)
    name: str | None = None
    datetime_columns: list[str] | None = None
    target_column: str | None = None
    max_file_size_mb: float | None = None
    on_duplicate_columns: str = "warn"

    @property
    def is_file(self) -> bool:
        """Whether this request targets a file source."""
        return self.path is not None

    @property
    def is_sql(self) -> bool:
        """Whether this request targets a SQL source."""
        return self.connection is not None or self.engine is not None

    def resolved_name(self) -> str:
        """Return an explicit ``name`` or derive one from the source."""
        if self.name:
            return self.name
        if self.path is not None:
            return Path(self.path).stem
        if self.table:
            return self.table
        return "dataset"


# --------------------------------------------------------------------------- #
# Source / schema / metadata
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class SourceInfo:
    """Provenance of a loaded dataset."""

    source_type: DataSourceType
    location: str
    file_format: FileFormat | None = None
    file_size_bytes: int | None = None
    encoding: str | None = None
    query: str | None = None
    table: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ColumnSchema:
    """Schema of a single column."""

    name: str
    pandas_dtype: str
    inferred_type: InferredDataType
    nullable: bool
    null_count: int
    is_datetime: bool = False


@dataclass(frozen=True, slots=True)
class DatasetSchema:
    """The ordered collection of column schemas for a dataset."""

    columns: tuple[ColumnSchema, ...]

    @property
    def column_names(self) -> list[str]:
        """Ordered list of column names."""
        return [c.name for c in self.columns]

    @property
    def dtypes(self) -> dict[str, str]:
        """Mapping of column name -> pandas dtype string."""
        return {c.name: c.pandas_dtype for c in self.columns}

    def get(self, name: str) -> ColumnSchema | None:
        """Return the :class:`ColumnSchema` for ``name`` (or ``None``)."""
        return next((c for c in self.columns if c.name == name), None)


@dataclass(frozen=True, slots=True)
class DatasetMetadata:
    """Descriptive metadata computed from the loaded frame."""

    row_count: int
    column_count: int
    memory_usage_bytes: int
    total_null_count: int
    dtype_counts: dict[str, int]
    duplicate_columns: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    extra: dict[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Standardized return object
# --------------------------------------------------------------------------- #
@dataclass(slots=True)
class LoadedDataset:
    """The standardized object every loader returns.

    Bundles the pandas frame with everything downstream stages need without
    re-reading the source.
    """

    dataframe: "pd.DataFrame"
    metadata: DatasetMetadata
    schema: DatasetSchema
    source: SourceInfo
    datetime_columns: tuple[str, ...] = ()
    inferred_frequency: str | None = None
    target_column: str | None = None
    name: str = "dataset"

    @property
    def row_count(self) -> int:
        """Number of rows."""
        return self.metadata.row_count

    @property
    def column_count(self) -> int:
        """Number of columns."""
        return self.metadata.column_count

    def to_domain_dataset(self) -> "Dataset":
        """Project this into the pure-metadata domain :class:`Dataset` entity.

        Bridges the data layer back to the domain without leaking pandas.
        """
        from tsaistudio.domain.entities import Dataset

        return Dataset(
            name=self.name,
            source_type=self.source.source_type,
            location=self.source.location,
            created_at=self.metadata.created_at,
            metadata={
                "row_count": self.metadata.row_count,
                "column_count": self.metadata.column_count,
                "datetime_columns": list(self.datetime_columns),
                "inferred_frequency": self.inferred_frequency,
                "file_format": self.source.file_format.value if self.source.file_format else None,
            },
        )
