"""Port: a report-generation plugin."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class IReportGenerator(ABC):
    """Assembles a report artifact from pipeline results."""

    @abstractmethod
    def generate(self, context: Any, output_path: Path) -> Path:
        """Write a report to ``output_path`` and return the path."""
        raise NotImplementedError
