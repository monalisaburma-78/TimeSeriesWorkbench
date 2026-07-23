"""Supported machine-learning task types."""
from __future__ import annotations

from enum import Enum


class TaskType(str, Enum):
    """The four end-to-end time-series task families supported by the platform.

    The architecture is generic: adding a new task family should only require a
    new enum member plus model plugins that declare support for it.
    """

    FORECASTING = "forecasting"
    REGRESSION = "regression"
    CLASSIFICATION = "classification"
    ANOMALY_DETECTION = "anomaly_detection"
