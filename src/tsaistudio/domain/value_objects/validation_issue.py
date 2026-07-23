"""Value object representing a single data-validation issue."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    """Severity levels for validation issues."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """An immutable description of one validation finding.

    Attributes:
        rule: Identifier of the rule that produced the issue.
        message: Human-readable description.
        severity: :class:`Severity` level.
        column: Optional column the issue relates to.
    """

    rule: str
    message: str
    severity: Severity = Severity.WARNING
    column: str | None = None
