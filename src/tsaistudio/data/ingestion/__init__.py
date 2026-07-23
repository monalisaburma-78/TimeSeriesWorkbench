"""Data Ingestion module.

Loads datasets from CSV, Excel, Parquet, SQLite and any SQLAlchemy-reachable
database into a standardized :class:`LoadedDataset`.

Typical usage::

    from tsaistudio.data.ingestion import IngestionService

    service = IngestionService()
    ds = service.load_file("sample_datasets/air_passengers.csv",
                           datetime_columns=["Month"])
    ds.dataframe, ds.schema, ds.datetime_columns, ds.inferred_frequency

    ds = service.load_sql("sqlite:///outputs/tsaistudio.db", table="sales")

Extend by writing an ``IDataLoader`` and registering it with
``LoaderFactory.register`` — no existing code changes.
"""
from __future__ import annotations

from .base_loader import BaseDataLoader, FileDataLoader, SqlDataLoader
from .factory import LoaderFactory
from .ingestion_service import IngestionService
from .inspection import DatasetInspector, detect_encoding
from .interfaces import IDataLoader
from .models import (
    ColumnSchema,
    DatasetMetadata,
    DatasetSchema,
    InferredDataType,
    IngestionRequest,
    LoadedDataset,
    SourceInfo,
)
from .readers import (
    CSVLoader,
    ExcelLoader,
    ParquetLoader,
    SQLAlchemyLoader,
    SQLiteLoader,
)
from .validation import IngestionValidator

__all__ = [
    # service / factory
    "IngestionService",
    "LoaderFactory",
    # interface / bases
    "IDataLoader",
    "BaseDataLoader",
    "FileDataLoader",
    "SqlDataLoader",
    # loaders
    "CSVLoader",
    "ExcelLoader",
    "ParquetLoader",
    "SQLiteLoader",
    "SQLAlchemyLoader",
    # models
    "IngestionRequest",
    "LoadedDataset",
    "SourceInfo",
    "DatasetSchema",
    "ColumnSchema",
    "DatasetMetadata",
    "InferredDataType",
    # helpers
    "DatasetInspector",
    "IngestionValidator",
    "detect_encoding",
]
