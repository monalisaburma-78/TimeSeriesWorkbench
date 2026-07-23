"""Domain enumerations.

Centralized, importable enums used across every layer. Adding a member here is
the supported way to extend the platform's vocabulary; algorithms/behaviours are
supplied separately by plugins.
"""
from __future__ import annotations

from .task_type import TaskType
from .data_source_type import DataSourceType
from .database_type import DatabaseType
from .file_format import FileFormat
from .column_role import ColumnRole
from .pipeline_stage import PipelineStage
from .log_level import LogLevel
from .model_type import ModelType
from .forecast_type import ForecastType, ForecastStrategy
from .missing_value_strategy import MissingValueStrategy
from .outlier_strategy import OutlierDetectionMethod, OutlierTreatment

__all__ = [
    "TaskType",
    "DataSourceType",
    "DatabaseType",
    "FileFormat",
    "ColumnRole",
    "PipelineStage",
    "LogLevel",
    "ModelType",
    "ForecastType",
    "ForecastStrategy",
    "MissingValueStrategy",
    "OutlierDetectionMethod",
    "OutlierTreatment",
]
