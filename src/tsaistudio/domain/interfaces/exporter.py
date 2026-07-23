"""Port: an exporter plugin (models, datasets, forecasts, reports)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class IExporter(ABC):
    """Serializes an artifact to a destination."""

    @abstractmethod
    def export(self, artifact: Any, destination: Path, **options: Any) -> Path:
        """Export ``artifact`` to ``destination`` and return the final path."""
        raise NotImplementedError
