"""Database configuration."""
from __future__ import annotations

from pydantic import BaseModel, Field

from tsaistudio.domain.enums import DatabaseType
from tsaistudio.infrastructure.config.environment import PROJECT_ROOT


class DatabaseConfig(BaseModel):
    """Connection settings for the application's metadata / working database.

    Defaults to a local SQLite file. The ``url`` is a SQLAlchemy-style URL so
    future backends slot in without changing this class.
    """

    url: str = Field(
        default=f"sqlite:///{(PROJECT_ROOT / 'outputs' / 'tsaistudio.db').as_posix()}",
        description="SQLAlchemy database URL.",
    )
    echo: bool = Field(default=False, description="Echo SQL statements (debug).")
    pool_size: int = Field(default=5, ge=1, description="Connection pool size.")
    max_overflow: int = Field(default=10, ge=0, description="Pool overflow limit.")
    pool_timeout_seconds: int = Field(default=30, ge=1)
    connect_timeout_seconds: int = Field(default=30, ge=1)

    @property
    def database_type(self) -> DatabaseType:
        """Infer the :class:`DatabaseType` from the URL scheme.

        Returns:
            The detected dialect, defaulting to SQLite for unknown schemes.

        TODO: expand mapping as additional adapters are enabled.
        """
        scheme = self.url.split(":", 1)[0].split("+", 1)[0].lower()
        mapping = {
            "sqlite": DatabaseType.SQLITE,
            "postgresql": DatabaseType.POSTGRESQL,
            "postgres": DatabaseType.POSTGRESQL,
            "mysql": DatabaseType.MYSQL,
            "mssql": DatabaseType.SQL_SERVER,
            "snowflake": DatabaseType.SNOWFLAKE,
            "bigquery": DatabaseType.BIGQUERY,
            "databricks": DatabaseType.DATABRICKS,
        }
        return mapping.get(scheme, DatabaseType.SQLITE)
