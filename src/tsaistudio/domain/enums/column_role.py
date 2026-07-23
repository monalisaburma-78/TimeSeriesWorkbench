"""Semantic role a column plays in a time-series dataset."""
from __future__ import annotations

from enum import Enum


class ColumnRole(str, Enum):
    """Roles assigned during profiling / schema definition."""

    TIMESTAMP = "timestamp"
    TARGET = "target"
    FEATURE = "feature"
    GROUP_ID = "group_id"   # series identifier for panel/grouped time series
    EXOGENOUS = "exogenous"
    IGNORE = "ignore"
