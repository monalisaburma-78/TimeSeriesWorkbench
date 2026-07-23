"""Port: a generic persistence repository (Repository pattern)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class IRepository(ABC, Generic[T]):
    """CRUD contract for persisting domain entities."""

    @abstractmethod
    def add(self, entity: T) -> T:
        """Persist a new entity and return it (with any assigned id)."""
        raise NotImplementedError

    @abstractmethod
    def get(self, entity_id: str) -> T | None:
        """Return the entity with ``entity_id`` or ``None``."""
        raise NotImplementedError

    @abstractmethod
    def list(self) -> list[T]:
        """Return all entities."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, entity_id: str) -> None:
        """Delete the entity with ``entity_id``."""
        raise NotImplementedError
