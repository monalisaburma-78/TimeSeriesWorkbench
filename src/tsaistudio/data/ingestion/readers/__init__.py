"""Concrete data loaders (one per supported source)."""
from __future__ import annotations

from .csv_reader import CSVLoader
from .excel_reader import ExcelLoader
from .parquet_reader import ParquetLoader
from .sql_reader import SQLAlchemyLoader
from .sqlite_reader import SQLiteLoader

__all__ = [
    "CSVLoader",
    "ExcelLoader",
    "ParquetLoader",
    "SQLiteLoader",
    "SQLAlchemyLoader",
]
