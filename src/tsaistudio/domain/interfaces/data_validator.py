"""Port: validate a dataset and report issues."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.value_objects import ValidationIssue


class IDataValidator(ABC):
    """Validates a dataset, returning a list of :class:`ValidationIssue`."""

    @abstractmethod
    def validate(self, data: Any) -> list[ValidationIssue]:
        """Validate ``data`` and return any issues found (empty if clean)."""
        raise NotImplementedError
