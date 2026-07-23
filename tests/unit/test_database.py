"""Tests for the SQLite Data Layer.

Uses in-memory SQLite exclusively so tests are fast, isolated, and leave no
files on disk. Each test function gets a fresh database via the ``db`` and
``sm`` fixtures.

Sections:
    - Fixtures
    - DatabaseManager (lifecycle, health check)
    - Schema (all 8 tables present, FK constraints, PRAGMA)
    - GenericRepository — CRUD
    - GenericRepository — query (find, count, sort, paginate)
    - GenericRepository — bulk insert
    - GenericRepository — update
    - GenericRepository — delete + error
    - UnitOfWork (commit, rollback)
    - SessionManager (constraint violation, rollback on exception)
    - DatasetRepository (happy path)
    - DatasetRepository (store_from_loaded_dataset)
    - DatasetRepository (soft-delete, hard-delete, list, count)
    - DatasetRepository (error conditions)
    - Bootstrap integration
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from tsaistudio.infrastructure.persistence import (
    ALL_MODELS,
    Base,
    ConstraintViolationError,
    DatabaseConnectionError,
    DatabaseManager,
    DatasetMetadataRecord,
    DatasetRecord,
    ExperimentRecord,
    FeatureSetRecord,
    GenericRepository,
    ModelRegistryRecord,
    Page,
    PredictionHistoryRecord,
    ProjectRecord,
    RecordNotFoundError,
    SessionManager,
    SortOrder,
    TransformationHistoryRecord,
    UnitOfWork,
)
from tsaistudio.infrastructure.persistence.exceptions import BulkInsertError
from tsaistudio.infrastructure.config.database_config import DatabaseConfig


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def db_config() -> DatabaseConfig:
    """In-memory SQLite config (no file, no pool)."""
    return DatabaseConfig(url="sqlite:///:memory:", echo=False)


@pytest.fixture()
def db(db_config: DatabaseConfig) -> DatabaseManager:
    """Initialized in-memory DatabaseManager."""
    manager = DatabaseManager(db_config)
    manager.initialize()
    yield manager
    manager.dispose()


@pytest.fixture()
def sm(db: DatabaseManager) -> SessionManager:
    """SessionManager that does NOT expire objects on commit (test-friendly)."""
    return SessionManager(db.engine, expire_on_commit=False)


@pytest.fixture()
def uow(sm: SessionManager) -> UnitOfWork:
    return UnitOfWork(sm)


@pytest.fixture()
def project_record() -> ProjectRecord:
    return ProjectRecord(name="test-project", description="A test project.")


@pytest.fixture()
def dataset_record() -> DatasetRecord:
    return DatasetRecord(
        name="sales",
        source_type="file",
        location="data/sales.csv",
    )


# --------------------------------------------------------------------------- #
# DatabaseManager — lifecycle
# --------------------------------------------------------------------------- #
def test_database_initializes(db: DatabaseManager) -> None:
    assert db.is_initialized


def test_database_health_check_passes(db: DatabaseManager) -> None:
    assert db.health_check() is True


def test_database_health_check_before_init_returns_false() -> None:
    cfg = DatabaseConfig(url="sqlite:///:memory:")
    manager = DatabaseManager(cfg)
    assert manager.health_check() is False


def test_database_dispose_clears_engine(db: DatabaseManager) -> None:
    db.dispose()
    assert not db.is_initialized


def test_database_engine_raises_before_init() -> None:
    cfg = DatabaseConfig(url="sqlite:///:memory:")
    manager = DatabaseManager(cfg)
    from tsaistudio.infrastructure.persistence.exceptions import InvalidDatabaseStateError

    with pytest.raises(InvalidDatabaseStateError):
        _ = manager.engine


def test_database_connection_error_on_bad_url() -> None:
    cfg = DatabaseConfig(url="postgresql://invalid:99999/nonexistent")
    manager = DatabaseManager(cfg)
    with pytest.raises(Exception):  # DatabaseConnectionError or OperationalError
        manager.initialize()


# --------------------------------------------------------------------------- #
# Schema — all 8 tables present
# --------------------------------------------------------------------------- #
def test_all_tables_created(db: DatabaseManager) -> None:
    from sqlalchemy import inspect

    inspector = inspect(db.engine)
    table_names = set(inspector.get_table_names())
    expected = {
        "tsai_projects",
        "tsai_datasets",
        "tsai_dataset_metadata",
        "tsai_experiments",
        "tsai_feature_sets",
        "tsai_transformation_history",
        "tsai_model_registry",
        "tsai_prediction_history",
    }
    assert expected.issubset(table_names)


def test_all_models_constant_covers_eight_tables() -> None:
    assert len(ALL_MODELS) == 8


def test_sqlite_fk_pragma_enforced(sm: SessionManager) -> None:
    # Inserting a record with a non-existent FK should raise ConstraintViolationError.
    with pytest.raises(ConstraintViolationError):
        with sm.session() as sess:
            record = DatasetMetadataRecord(
                dataset_id="nonexistent-uuid",
                row_count=5,
                column_count=2,
                memory_usage_bytes=1000,
                total_null_count=0,
            )
            sess.add(record)
            sess.flush()


# --------------------------------------------------------------------------- #
# GenericRepository — basic CRUD
# --------------------------------------------------------------------------- #
def test_add_and_get(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        project = repo.add(ProjectRecord(name="alpha"))
        assert project.id is not None
        fetched = repo.get(project.id)
        assert fetched is not None
        assert fetched.name == "alpha"


def test_get_missing_returns_none(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.get(str(uuid.uuid4())) is None


def test_list_returns_all(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        repo.add(ProjectRecord(name="p1"))
        repo.add(ProjectRecord(name="p2"))
    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        items = repo.list()
        assert len(items) == 2


def test_add_assigns_uuid_when_id_absent(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = DatasetRecord(name="no-id", source_type="file", location="/tmp/x.csv")
        saved = repo.add(record)
    assert saved.id is not None
    assert len(saved.id) == 36  # UUID4 string


def test_add_preserves_explicit_id(sm: SessionManager) -> None:
    explicit_id = str(uuid.uuid4())
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = DatasetRecord(
            id=explicit_id, name="explicit", source_type="file", location="/x.csv"
        )
        saved = repo.add(record)
    assert saved.id == explicit_id


# --------------------------------------------------------------------------- #
# GenericRepository — query (find, count, sort, paginate)
# --------------------------------------------------------------------------- #
def test_find_with_filter(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        repo.add(DatasetRecord(name="a", source_type="file", location="/a.csv"))
        repo.add(DatasetRecord(name="b", source_type="sqlite", location="/b.db"))

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        page = repo.find(filters={"source_type": "sqlite"})
        assert page.total == 1
        assert page.items[0].name == "b"


def test_find_no_filter_returns_all(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        for i in range(5):
            repo.add(DatasetRecord(name=f"ds{i}", source_type="file", location=f"/{i}.csv"))

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        page = repo.find()
        assert page.total == 5


def test_find_pagination(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        for i in range(10):
            repo.add(DatasetRecord(name=f"ds{i}", source_type="file", location=f"/{i}.csv"))

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        page1 = repo.find(page=1, page_size=3)
        page2 = repo.find(page=2, page_size=3)
        assert len(page1.items) == 3
        assert len(page2.items) == 3
        assert page1.total == 10
        assert page1.total_pages == 4
        assert page1.has_next is True
        assert page1.has_previous is False
        assert page2.has_previous is True


def test_find_sort_descending(sm: SessionManager) -> None:
    names = ["alpha", "beta", "gamma"]
    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        for n in names:
            repo.add(ProjectRecord(name=n))

    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        page = repo.find(sort=[SortOrder(field="name", descending=True)])
        sorted_names = [r.name for r in page.items]
        assert sorted_names == sorted(names, reverse=True)


def test_count(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        for _ in range(4):
            repo.add(DatasetRecord(name="x", source_type="file", location="/x.csv"))

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.count() == 4
        assert repo.count(filters={"name": "x"}) == 4
        assert repo.count(filters={"name": "z"}) == 0


def test_exists(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = repo.add(DatasetRecord(name="check", source_type="file", location="/x.csv"))
        existing_id = record.id

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.exists(existing_id) is True
        assert repo.exists(str(uuid.uuid4())) is False


# --------------------------------------------------------------------------- #
# GenericRepository — update
# --------------------------------------------------------------------------- #
def test_update_fields(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = repo.add(DatasetRecord(name="original", source_type="file", location="/x.csv"))
        record_id = record.id

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        updated = repo.update(record_id, name="renamed")
        assert updated is not None
        assert updated.name == "renamed"


def test_update_refreshes_updated_at(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = repo.add(DatasetRecord(name="ts-test", source_type="file", location="/x.csv"))
        before = record.updated_at
        record_id = record.id

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        updated = repo.update(record_id, name="ts-test-updated")
    assert updated is not None
    assert updated.updated_at >= before


def test_update_missing_returns_none(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        result = repo.update(str(uuid.uuid4()), name="ghost")
        assert result is None


# --------------------------------------------------------------------------- #
# GenericRepository — bulk insert
# --------------------------------------------------------------------------- #
def test_bulk_add(sm: SessionManager) -> None:
    records = [
        DatasetRecord(name=f"bulk-{i}", source_type="file", location=f"/{i}.csv")
        for i in range(5)
    ]
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        saved = repo.bulk_add(records)
        assert len(saved) == 5
        assert all(r.id is not None for r in saved)

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.count() == 5


def test_bulk_add_assigns_uuids(sm: SessionManager) -> None:
    records = [DatasetRecord(name=f"b{i}", source_type="file", location=f"/{i}.csv") for i in range(3)]
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        saved = repo.bulk_add(records)
    ids = {r.id for r in saved}
    assert len(ids) == 3  # all distinct UUIDs


# --------------------------------------------------------------------------- #
# GenericRepository — delete
# --------------------------------------------------------------------------- #
def test_delete_removes_record(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        record = repo.add(DatasetRecord(name="to-delete", source_type="file", location="/x.csv"))
        record_id = record.id

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        repo.delete(record_id)

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.get(record_id) is None


def test_delete_missing_raises(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        with pytest.raises(RecordNotFoundError):
            repo.delete(str(uuid.uuid4()))


# --------------------------------------------------------------------------- #
# UnitOfWork
# --------------------------------------------------------------------------- #
def test_unit_of_work_commit(uow: UnitOfWork) -> None:
    with uow.begin() as u:
        project = u.projects.add(ProjectRecord(name="uow-project"))
        project_id = project.id

    with uow.begin() as u:
        assert u.projects.get(project_id) is not None


def test_unit_of_work_rollback_on_exception(uow: UnitOfWork) -> None:
    project_id: str | None = None
    try:
        with uow.begin() as u:
            project = u.projects.add(ProjectRecord(name="will-rollback"))
            project_id = project.id
            raise RuntimeError("deliberate failure")
    except RuntimeError:
        pass

    with uow.begin() as u:
        # The session rolled back, so the project should not exist.
        assert project_id is None or u.projects.get(project_id) is None


def test_unit_of_work_exposes_all_repos(uow: UnitOfWork) -> None:
    with uow.begin() as u:
        # Just access all repos to confirm no AttributeError.
        _ = u.projects
        _ = u.datasets
        _ = u.dataset_metadata
        _ = u.experiments
        _ = u.feature_sets
        _ = u.transformations
        _ = u.model_registry
        _ = u.predictions


def test_unit_of_work_without_begin_raises(uow: UnitOfWork) -> None:
    with pytest.raises(RuntimeError, match="No active session"):
        _ = uow.projects.list()


def test_unit_of_work_cross_table_atomicity(uow: UnitOfWork) -> None:
    with uow.begin() as u:
        ds = u.datasets.add(
            DatasetRecord(name="atomic", source_type="file", location="/x.csv")
        )
        u.dataset_metadata.add(
            DatasetMetadataRecord(
                dataset_id=ds.id,
                row_count=100,
                column_count=5,
                memory_usage_bytes=1024,
                total_null_count=0,
            )
        )

    with uow.begin() as u:
        records = u.dataset_metadata.list()
        assert len(records) == 1
        assert records[0].row_count == 100


# --------------------------------------------------------------------------- #
# SessionManager — constraint violation
# --------------------------------------------------------------------------- #
def test_session_duplicate_project_name_raises(sm: SessionManager) -> None:
    with sm.session() as sess:
        repo = GenericRepository(sess, ProjectRecord)
        repo.add(ProjectRecord(name="unique-name"))

    with pytest.raises(ConstraintViolationError):
        with sm.session() as sess:
            repo = GenericRepository(sess, ProjectRecord)
            repo.add(ProjectRecord(name="unique-name"))


def test_session_rollback_on_exception_leaves_db_clean(sm: SessionManager) -> None:
    try:
        with sm.session() as sess:
            repo = GenericRepository(sess, DatasetRecord)
            repo.add(DatasetRecord(name="lost", source_type="file", location="/x.csv"))
            raise ValueError("abort!")
    except ValueError:
        pass

    with sm.session() as sess:
        repo = GenericRepository(sess, DatasetRecord)
        assert repo.count() == 0


# --------------------------------------------------------------------------- #
# DatasetRepository — happy path
# --------------------------------------------------------------------------- #
def test_dataset_repository_store_and_get(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    dataset = Dataset(
        name="sales",
        source_type=DataSourceType.FILE,
        location="data/sales.csv",
        metadata={"custom": "value"},
    )

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store(dataset)
        dataset_id = stored.id

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        loaded = repo.get(dataset_id)
        assert loaded is not None
        assert loaded.name == "sales"
        assert loaded.source_type is DataSourceType.FILE
        assert loaded.location == "data/sales.csv"
        assert loaded.metadata.get("custom") == "value"


def test_dataset_repository_get_missing_returns_none(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        assert repo.get(str(uuid.uuid4())) is None


def test_dataset_repository_update(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store(Dataset(name="old", source_type=DataSourceType.FILE, location="/x"))
        dataset_id = stored.id

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        updated = repo.update(dataset_id, name="new")
        assert updated.name == "new"


def test_dataset_repository_update_missing_raises(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        with pytest.raises(RecordNotFoundError):
            repo.update(str(uuid.uuid4()), name="ghost")


# --------------------------------------------------------------------------- #
# DatasetRepository — store_from_loaded_dataset
# --------------------------------------------------------------------------- #
def test_store_from_loaded_dataset(tmp_path: Path, sm: SessionManager) -> None:
    from tsaistudio.data.ingestion import IngestionService
    from tsaistudio.data.repositories import DatasetRepository

    csv = tmp_path / "test.csv"
    dates = pd.date_range("2022-01-01", periods=5, freq="D").strftime("%Y-%m-%d")
    pd.DataFrame({"date": dates, "value": range(5)}).to_csv(csv, index=False)

    service = IngestionService()
    loaded_ds = service.load_file(csv, target_column="value")

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store_from_loaded_dataset(loaded_ds)
        dataset_id = stored.id

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        meta = repo.get_metadata_record(dataset_id)
        assert meta is not None
        assert meta.row_count == 5
        assert meta.column_count == 2
        assert "date" in (meta.datetime_columns or [])
        assert meta.inferred_frequency == "D"
        assert meta.column_schema is not None
        assert len(meta.column_schema) == 2


def test_store_from_loaded_dataset_stores_column_schema_details(
    tmp_path: Path, sm: SessionManager
) -> None:
    from tsaistudio.data.ingestion import IngestionService
    from tsaistudio.data.repositories import DatasetRepository

    csv = tmp_path / "schema_test.csv"
    pd.DataFrame({"a": [1, 2], "b": [1.0, 2.0], "c": ["x", "y"]}).to_csv(csv, index=False)

    service = IngestionService()
    loaded_ds = service.load_file(csv)

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store_from_loaded_dataset(loaded_ds)

        meta = repo.get_metadata_record(stored.id)
        assert meta is not None
        col_names = [c["name"] for c in (meta.column_schema or [])]
        assert set(col_names) == {"a", "b", "c"}


# --------------------------------------------------------------------------- #
# DatasetRepository — soft-delete, hard-delete, list, count
# --------------------------------------------------------------------------- #
def test_soft_delete(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store(Dataset(name="soft-del", source_type=DataSourceType.FILE, location="/x"))
        dataset_id = stored.id

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        repo.soft_delete(dataset_id)

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        # Active-only list must not include the soft-deleted dataset.
        active = repo.list_datasets(active_only=True)
        assert not any(d.id == dataset_id for d in active)
        # But the record still exists.
        assert repo.count(active_only=False) == 1


def test_soft_delete_missing_raises(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        with pytest.raises(RecordNotFoundError):
            repo.soft_delete(str(uuid.uuid4()))


def test_hard_delete_removes_record(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store(Dataset(name="hard-del", source_type=DataSourceType.FILE, location="/x"))
        dataset_id = stored.id

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        repo.hard_delete(dataset_id)

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        assert repo.get(dataset_id) is None
        assert repo.count(active_only=False) == 0


def test_list_datasets_active_only(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        a = repo.store(Dataset(name="active", source_type=DataSourceType.FILE, location="/a"))
        b = repo.store(Dataset(name="inactive", source_type=DataSourceType.FILE, location="/b"))
        repo.soft_delete(b.id)

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        active = repo.list_datasets(active_only=True)
        all_ds = repo.list_datasets(active_only=False)
        assert len(active) == 1
        assert active[0].name == "active"
        assert len(all_ds) == 2


def test_count_active(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        for i in range(3):
            repo.store(Dataset(name=f"ds{i}", source_type=DataSourceType.FILE, location=f"/{i}"))

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        assert repo.count() == 3


def test_exists_positive_and_negative(sm: SessionManager) -> None:
    from tsaistudio.data.repositories import DatasetRepository
    from tsaistudio.domain.entities import Dataset
    from tsaistudio.domain.enums import DataSourceType

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        stored = repo.store(Dataset(name="ex", source_type=DataSourceType.FILE, location="/x"))

    with sm.session() as sess:
        repo = DatasetRepository(sess)
        assert repo.exists(stored.id) is True
        assert repo.exists(str(uuid.uuid4())) is False


# --------------------------------------------------------------------------- #
# Bootstrap integration
# --------------------------------------------------------------------------- #
def test_bootstrap_registers_database_manager(tmp_path: Path) -> None:
    import os
    from tsaistudio.infrastructure.di.container import Container
    from tsaistudio.infrastructure.di.bootstrap import bootstrap_container
    from tsaistudio.infrastructure.config.settings import AppConfig, reload_settings
    from tsaistudio.infrastructure.persistence import DatabaseManager, SessionManager

    db_path = tmp_path / "bootstrap_test.db"
    os.environ["TSAISTUDIO_DATABASE__URL"] = f"sqlite:///{db_path}"
    try:
        reload_settings()
        c = Container()
        bootstrap_container(c)
        db_mgr = c.resolve(DatabaseManager)
        assert db_mgr.is_initialized
        assert db_mgr.health_check() is True
        sess_mgr = c.resolve(SessionManager)
        assert sess_mgr is not None
        db_mgr.dispose()
    finally:
        os.environ.pop("TSAISTUDIO_DATABASE__URL", None)
        reload_settings()


# --------------------------------------------------------------------------- #
# Page value object
# --------------------------------------------------------------------------- #
def test_page_total_pages() -> None:
    page = Page(items=[], total=10, page=1, page_size=3)
    assert page.total_pages == 4


def test_page_has_next_and_previous() -> None:
    p1 = Page(items=[], total=10, page=1, page_size=5)
    p2 = Page(items=[], total=10, page=2, page_size=5)
    assert p1.has_next is True
    assert p1.has_previous is False
    assert p2.has_next is False
    assert p2.has_previous is True


def test_sort_order_defaults() -> None:
    s = SortOrder(field="created_at")
    assert s.descending is False


def test_sort_order_descending() -> None:
    s = SortOrder(field="name", descending=True)
    assert s.descending is True
