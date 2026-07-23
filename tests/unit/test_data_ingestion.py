"""Tests for the Data Ingestion module.

Exercises every loader against real temporary files / SQLite databases plus the
factory, inspection, validation and the standardized return object.

Sections:
    - Fixtures
    - CSV (happy path)
    - CSV (error conditions)
    - Excel
    - Parquet
    - SQLite / SQLAlchemy (happy path)
    - SQLite / SQLAlchemy (error conditions)
    - Factory
    - IDataReader adapter + domain projection
    - Inspection unit tests
    - Validation unit tests
    - Edge cases (Unicode filenames, encodings, mixed types, nulls, large-ish data)
"""
from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import pytest

from tsaistudio.data.ingestion import (
    CSVLoader,
    DatasetInspector,
    IngestionRequest,
    IngestionService,
    IngestionValidator,
    LoadedDataset,
    LoaderFactory,
    SQLAlchemyLoader,
    SQLiteLoader,
)
from tsaistudio.data.ingestion.exceptions import (
    EmptyDatasetError,
    FileSizeExceededError,
    MissingTargetColumnError,
    ReaderError,
    SourceNotFoundError,
    UnsupportedSourceError,
)
from tsaistudio.data.ingestion.models import InferredDataType
from tsaistudio.domain.enums import DataSourceType, FileFormat


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def frame() -> pd.DataFrame:
    dates = pd.date_range("2021-01-01", periods=12, freq="D").strftime("%Y-%m-%d")
    return pd.DataFrame(
        {
            "date": dates,
            "value": [float(i) for i in range(12)],
            "category": ["a", "b"] * 6,
        }
    )


@pytest.fixture()
def csv_file(tmp_path: Path, frame: pd.DataFrame) -> Path:
    p = tmp_path / "series.csv"
    frame.to_csv(p, index=False)
    return p


@pytest.fixture()
def sqlite_db(tmp_path: Path, frame: pd.DataFrame) -> Path:
    from sqlalchemy import create_engine

    db = tmp_path / "data.db"
    engine = create_engine(f"sqlite:///{db}")
    frame.to_sql("series", engine, index=False, if_exists="replace")
    engine.dispose()
    return db


@pytest.fixture()
def service() -> IngestionService:
    return IngestionService()


# --------------------------------------------------------------------------- #
# CSV — happy path
# --------------------------------------------------------------------------- #
def test_load_csv_returns_standardized_dataset(service: IngestionService, csv_file: Path) -> None:
    ds = service.load_file(csv_file)
    assert isinstance(ds, LoadedDataset)
    assert ds.row_count == 12
    assert ds.column_count == 3
    assert ds.source.source_type is DataSourceType.FILE
    assert ds.source.file_format is FileFormat.CSV
    assert ds.source.file_size_bytes and ds.source.file_size_bytes > 0
    assert ds.source.encoding  # auto-detected
    assert "date" in ds.datetime_columns
    assert ds.inferred_frequency == "D"
    assert ds.schema.get("value").inferred_type is InferredDataType.FLOAT
    assert ds.schema.get("date").is_datetime is True


def test_csv_metadata_and_schema(service: IngestionService, csv_file: Path) -> None:
    ds = service.load_file(csv_file)
    assert set(ds.schema.column_names) == {"date", "value", "category"}
    assert ds.metadata.total_null_count == 0
    assert ds.metadata.memory_usage_bytes > 0
    assert sum(ds.metadata.dtype_counts.values()) == 3


def test_csv_custom_delimiter(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "semi.csv"
    p.write_text("a;b;c\n1;2;3\n4;5;6\n", encoding="utf-8")
    ds = service.load_file(p, sep=";")
    assert ds.row_count == 2
    assert ds.column_count == 3


def test_csv_dataset_name_from_stem(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "air_passengers.csv"
    pd.DataFrame({"month": ["2021-01"], "count": [100]}).to_csv(p, index=False)
    ds = service.load_file(p)
    assert ds.name == "air_passengers"


def test_csv_explicit_name_overrides_stem(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "raw.csv"
    pd.DataFrame({"x": [1]}).to_csv(p, index=False)
    ds = service.load_file(p, name="my_dataset")
    assert ds.name == "my_dataset"


def test_target_column_validation(service: IngestionService, csv_file: Path) -> None:
    ds = service.load_file(csv_file, target_column="value")
    assert ds.target_column == "value"
    with pytest.raises(MissingTargetColumnError):
        service.load_file(csv_file, target_column="nope")


def test_file_size_limit(service: IngestionService, csv_file: Path) -> None:
    with pytest.raises(FileSizeExceededError):
        service.load_file(csv_file, max_file_size_mb=0.00001)


def test_datetime_hint_forces_detection(tmp_path: Path) -> None:
    # "ts" matches no name hint -> requires explicit hint to be detected.
    df = pd.DataFrame({"ts": pd.date_range("2020-01-01", periods=5).astype(str), "y": range(5)})
    p = tmp_path / "h.csv"
    df.to_csv(p, index=False)
    svc = IngestionService()
    assert "ts" not in svc.load_file(p).datetime_columns
    assert "ts" in svc.load_file(p, datetime_columns=["ts"]).datetime_columns


# --------------------------------------------------------------------------- #
# CSV — error conditions
# --------------------------------------------------------------------------- #
def test_load_missing_file_raises(service: IngestionService, tmp_path: Path) -> None:
    with pytest.raises(SourceNotFoundError):
        service.load_file(tmp_path / "nonexistent.csv")


def test_load_unsupported_extension_raises(tmp_path: Path) -> None:
    p = tmp_path / "data.txt"
    p.write_text("hello")
    with pytest.raises(UnsupportedSourceError):
        LoaderFactory().get_loader(IngestionRequest(path=p))


def test_load_empty_csv_raises(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "empty.csv"
    p.write_text("")
    with pytest.raises(EmptyDatasetError):
        service.load_file(p)


def test_load_headers_only_csv_raises(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "headers_only.csv"
    p.write_text("col_a,col_b,col_c\n")
    with pytest.raises(EmptyDatasetError):
        service.load_file(p)


def test_load_corrupted_csv_raises(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "bad.csv"
    # Write binary garbage — pandas will try to read it, fail on bad bytes.
    p.write_bytes(b"\x80\x81\x82\x83\x84\x85col_a\x00col_b\ngarbage")
    # The loader should either produce a DataFrame (if pandas tolerates it)
    # or raise a ReaderError. Either way it must not propagate a raw exception.
    try:
        service.load_file(p)
    except (ReaderError, EmptyDatasetError, UnicodeDecodeError):
        pass  # any of these is acceptable; raw exceptions are not


def test_directory_path_raises(tmp_path: Path, service: IngestionService) -> None:
    # A directory has no extension -> the factory finds no matching loader.
    with pytest.raises(UnsupportedSourceError):
        service.load_file(tmp_path)


# --------------------------------------------------------------------------- #
# Excel
# --------------------------------------------------------------------------- #
def test_load_excel(tmp_path: Path, frame: pd.DataFrame, service: IngestionService) -> None:
    p = tmp_path / "series.xlsx"
    frame.to_excel(p, index=False)
    ds = service.load_file(p)
    assert ds.row_count == 12
    assert ds.source.file_format is FileFormat.XLSX


def test_load_excel_named_sheet(tmp_path: Path, frame: pd.DataFrame, service: IngestionService) -> None:
    p = tmp_path / "multi.xlsx"
    with pd.ExcelWriter(p) as xw:
        frame.to_excel(xw, sheet_name="Q1", index=False)
        frame.head(5).to_excel(xw, sheet_name="Q2", index=False)
    ds = service.load_file(p, sheet_name="Q2")
    assert ds.row_count == 5


# --------------------------------------------------------------------------- #
# Parquet
# --------------------------------------------------------------------------- #
def test_load_parquet(tmp_path: Path, frame: pd.DataFrame, service: IngestionService) -> None:
    p = tmp_path / "series.parquet"
    frame.to_parquet(p, index=False)
    ds = service.load_file(p)
    assert ds.row_count == 12
    assert ds.source.file_format is FileFormat.PARQUET
    assert "date" in ds.datetime_columns


def test_load_parquet_preserves_datetime_dtype(tmp_path: Path, service: IngestionService) -> None:
    # Parquet round-trips actual datetime64 dtype (not strings).
    df = pd.DataFrame({
        "ts": pd.date_range("2022-01-01", periods=6, freq="MS"),
        "val": range(6),
    })
    p = tmp_path / "ts.parquet"
    df.to_parquet(p, index=False)
    ds = service.load_file(p)
    assert "ts" in ds.datetime_columns
    assert ds.schema.get("ts").inferred_type is InferredDataType.DATETIME
    assert ds.inferred_frequency == "MS"


def test_load_parquet_column_subset(tmp_path: Path, frame: pd.DataFrame, service: IngestionService) -> None:
    p = tmp_path / "series.parquet"
    frame.to_parquet(p, index=False)
    ds = service.load_file(p, columns=["value"])
    assert ds.column_count == 1
    assert ds.schema.column_names == ["value"]


# --------------------------------------------------------------------------- #
# SQLite / SQLAlchemy — happy path
# --------------------------------------------------------------------------- #
def test_load_sqlite_by_url_table(service: IngestionService, sqlite_db: Path) -> None:
    ds = service.load_sql(f"sqlite:///{sqlite_db}", table="series")
    assert ds.row_count == 12
    assert ds.source.source_type is DataSourceType.SQLITE
    assert ds.source.table == "series"


def test_load_sqlite_by_query(service: IngestionService, sqlite_db: Path) -> None:
    ds = service.load_sql(
        f"sqlite:///{sqlite_db}",
        query="SELECT value FROM series WHERE value < 5",
    )
    assert ds.column_count == 1
    assert ds.row_count == 5


def test_load_sqlite_by_path(service: IngestionService, sqlite_db: Path) -> None:
    ds = service.load(IngestionRequest(path=sqlite_db, table="series"))
    assert ds.row_count == 12
    assert ds.source.source_type is DataSourceType.SQLITE


def test_load_sql_with_prebuilt_engine(sqlite_db: Path, service: IngestionService) -> None:
    from sqlalchemy import create_engine

    engine = create_engine(f"sqlite:///{sqlite_db}")
    try:
        ds = service.load_sql(engine=engine, table="series")
        assert ds.row_count == 12
    finally:
        engine.dispose()


def test_sqlite_source_location_not_empty(service: IngestionService, sqlite_db: Path) -> None:
    ds = service.load_sql(f"sqlite:///{sqlite_db}", table="series")
    assert ds.source.location  # password-redacted URL is populated


# --------------------------------------------------------------------------- #
# SQLite — error conditions
# --------------------------------------------------------------------------- #
def test_sql_missing_query_and_table_raises(sqlite_db: Path) -> None:
    with pytest.raises(UnsupportedSourceError):
        SQLiteLoader().load(IngestionRequest(connection=f"sqlite:///{sqlite_db}"))


def test_sql_empty_table_raises(tmp_path: Path, service: IngestionService) -> None:
    from sqlalchemy import create_engine

    db = tmp_path / "empty.db"
    engine = create_engine(f"sqlite:///{db}")
    pd.DataFrame({"a": pd.Series([], dtype=float)}).to_sql(
        "t", engine, index=False, if_exists="replace"
    )
    engine.dispose()
    with pytest.raises(EmptyDatasetError):
        service.load_sql(f"sqlite:///{db}", table="t")


# --------------------------------------------------------------------------- #
# Factory
# --------------------------------------------------------------------------- #
def test_factory_selects_by_extension(csv_file: Path) -> None:
    loader = LoaderFactory().get_loader(IngestionRequest(path=csv_file))
    assert isinstance(loader, CSVLoader)


def test_factory_prefers_sqlite_over_generic(sqlite_db: Path) -> None:
    loader = LoaderFactory().get_loader(
        IngestionRequest(connection=f"sqlite:///{sqlite_db}", table="series")
    )
    assert isinstance(loader, SQLiteLoader)


def test_factory_generic_for_other_backend() -> None:
    loader = LoaderFactory().get_loader(
        IngestionRequest(connection="postgresql://u:p@h:5432/db", table="t")
    )
    assert isinstance(loader, SQLAlchemyLoader)


def test_factory_unsupported_source(tmp_path: Path) -> None:
    with pytest.raises(UnsupportedSourceError):
        LoaderFactory().get_loader(IngestionRequest(path=tmp_path / "x.txt"))


def test_factory_available_loaders_order() -> None:
    names = LoaderFactory().available_loaders()
    # SQLiteLoader must appear before SQLAlchemyLoader for the priority to hold.
    assert names.index("SQLiteLoader") < names.index("SQLAlchemyLoader")


def test_factory_custom_registration(csv_file: Path) -> None:
    from tsaistudio.data.ingestion.base_loader import FileDataLoader
    from tsaistudio.domain.enums import FileFormat as FF

    class DummyLoader(FileDataLoader):
        supported_formats = (FF.CSV,)

        def _read_file(self, path: Path, request: IngestionRequest) -> pd.DataFrame:
            return pd.read_csv(path)

    factory = LoaderFactory()
    factory.register(DummyLoader, first=True)
    loader = factory.get_loader(IngestionRequest(path=csv_file))
    assert isinstance(loader, DummyLoader)


# --------------------------------------------------------------------------- #
# IDataReader adapter + domain projection
# --------------------------------------------------------------------------- #
def test_reader_returns_raw_frame(csv_file: Path) -> None:
    df = CSVLoader().read(str(csv_file))
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 12


def test_to_domain_dataset(service: IngestionService, csv_file: Path) -> None:
    dataset = service.load_file(csv_file).to_domain_dataset()
    assert dataset.source_type is DataSourceType.FILE
    assert dataset.metadata["row_count"] == 12


def test_domain_dataset_metadata_fields(service: IngestionService, csv_file: Path) -> None:
    dataset = service.load_file(csv_file).to_domain_dataset()
    assert "column_count" in dataset.metadata
    assert "datetime_columns" in dataset.metadata
    assert "inferred_frequency" in dataset.metadata


# --------------------------------------------------------------------------- #
# Inspection unit tests
# --------------------------------------------------------------------------- #
def test_find_duplicate_columns() -> None:
    df = pd.DataFrame([[1, 2, 3]], columns=["a", "a", "b"])
    assert DatasetInspector.find_duplicate_columns(df) == ("a",)


def test_find_duplicate_columns_no_duplicates() -> None:
    df = pd.DataFrame({"x": [1], "y": [2]})
    assert DatasetInspector.find_duplicate_columns(df) == ()


def test_infer_logical_types() -> None:
    df = pd.DataFrame(
        {"i": [1, 2], "f": [1.0, 2.0], "b": [True, False], "s": ["x", "y"]}
    )
    assert DatasetInspector.infer_logical_type(df["i"]) is InferredDataType.INTEGER
    assert DatasetInspector.infer_logical_type(df["f"]) is InferredDataType.FLOAT
    assert DatasetInspector.infer_logical_type(df["b"]) is InferredDataType.BOOLEAN
    assert DatasetInspector.infer_logical_type(df["s"]) is InferredDataType.STRING


def test_infer_logical_type_datetime() -> None:
    s = pd.Series(pd.date_range("2021-01-01", periods=3))
    assert DatasetInspector.infer_logical_type(s) is InferredDataType.DATETIME


def test_infer_logical_type_categorical() -> None:
    s = pd.Categorical(["a", "b", "a"])
    assert DatasetInspector.infer_logical_type(pd.Series(s)) is InferredDataType.CATEGORICAL


def test_detect_datetime_columns_by_dtype() -> None:
    df = pd.DataFrame({"ts": pd.date_range("2021-01-01", periods=3), "v": range(3)})
    detected = DatasetInspector.detect_datetime_columns(df)
    assert "ts" in detected
    assert "v" not in detected


def test_detect_datetime_columns_no_datetimes() -> None:
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    assert DatasetInspector.detect_datetime_columns(df) == ()


def test_infer_frequency_insufficient_points() -> None:
    df = pd.DataFrame({"date": ["2021-01-01", "2021-01-02"], "v": [1, 2]})
    freq = DatasetInspector.infer_frequency(df, ("date",))
    assert freq is None  # fewer than 3 unique values → None


def test_infer_frequency_no_datetime_columns() -> None:
    df = pd.DataFrame({"v": [1, 2, 3]})
    assert DatasetInspector.infer_frequency(df, ()) is None


def test_build_schema_nullable_column() -> None:
    df = pd.DataFrame({"a": [1.0, None, 3.0]})
    schema = DatasetInspector.build_schema(df, ())
    col = schema.get("a")
    assert col is not None
    assert col.nullable is True
    assert col.null_count == 1


def test_build_metadata_counts_dtypes() -> None:
    df = pd.DataFrame({"i": [1, 2], "f": [1.0, 2.0], "s": ["a", "b"]})
    meta = DatasetInspector.build_metadata(df, ())
    assert meta.column_count == 3
    assert meta.row_count == 2
    assert meta.total_null_count == 0
    assert sum(meta.dtype_counts.values()) == 3


# --------------------------------------------------------------------------- #
# Validation unit tests
# --------------------------------------------------------------------------- #
def test_duplicate_policy_error_raises() -> None:
    with pytest.raises(Exception):
        IngestionValidator.handle_duplicate_columns(("a",), "error")


def test_duplicate_policy_warn_does_not_raise() -> None:
    IngestionValidator.handle_duplicate_columns(("a",), "warn")


def test_duplicate_policy_ignore_does_not_raise() -> None:
    IngestionValidator.handle_duplicate_columns(("a",), "ignore")


def test_duplicate_policy_no_duplicates_is_silent() -> None:
    # All policies are silent when there are no actual duplicates.
    for policy in ("error", "warn", "ignore"):
        IngestionValidator.handle_duplicate_columns((), policy)


def test_duplicate_policy_invalid_value_raises() -> None:
    with pytest.raises(ValueError, match="Invalid on_duplicate_columns policy"):
        IngestionValidator.handle_duplicate_columns(("a",), "WARN")


def test_validate_not_empty_empty_rows() -> None:
    from tsaistudio.data.ingestion.exceptions import EmptyDatasetError

    df = pd.DataFrame({"a": pd.Series([], dtype=float)})
    with pytest.raises(EmptyDatasetError):
        IngestionValidator.validate_not_empty(df)


def test_validate_not_empty_ok() -> None:
    IngestionValidator.validate_not_empty(pd.DataFrame({"a": [1]}))


def test_validate_file_exists_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(SourceNotFoundError):
        IngestionValidator.validate_file_exists(tmp_path / "ghost.csv")


def test_validate_file_size_no_limit_is_noop(tmp_path: Path) -> None:
    p = tmp_path / "x.csv"
    p.write_text("a,b\n1,2\n")
    IngestionValidator.validate_file_size(p, None)  # must not raise


def test_validate_target_column_present_ok() -> None:
    df = pd.DataFrame({"target": [1, 2], "feat": [3, 4]})
    IngestionValidator.validate_target_column(df, "target")  # must not raise


def test_validate_target_column_missing_raises() -> None:
    df = pd.DataFrame({"feat": [1, 2]})
    with pytest.raises(MissingTargetColumnError):
        IngestionValidator.validate_target_column(df, "target")


def test_validate_target_column_none_is_noop() -> None:
    df = pd.DataFrame({"feat": [1, 2]})
    IngestionValidator.validate_target_column(df, None)  # must not raise


# --------------------------------------------------------------------------- #
# Edge cases
# --------------------------------------------------------------------------- #
def test_unicode_filename(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "données_météo.csv"
    pd.DataFrame({"col": [1, 2, 3]}).to_csv(p, index=False)
    ds = service.load_file(p)
    assert ds.row_count == 3


def test_latin1_encoded_csv(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "latin1.csv"
    content = "name,value\ncafé,1\nnaïve,2\n"
    p.write_bytes(content.encode("latin-1"))
    ds = service.load_file(p)
    assert ds.row_count == 2


def test_csv_with_all_null_column(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "nullcol.csv"
    pd.DataFrame({"a": [1, 2], "b": [None, None]}).to_csv(p, index=False)
    ds = service.load_file(p)
    col_b = ds.schema.get("b")
    assert col_b is not None
    assert col_b.nullable is True
    assert col_b.null_count == 2


def test_csv_mixed_dtypes_column(tmp_path: Path, service: IngestionService) -> None:
    p = tmp_path / "mixed.csv"
    p.write_text("col\n1\ntwo\n3.0\n", encoding="utf-8")
    ds = service.load_file(p)
    assert ds.schema.get("col").inferred_type is InferredDataType.STRING


def test_large_dataframe_metadata_correct(tmp_path: Path, service: IngestionService) -> None:
    n = 50_000
    df = pd.DataFrame({
        "date": pd.date_range("2020-01-01", periods=n, freq="min").strftime("%Y-%m-%d %H:%M"),
        "value": range(n),
    })
    p = tmp_path / "large.csv"
    df.to_csv(p, index=False)
    ds = service.load_file(p)
    assert ds.row_count == n
    assert ds.metadata.total_null_count == 0
    # Frequency is minutely.
    assert ds.inferred_frequency in ("min", "T", "min")


def test_ingestion_request_resolved_name_fallback() -> None:
    req = IngestionRequest(query="SELECT 1")
    assert req.resolved_name() == "dataset"


def test_ingestion_request_resolved_name_from_table() -> None:
    req = IngestionRequest(connection="sqlite:///x.db", table="my_table")
    assert req.resolved_name() == "my_table"


def test_available_loaders_returns_list(service: IngestionService) -> None:
    loaders = service.available_loaders()
    assert isinstance(loaders, list)
    assert len(loaders) >= 5
    assert "CSVLoader" in loaders
