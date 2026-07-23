"""Generic SQLAlchemy repository implementing :class:`IQueryRepository`.

:class:`GenericRepository` is the one concrete implementation shared by every
table; specialised repositories (e.g. :class:`DatasetRepository`) use it as an
internal delegate rather than inheriting from it, so they can expose a
domain-entity API while delegating persistence to this class.

Design:
- Stateless between method calls (state lives in the injected ``Session``).
- All writes go through ``session.flush()`` so callers in the same transaction
  see consistent data before ``commit``.
- Equality-based filtering only for now; expression-based filtering can be
  layered on without changing the interface.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from tsaistudio.infrastructure.logging import get_logger
from tsaistudio.infrastructure.persistence.exceptions import (
    BulkInsertError,
    RecordNotFoundError,
    RepositoryError,
)
from tsaistudio.infrastructure.persistence.interfaces import IQueryRepository, Page, SortOrder
from tsaistudio.infrastructure.persistence.models import Base

TModel = TypeVar("TModel", bound=Base)

_logger = get_logger(__name__)


class GenericRepository(IQueryRepository[TModel], Generic[TModel]):
    """CRUD + query repository for a single SQLAlchemy ORM model.

    Args:
        session: The active SQLAlchemy session (injected per request/unit-of-work).
        model_cls: The ORM model class this repository manages.

    Example::

        with session_manager.session() as sess:
            repo = GenericRepository(sess, DatasetRecord)
            record = repo.add(DatasetRecord(name="sales", ...))
            page = repo.find(filters={"is_active": True}, page=1, page_size=20)
    """

    def __init__(self, session: Session, model_cls: type[TModel]) -> None:
        self._session = session
        self._model_cls = model_cls

    # -- IRepository -------------------------------------------------------- #
    def add(self, entity: TModel) -> TModel:
        """Persist a new record and return it (with DB-assigned values populated).

        Assigns a UUID ``id`` when the record has no ``id`` set.
        """
        if hasattr(entity, "id") and not entity.id:
            entity.id = str(uuid.uuid4())  # type: ignore[assignment]
        self._session.add(entity)
        self._session.flush()
        self._session.refresh(entity)
        _logger.debug("Added %s id=%r", self._model_cls.__name__, getattr(entity, "id", "?"))
        return entity

    def get(self, entity_id: str) -> TModel | None:
        """Return the record with ``entity_id`` or ``None``."""
        return self._session.get(self._model_cls, entity_id)

    def list(self) -> list[TModel]:
        """Return all records (no filtering, no ordering)."""
        stmt = select(self._model_cls)
        return list(self._session.execute(stmt).scalars().all())

    def delete(self, entity_id: str) -> None:
        """Delete the record with ``entity_id``.

        Raises:
            RecordNotFoundError: If no record exists with that id.
        """
        record = self._session.get(self._model_cls, entity_id)
        if record is None:
            raise RecordNotFoundError(
                f"{self._model_cls.__name__} with id={entity_id!r} not found.",
                entity_id=entity_id,
                model=self._model_cls.__name__,
            )
        self._session.delete(record)
        self._session.flush()
        _logger.debug("Deleted %s id=%r", self._model_cls.__name__, entity_id)

    # -- IQueryRepository --------------------------------------------------- #
    def find(
        self,
        filters: dict[str, Any] | None = None,
        sort: list[SortOrder] | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Page[TModel]:
        """Return a filtered, sorted, paginated page of records."""
        base_stmt = select(self._model_cls)

        # Equality filters
        for attr, value in (filters or {}).items():
            col = getattr(self._model_cls, attr, None)
            if col is not None:
                base_stmt = base_stmt.where(col == value)

        # Total count (before pagination)
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total: int = self._session.execute(count_stmt).scalar_one()

        # Sorting
        for s in (sort or []):
            col = getattr(self._model_cls, s.field, None)
            if col is not None:
                base_stmt = base_stmt.order_by(col.desc() if s.descending else col.asc())

        # Pagination
        page = max(1, page)
        page_size = max(1, page_size)
        offset = (page - 1) * page_size
        paged_stmt = base_stmt.offset(offset).limit(page_size)

        items = list(self._session.execute(paged_stmt).scalars().all())
        return Page(items=items, total=total, page=page, page_size=page_size)

    def count(self, filters: dict[str, Any] | None = None) -> int:
        """Return the count of records matching equality ``filters``."""
        stmt = select(func.count()).select_from(self._model_cls)
        for attr, value in (filters or {}).items():
            col = getattr(self._model_cls, attr, None)
            if col is not None:
                stmt = stmt.where(col == value)
        return self._session.execute(stmt).scalar_one()

    def exists(self, entity_id: str) -> bool:
        """Return whether a record with ``entity_id`` exists."""
        return self._session.get(self._model_cls, entity_id) is not None

    def update(self, entity_id: str, **fields: Any) -> TModel | None:
        """Update specific fields on a record; set ``updated_at`` automatically.

        Args:
            entity_id: Primary key of the record to update.
            **fields: Attribute names and new values.

        Returns:
            The updated record, or ``None`` when not found.
        """
        record = self._session.get(self._model_cls, entity_id)
        if record is None:
            return None
        for attr, value in fields.items():
            if not hasattr(record, attr):
                raise AttributeError(
                    f"{self._model_cls.__name__} has no attribute {attr!r}."
                )
            setattr(record, attr, value)
        if hasattr(record, "updated_at"):
            record.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        self._session.flush()
        self._session.refresh(record)
        _logger.debug("Updated %s id=%r", self._model_cls.__name__, entity_id)
        return record

    def bulk_add(self, entities: list[TModel]) -> list[TModel]:
        """Insert multiple records in a single database round-trip.

        Assigns UUIDs to records that have no ``id``.

        Raises:
            BulkInsertError: If the bulk insert fails.
        """
        for entity in entities:
            if hasattr(entity, "id") and not entity.id:
                entity.id = str(uuid.uuid4())  # type: ignore[assignment]
        try:
            self._session.add_all(entities)
            self._session.flush()
            for entity in entities:
                self._session.refresh(entity)
        except SQLAlchemyError as exc:
            raise BulkInsertError(
                f"Bulk insert of {len(entities)} {self._model_cls.__name__} records failed.",
                cause=exc,
                count=len(entities),
            ) from exc
        _logger.debug(
            "Bulk-added %d %s records.", len(entities), self._model_cls.__name__
        )
        return entities
