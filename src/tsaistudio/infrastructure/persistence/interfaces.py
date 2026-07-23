"""Extended repository interface for the persistence layer.

:class:`IQueryRepository` extends the domain-level :class:`IRepository` with
database-specific capabilities: filtering, sorting, pagination, existence
checks, bulk insert, and field-level updates — all without leaking SQLAlchemy
into the domain.

Value objects :class:`Page` and :class:`SortOrder` carry query parameters and
paginated results without any ORM dependency.
"""
from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from tsaistudio.domain.interfaces import IRepository

T = TypeVar("T")


# --------------------------------------------------------------------------- #
# Value objects
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class SortOrder:
    """Describes a single sort column.

    Attributes:
        field: The attribute name on the ORM model (not the column name).
        descending: Sort descending when ``True`` (default ascending).
    """

    field: str
    descending: bool = False


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    """A single page of query results.

    Attributes:
        items: Records on this page.
        total: Total matching records (across all pages).
        page: Current 1-based page number.
        page_size: Records requested per page.
        total_pages: Derived ceiling of ``total / page_size``.
    """

    items: list[T]
    total: int
    page: int
    page_size: int

    @property
    def total_pages(self) -> int:
        """Return the number of pages required to read all results."""
        if self.page_size <= 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size

    @property
    def has_next(self) -> bool:
        """True when there is at least one more page."""
        return self.page < self.total_pages

    @property
    def has_previous(self) -> bool:
        """True when this is not the first page."""
        return self.page > 1


# --------------------------------------------------------------------------- #
# Extended repository interface
# --------------------------------------------------------------------------- #
class IQueryRepository(IRepository[T], Generic[T]):
    """Repository contract that adds query, bulk, and update capabilities.

    Implementations live in the infrastructure layer (SQLAlchemy-backed).
    Domain code depends only on this interface.
    """

    @abstractmethod
    def find(
        self,
        filters: dict[str, Any] | None = None,
        sort: list[SortOrder] | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Page[T]:
        """Return a filtered, sorted, paginated page of records.

        Args:
            filters: Equality filters ``{attribute: value}``. ``None`` means
                no filter (all records).
            sort: Ordered list of sort directives. ``None`` means no ordering.
            page: 1-based page number.
            page_size: Maximum records per page.

        Returns:
            A :class:`Page` with items and pagination metadata.
        """
        raise NotImplementedError

    @abstractmethod
    def count(self, filters: dict[str, Any] | None = None) -> int:
        """Return the number of records matching ``filters``.

        Args:
            filters: Equality filters; ``None`` counts all records.
        """
        raise NotImplementedError

    @abstractmethod
    def exists(self, entity_id: str) -> bool:
        """Return whether a record with ``entity_id`` exists."""
        raise NotImplementedError

    @abstractmethod
    def update(self, entity_id: str, **fields: Any) -> T | None:
        """Update specific fields on a record and return the updated record.

        Args:
            entity_id: The record's primary key.
            **fields: Attribute names and new values.

        Returns:
            The updated record, or ``None`` if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def bulk_add(self, entities: list[T]) -> list[T]:
        """Persist multiple records in one operation.

        Args:
            entities: Records to insert.

        Returns:
            The inserted records (with assigned IDs if applicable).

        Raises:
            BulkInsertError: If the batch fails.
        """
        raise NotImplementedError
