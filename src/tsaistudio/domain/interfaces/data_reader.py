"""Port: read tabular data from a source into an in-memory frame."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IDataReader(ABC):
    """Reads data from a single source type into a tabular structure.

    ``Any`` is used for tabular payloads (typically a ``pandas.DataFrame``) so the
    domain layer stays free of heavy third-party imports.
    """

    @abstractmethod
    def can_read(self, location: str) -> bool:
        """Return ``True`` if this reader can handle ``location``."""
        raise NotImplementedError

    @abstractmethod
    def read(self, location: str, **options: Any) -> Any:
        """Read the source at ``location`` and return a tabular frame."""
        raise NotImplementedError
