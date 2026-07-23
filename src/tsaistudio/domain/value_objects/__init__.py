"""Immutable domain value objects."""
from __future__ import annotations

from .metric_result import MetricResult
from .validation_issue import ValidationIssue, Severity

__all__ = ["MetricResult", "ValidationIssue", "Severity"]
