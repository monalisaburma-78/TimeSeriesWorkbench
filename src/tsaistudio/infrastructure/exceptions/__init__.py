"""Centralized exception hierarchy.

Import exceptions from this package (never from the submodule directly)::

    from tsaistudio.infrastructure.exceptions import ModelError
"""
from __future__ import annotations

from .exceptions import (
    ApplicationError,
    ConfigurationError,
    DependencyInjectionError,
    RegistryError,
    DataError,
    DataIngestionError,
    ValidationError,
    ProfilingError,
    DatabaseError,
    RepositoryError,
    PreprocessingError,
    FeatureEngineeringError,
    DbtError,
    TransformationError,
    DbtExecutionError,
    ModelError,
    TrainingError,
    TuningError,
    EvaluationError,
    ExplainabilityError,
    VisualizationError,
    ReportGenerationError,
    ExportError,
    PluginError,
    PluginNotFoundError,
    # Backwards-compatible aliases
    TSAIStudioError,
    DataValidationError,
)

__all__ = [
    "ApplicationError",
    "ConfigurationError",
    "DependencyInjectionError",
    "RegistryError",
    "DataError",
    "DataIngestionError",
    "ValidationError",
    "ProfilingError",
    "DatabaseError",
    "RepositoryError",
    "PreprocessingError",
    "FeatureEngineeringError",
    "DbtError",
    "TransformationError",
    "DbtExecutionError",
    "ModelError",
    "TrainingError",
    "TuningError",
    "EvaluationError",
    "ExplainabilityError",
    "VisualizationError",
    "ReportGenerationError",
    "ExportError",
    "PluginError",
    "PluginNotFoundError",
    "TSAIStudioError",
    "DataValidationError",
]
