"""Ordered stages of the unified data + ML pipeline."""
from __future__ import annotations

from enum import Enum


class PipelineStage(str, Enum):
    """Stages of the single unified pipeline (see docs/architecture)."""

    INGESTION = "ingestion"
    VALIDATION = "validation"
    PROFILING = "profiling"
    EDA = "eda"
    DBT_TRANSFORMATION = "dbt_transformation"
    PREPROCESSING = "preprocessing"
    FEATURE_ENGINEERING = "feature_engineering"
    MODELING = "modeling"
    TUNING = "tuning"
    EVALUATION = "evaluation"
    EXPLAINABILITY = "explainability"
    REPORTING = "reporting"
    EXPORT = "export"
