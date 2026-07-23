"""Port: profile a dataset (column stats, dtypes, missingness, etc.)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IProfiler(ABC):
    """Computes a structured profile for a dataset."""

    @abstractmethod
    def profile(self, data: Any) -> dict[str, Any]:
        """Return a structured profile mapping for ``data``."""
        raise NotImplementedError
