"""Value object representing a single evaluation metric result."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MetricResult:
    """An immutable (name, value) evaluation metric outcome.

    Attributes:
        name: Metric identifier (e.g. ``"rmse"``).
        value: Computed scalar value.
        greater_is_better: Whether larger values indicate better performance.
    """

    name: str
    value: float
    greater_is_better: bool = False
