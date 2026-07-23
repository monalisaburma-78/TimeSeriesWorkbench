"""SQLite (and future SQL) Data Layer.

The public API of this package. Import from here, never from submodules::

    from tsaistudio.infrastructure.persistence import (
        DatabaseManager,
        SessionManager,
        UnitOfWork,
        GenericRepository,
        Page,
        SortOrder,
    )
"""
from __future__ import annotations

from .database import DatabaseManager
from .exceptions import (
    BulkInsertError,
    ConstraintViolationError,
    DatabaseConnectionError,
    InvalidDatabaseStateError,
    RecordNotFoundError,
    TransactionError,
)
from .interfaces import IQueryRepository, Page, SortOrder
from .models import (
    ALL_MODELS,
    Base,
    DatasetMetadataRecord,
    DatasetRecord,
    ExperimentRecord,
    FeatureSetRecord,
    ModelRegistryRecord,
    PredictionHistoryRecord,
    ProjectRecord,
    TransformationHistoryRecord,
)
from .repository import GenericRepository
from .session import SessionManager
from .unit_of_work import UnitOfWork

__all__ = [
    # Lifecycle
    "DatabaseManager",
    "SessionManager",
    "UnitOfWork",
    # Repository
    "GenericRepository",
    "IQueryRepository",
    # Query value objects
    "Page",
    "SortOrder",
    # Models
    "Base",
    "ALL_MODELS",
    "ProjectRecord",
    "DatasetRecord",
    "DatasetMetadataRecord",
    "ExperimentRecord",
    "FeatureSetRecord",
    "TransformationHistoryRecord",
    "ModelRegistryRecord",
    "PredictionHistoryRecord",
    # Exceptions
    "DatabaseConnectionError",
    "ConstraintViolationError",
    "TransactionError",
    "RecordNotFoundError",
    "InvalidDatabaseStateError",
    "BulkInsertError",
]
