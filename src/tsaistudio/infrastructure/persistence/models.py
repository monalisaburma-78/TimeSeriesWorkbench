"""SQLAlchemy 2.0 ORM models (the application's local warehouse schema).

All tables are prefixed ``tsai_`` to avoid collisions with user datasets in
the same SQLite file and to make dbt model targeting unambiguous.

Design notes:
- Primary keys are UUID strings generated application-side (portable across
  all supported backends without dialect-specific sequences).
- JSON columns use SQLAlchemy's ``JSON`` type: stored as TEXT in SQLite,
  native JSONB in PostgreSQL — no code change when switching backends.
- ``created_at`` / ``updated_at`` are UTC timestamps managed application-side;
  :class:`~tsaistudio.infrastructure.persistence.repository.GenericRepository`
  sets ``updated_at`` on every write.
- Relationships use ``back_populates`` and lazy loading; apply eager loading
  per-query in repositories when needed.
- No business logic lives here — models are pure schema definitions.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


# --------------------------------------------------------------------------- #
# Shared declarative base
# --------------------------------------------------------------------------- #
class Base(DeclarativeBase):
    """Shared declarative base for all application ORM models."""


# --------------------------------------------------------------------------- #
# Project
# --------------------------------------------------------------------------- #
class ProjectRecord(Base):
    """Top-level workspace container that groups experiments and datasets."""

    __tablename__ = "tsai_projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    settings: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    experiments: Mapped[list["ExperimentRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ProjectRecord id={self.id!r} name={self.name!r}>"


# --------------------------------------------------------------------------- #
# Dataset
# --------------------------------------------------------------------------- #
class DatasetRecord(Base):
    """Persisted metadata for an ingested dataset.

    The actual data lives at ``location`` (a file path, table name, or URI);
    this record holds only the metadata so the domain layer stays pandas-free.
    """

    __tablename__ = "tsai_datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    location: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    extra: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    dataset_metadata: Mapped[Optional["DatasetMetadataRecord"]] = relationship(
        back_populates="dataset",
        uselist=False,
        cascade="all, delete-orphan",
    )
    feature_sets: Mapped[list["FeatureSetRecord"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    transformations: Mapped[list["TransformationHistoryRecord"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    predictions: Mapped[list["PredictionHistoryRecord"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DatasetRecord id={self.id!r} name={self.name!r}>"


# --------------------------------------------------------------------------- #
# DatasetMetadata
# --------------------------------------------------------------------------- #
class DatasetMetadataRecord(Base):
    """Statistics computed during ingestion — one-to-one with :class:`DatasetRecord`."""

    __tablename__ = "tsai_dataset_metadata"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    dataset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_datasets.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    memory_usage_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_null_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dtype_counts: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    duplicate_columns: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    datetime_columns: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    inferred_frequency: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    column_schema: Mapped[Optional[Any]] = mapped_column(
        JSON,
        nullable=True,
        comment="List of ColumnSchema dicts serialised from the ingestion module.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    dataset: Mapped["DatasetRecord"] = relationship(back_populates="dataset_metadata")

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<DatasetMetadataRecord id={self.id!r} "
            f"rows={self.row_count} cols={self.column_count}>"
        )


# --------------------------------------------------------------------------- #
# Experiment
# --------------------------------------------------------------------------- #
class ExperimentRecord(Base):
    """ML experiment run inside a project (schema only — tracking comes later).

    TODO: implement experiment tracking when the ML module is built.
    """

    __tablename__ = "tsai_experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending", index=True
    )
    config: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    project: Mapped["ProjectRecord"] = relationship(back_populates="experiments")
    model_registrations: Mapped[list["ModelRegistryRecord"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )
    predictions: Mapped[list["PredictionHistoryRecord"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ExperimentRecord id={self.id!r} name={self.name!r} "
            f"status={self.status!r}>"
        )


# --------------------------------------------------------------------------- #
# FeatureSet
# --------------------------------------------------------------------------- #
class FeatureSetRecord(Base):
    """Named selection + configuration of features derived from a dataset.

    TODO: populate when the feature-engineering module is built.
    """

    __tablename__ = "tsai_feature_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    dataset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    features: Mapped[Optional[Any]] = mapped_column(
        JSON, nullable=True, comment="List of selected feature column names."
    )
    feature_config: Mapped[Optional[Any]] = mapped_column(
        JSON, nullable=True, comment="Feature-engineering configuration dict."
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    dataset: Mapped["DatasetRecord"] = relationship(back_populates="feature_sets")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<FeatureSetRecord id={self.id!r} name={self.name!r}>"


# --------------------------------------------------------------------------- #
# TransformationHistory
# --------------------------------------------------------------------------- #
class TransformationHistoryRecord(Base):
    """Audit record for a dbt / SQL transformation applied to a dataset.

    TODO: linked to the dbt-layer module once the TransformationPipeline lands.
    """

    __tablename__ = "tsai_transformation_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    dataset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage: Mapped[str] = mapped_column(String(50), nullable=False)
    dbt_model_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sql_query: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    dataset: Mapped["DatasetRecord"] = relationship(back_populates="transformations")

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<TransformationHistoryRecord id={self.id!r} "
            f"stage={self.stage!r} status={self.status!r}>"
        )


# --------------------------------------------------------------------------- #
# ModelRegistry
# --------------------------------------------------------------------------- #
class ModelRegistryRecord(Base):
    """Persisted record of a trained model artifact.

    TODO: populate when the ML module is built.
    """

    __tablename__ = "tsai_model_registry"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    experiment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_type: Mapped[str] = mapped_column(String(50), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    artifact_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hyperparameters: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    metrics: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    is_production: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    experiment: Mapped["ExperimentRecord"] = relationship(back_populates="model_registrations")
    predictions: Mapped[list["PredictionHistoryRecord"]] = relationship(
        back_populates="model_registry_entry", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ModelRegistryRecord id={self.id!r} name={self.name!r} "
            f"task={self.task_type!r}>"
        )


# --------------------------------------------------------------------------- #
# PredictionHistory
# --------------------------------------------------------------------------- #
class PredictionHistoryRecord(Base):
    """Audit record for a prediction batch produced by a registered model.

    TODO: populate when the ML evaluation module is built.
    """

    __tablename__ = "tsai_prediction_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    experiment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tsai_model_registry.id", ondelete="CASCADE"),
        nullable=False,
    )
    predictions_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrics: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    experiment: Mapped["ExperimentRecord"] = relationship(back_populates="predictions")
    dataset: Mapped["DatasetRecord"] = relationship(back_populates="predictions")
    model_registry_entry: Mapped["ModelRegistryRecord"] = relationship(
        back_populates="predictions"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<PredictionHistoryRecord id={self.id!r} model_id={self.model_id!r}>"
        )


# --------------------------------------------------------------------------- #
# Convenience reference for migrations / schema introspection
# --------------------------------------------------------------------------- #
ALL_MODELS: tuple[type[Base], ...] = (
    ProjectRecord,
    DatasetRecord,
    DatasetMetadataRecord,
    ExperimentRecord,
    FeatureSetRecord,
    TransformationHistoryRecord,
    ModelRegistryRecord,
    PredictionHistoryRecord,
)
