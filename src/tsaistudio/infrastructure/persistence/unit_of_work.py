"""Unit-of-Work — groups multiple repository operations into one transaction.

The UoW pattern ensures that a set of repository writes either all commit or
all roll back, preserving consistency across multiple tables.

This implementation delegates session lifetime to :class:`SessionManager` so
there is no duplicated transaction logic.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator, TYPE_CHECKING

from tsaistudio.infrastructure.logging import get_logger
from tsaistudio.infrastructure.persistence.models import (
    DatasetMetadataRecord,
    DatasetRecord,
    ExperimentRecord,
    FeatureSetRecord,
    ModelRegistryRecord,
    PredictionHistoryRecord,
    ProjectRecord,
    TransformationHistoryRecord,
)
from tsaistudio.infrastructure.persistence.repository import GenericRepository

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from tsaistudio.infrastructure.persistence.session import SessionManager

_logger = get_logger(__name__)


class UnitOfWork:
    """Transaction scope that exposes per-table repositories.

    Obtain a UoW via its context manager, perform any reads/writes through the
    exposed repositories, and the UoW commits on clean exit or rolls back on
    any exception.

    Args:
        session_manager: The :class:`SessionManager` that supplies sessions.

    Example::

        uow = UnitOfWork(session_manager)
        with uow.begin() as uow:
            project = uow.projects.add(ProjectRecord(name="my-project"))
            dataset = uow.datasets.add(DatasetRecord(name="sales", ...))
    """

    def __init__(self, session_manager: "SessionManager") -> None:
        self._session_manager = session_manager
        self._session: "Session | None" = None

    # -- Repository accessors ---------------------------------------------- #
    @property
    def projects(self) -> GenericRepository[ProjectRecord]:
        return GenericRepository(self._active_session(), ProjectRecord)

    @property
    def datasets(self) -> GenericRepository[DatasetRecord]:
        return GenericRepository(self._active_session(), DatasetRecord)

    @property
    def dataset_metadata(self) -> GenericRepository[DatasetMetadataRecord]:
        return GenericRepository(self._active_session(), DatasetMetadataRecord)

    @property
    def experiments(self) -> GenericRepository[ExperimentRecord]:
        return GenericRepository(self._active_session(), ExperimentRecord)

    @property
    def feature_sets(self) -> GenericRepository[FeatureSetRecord]:
        return GenericRepository(self._active_session(), FeatureSetRecord)

    @property
    def transformations(self) -> GenericRepository[TransformationHistoryRecord]:
        return GenericRepository(self._active_session(), TransformationHistoryRecord)

    @property
    def model_registry(self) -> GenericRepository[ModelRegistryRecord]:
        return GenericRepository(self._active_session(), ModelRegistryRecord)

    @property
    def predictions(self) -> GenericRepository[PredictionHistoryRecord]:
        return GenericRepository(self._active_session(), PredictionHistoryRecord)

    # -- Context manager --------------------------------------------------- #
    @contextmanager
    def begin(self) -> Generator["UnitOfWork", None, None]:
        """Open a transaction scope and yield this UoW instance.

        Commits all changes on success; rolls back on any exception.
        """
        with self._session_manager.session() as sess:
            self._session = sess
            try:
                yield self
            finally:
                self._session = None

    # -- Private ------------------------------------------------------------ #
    def _active_session(self) -> "Session":
        if self._session is None:
            raise RuntimeError(
                "No active session. Use 'with uow.begin():' before accessing repositories."
            )
        return self._session
