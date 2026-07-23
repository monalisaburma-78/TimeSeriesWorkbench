"""Dataset-specific repository.

Maps between :class:`~tsaistudio.domain.entities.Dataset` (the pure-metadata
domain entity) and :class:`~tsaistudio.infrastructure.persistence.models.DatasetRecord`
(the SQLAlchemy ORM record), providing a clean, domain-facing API to the rest
of the application.

Also handles :class:`DatasetMetadataRecord` — the one-to-one detail row that
stores ingestion statistics. When a :class:`~tsaistudio.data.ingestion.LoadedDataset`
is supplied to :meth:`DatasetRepository.store_from_loaded_dataset`, both the
``DatasetRecord`` and its ``DatasetMetadataRecord`` are written atomically in
the caller's session.

No business logic lives here. The repository's only job is to translate
between the domain and the persistence layer.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from tsaistudio.domain.entities import Dataset
from tsaistudio.domain.enums import DataSourceType
from tsaistudio.infrastructure.logging import get_logger
from tsaistudio.infrastructure.persistence.exceptions import RecordNotFoundError
from tsaistudio.infrastructure.persistence.interfaces import SortOrder
from tsaistudio.infrastructure.persistence.models import (
    DatasetMetadataRecord,
    DatasetRecord,
)
from tsaistudio.infrastructure.persistence.repository import GenericRepository

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from tsaistudio.data.ingestion.models import LoadedDataset

_logger = get_logger(__name__)


class DatasetRepository:
    """High-level, domain-facing repository for datasets.

    Wraps a :class:`GenericRepository` for each relevant table and translates
    between ORM records and domain entities.

    Args:
        session: The active SQLAlchemy session (provided by the caller's UoW or
            session context manager).

    Example::

        with session_manager.session() as sess:
            repo = DatasetRepository(sess)
            dataset = repo.store(Dataset(name="sales",
                                         source_type=DataSourceType.FILE,
                                         location="uploads/sales.csv"))
            loaded = repo.get(dataset.id)
    """

    def __init__(self, session: "Session") -> None:
        self._session = session
        self._datasets = GenericRepository(session, DatasetRecord)
        self._metadata = GenericRepository(session, DatasetMetadataRecord)

    # -- Write operations --------------------------------------------------- #
    def store(self, dataset: Dataset) -> Dataset:
        """Persist a domain :class:`Dataset` and return it with an assigned id.

        Args:
            dataset: Domain entity to persist. ``id`` is assigned if absent.

        Returns:
            The persisted entity (with ``id`` and ``created_at`` populated).
        """
        record = self._to_record(dataset)
        saved = self._datasets.add(record)
        result = self._to_domain(saved)
        _logger.info("Stored dataset %r (id=%s).", result.name, result.id)
        return result

    def store_from_loaded_dataset(self, loaded_ds: "LoadedDataset") -> Dataset:
        """Persist a :class:`~tsaistudio.data.ingestion.LoadedDataset` and its metadata.

        Writes both the :class:`DatasetRecord` and the corresponding
        :class:`DatasetMetadataRecord` in the same session. The caller's
        context manager (or UoW) commits both atomically.

        Args:
            loaded_ds: The ingestion-module return object.

        Returns:
            The stored domain :class:`Dataset`.
        """
        domain_dataset = loaded_ds.to_domain_dataset()
        dataset_record = self._to_record(domain_dataset)
        saved_record = self._datasets.add(dataset_record)

        meta_record = self._ingestion_metadata_to_record(loaded_ds, saved_record.id)
        self._metadata.add(meta_record)

        result = self._to_domain(saved_record)
        _logger.info(
            "Stored dataset %r with metadata (id=%s, rows=%d).",
            result.name,
            result.id,
            loaded_ds.row_count,
        )
        return result

    def update(self, dataset_id: str, **fields: Any) -> Dataset:
        """Update writable fields on a dataset record.

        Args:
            dataset_id: The record to update.
            **fields: Attribute names and new values.

        Returns:
            The updated domain entity.

        Raises:
            RecordNotFoundError: If no dataset with that id exists.
        """
        record = self._datasets.update(dataset_id, **fields)
        if record is None:
            raise RecordNotFoundError(
                f"Dataset id={dataset_id!r} not found.",
                entity_id=dataset_id,
            )
        return self._to_domain(record)

    def soft_delete(self, dataset_id: str) -> None:
        """Mark a dataset as inactive (does NOT hard-delete it).

        Raises:
            RecordNotFoundError: If no dataset with that id exists.
        """
        record = self._datasets.update(dataset_id, is_active=False)
        if record is None:
            raise RecordNotFoundError(
                f"Dataset id={dataset_id!r} not found.",
                entity_id=dataset_id,
            )
        _logger.info("Soft-deleted dataset id=%s.", dataset_id)

    def hard_delete(self, dataset_id: str) -> None:
        """Permanently remove a dataset and its metadata (cascades in DB).

        Raises:
            RecordNotFoundError: If no dataset with that id exists.
        """
        self._datasets.delete(dataset_id)
        _logger.info("Hard-deleted dataset id=%s.", dataset_id)

    # -- Read operations ---------------------------------------------------- #
    def get(self, dataset_id: str) -> Dataset | None:
        """Return the domain entity for ``dataset_id``, or ``None``."""
        record = self._datasets.get(dataset_id)
        return self._to_domain(record) if record is not None else None

    def get_record(self, dataset_id: str) -> DatasetRecord | None:
        """Return the raw ORM record (useful for joining with metadata)."""
        return self._datasets.get(dataset_id)

    def get_metadata_record(self, dataset_id: str) -> DatasetMetadataRecord | None:
        """Return the metadata record for ``dataset_id``, or ``None``."""
        results = self._metadata.find(
            filters={"dataset_id": dataset_id}, page=1, page_size=1
        )
        return results.items[0] if results.items else None

    def list_datasets(self, *, active_only: bool = True) -> list[Dataset]:
        """Return all datasets, optionally filtered to active ones.

        Args:
            active_only: When ``True`` (default) only active datasets are returned.

        Returns:
            List of domain :class:`Dataset` entities, most recently created first.
        """
        filters = {"is_active": True} if active_only else None
        page = self._datasets.find(
            filters=filters,
            sort=[SortOrder(field="created_at", descending=True)],
            page=1,
            page_size=10_000,
        )
        return [self._to_domain(r) for r in page.items]

    def count(self, *, active_only: bool = True) -> int:
        """Return the number of datasets."""
        filters = {"is_active": True} if active_only else None
        return self._datasets.count(filters=filters)

    def exists(self, dataset_id: str) -> bool:
        """Return whether a dataset with ``dataset_id`` exists."""
        return self._datasets.exists(dataset_id)

    # -- Mapping helpers ---------------------------------------------------- #
    @staticmethod
    def _to_record(dataset: Dataset) -> DatasetRecord:
        """Convert a domain :class:`Dataset` to a :class:`DatasetRecord`."""
        return DatasetRecord(
            id=dataset.id or None,
            name=dataset.name,
            source_type=dataset.source_type.value,
            location=dataset.location,
            created_at=dataset.created_at,
            updated_at=datetime.now(timezone.utc),
            extra=dataset.metadata or None,
        )

    @staticmethod
    def _to_domain(record: DatasetRecord) -> Dataset:
        """Convert a :class:`DatasetRecord` to a domain :class:`Dataset`."""
        try:
            source_type = DataSourceType(record.source_type)
        except ValueError:
            source_type = DataSourceType.FILE
        return Dataset(
            id=record.id,
            name=record.name,
            source_type=source_type,
            location=record.location,
            created_at=record.created_at,
            metadata=record.extra or {},
        )

    @staticmethod
    def _ingestion_metadata_to_record(
        loaded_ds: "LoadedDataset",
        dataset_id: str,
    ) -> DatasetMetadataRecord:
        """Build a :class:`DatasetMetadataRecord` from a :class:`LoadedDataset`."""
        meta = loaded_ds.metadata
        schema = loaded_ds.schema

        column_schema_list = [
            {
                "name": col.name,
                "pandas_dtype": col.pandas_dtype,
                "inferred_type": col.inferred_type.value,
                "nullable": col.nullable,
                "null_count": col.null_count,
                "is_datetime": col.is_datetime,
            }
            for col in schema.columns
        ]

        return DatasetMetadataRecord(
            dataset_id=dataset_id,
            row_count=meta.row_count,
            column_count=meta.column_count,
            memory_usage_bytes=meta.memory_usage_bytes,
            total_null_count=meta.total_null_count,
            dtype_counts=dict(meta.dtype_counts) if meta.dtype_counts else {},
            duplicate_columns=list(meta.duplicate_columns),
            datetime_columns=list(loaded_ds.datetime_columns),
            inferred_frequency=loaded_ds.inferred_frequency,
            column_schema=column_schema_list,
        )
