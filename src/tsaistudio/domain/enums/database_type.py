"""Database dialect enumeration (the SQL backends dbt/SQLAlchemy can target)."""
from __future__ import annotations

from enum import Enum


class DatabaseType(str, Enum):
    """SQL dialects supported (now or in the future) by the transformation layer.

    Distinct from :class:`~tsaistudio.domain.enums.data_source_type.DataSourceType`,
    which also covers flat files. SQLite is the only backend enabled initially;
    the rest are architecturally supported and enabled per deployment.
    """

    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQL_SERVER = "mssql"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    DATABRICKS = "databricks"

    @property
    def is_enabled(self) -> bool:
        """Return whether the backend is currently enabled in the app.

        TODO: drive this from configuration/feature flags once adapters land.
        """
        return self is DatabaseType.SQLITE
