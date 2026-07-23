"""Abstract interfaces (ports) — the contracts outer layers depend upon.

Following the Dependency Inversion Principle, high-level policy (application/ML)
depends on these abstractions, never on concrete infrastructure.
"""
from __future__ import annotations

from .data_reader import IDataReader
from .data_validator import IDataValidator
from .profiler import IProfiler
from .preprocessor import IPreprocessor
from .feature_engineer import IFeatureEngineer
from .transformation_engine import ITransformationEngine
from .model import IModel
from .tuner import IHyperparameterTuner
from .evaluator import IEvaluationMetric
from .explainer import IExplainer
from .visualizer import IVisualizer
from .report import IReportGenerator
from .exporter import IExporter
from .repository import IRepository
from .pipeline_stage import IPipelineStage

__all__ = [
    "IDataReader",
    "IDataValidator",
    "IProfiler",
    "IPreprocessor",
    "IFeatureEngineer",
    "ITransformationEngine",
    "IModel",
    "IHyperparameterTuner",
    "IEvaluationMetric",
    "IExplainer",
    "IVisualizer",
    "IReportGenerator",
    "IExporter",
    "IRepository",
    "IPipelineStage",
]
