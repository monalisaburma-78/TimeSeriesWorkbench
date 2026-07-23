"""Supported data-source backends."""
from __future__ import annotations

from enum import Enum


class DataSourceType(str, Enum):
    """Data sources. SQLite is the default; the rest are future-facing.

    The ingestion architecture must not special-case any single backend.
    """

    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQL_SERVER = "sql_server"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    DATABRICKS = "databricks"
    FILE = "file"
