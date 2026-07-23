"""DatabaseManager — owns the SQLAlchemy engine lifecycle.

Responsibilities:
- Create the :class:`~sqlalchemy.engine.Engine` from config.
- Run ``CREATE TABLE IF NOT EXISTS`` for all ORM models on startup.
- Provide a health check (ping query).
- Dispose the engine on shutdown.

SQLite-specific handling:
- ``check_same_thread=False`` is injected so SQLite can be used from any
  thread (the session-per-request pattern keeps it safe).
- ``pool_size`` / ``max_overflow`` are omitted for SQLite because its default
  ``pysqlite`` dialect uses a :class:`~sqlalchemy.pool.StaticPool` / NullPool.
  Those kwargs are passed only for PostgreSQL and other pooled backends.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import StaticPool

from tsaistudio.infrastructure.logging import get_logger
from tsaistudio.infrastructure.persistence.exceptions import (
    DatabaseConnectionError,
    InvalidDatabaseStateError,
)
from tsaistudio.infrastructure.persistence.models import Base

if TYPE_CHECKING:
    from tsaistudio.infrastructure.config import DatabaseConfig

_logger = get_logger(__name__)

#: SQLite backend identifier as reported by SQLAlchemy.
_SQLITE_BACKEND = "sqlite"


class DatabaseManager:
    """Manages the SQLAlchemy engine, schema initialization, and teardown.

    Args:
        config: Database configuration (URL, pool settings, echo flag, …).

    Example::

        db = DatabaseManager(config.database)
        db.initialize()          # creates tables, validates connection
        db.health_check()        # True / False
        # … use session_manager to open sessions …
        db.dispose()             # graceful shutdown
    """

    def __init__(self, config: "DatabaseConfig") -> None:
        self._config = config
        self._engine: Engine | None = None

    # -- Lifecycle ---------------------------------------------------------- #
    def initialize(self) -> None:
        """Create the engine, enable FK support (SQLite), and create tables.

        Raises:
            DatabaseConnectionError: If the engine cannot connect to the DB.
            InvalidDatabaseStateError: If table creation fails.
        """
        _logger.info("Initializing database: %s", self._safe_url())
        try:
            self._engine = self._create_engine()
            self._configure_sqlite_pragma(self._engine)
            self._create_tables()
        except OperationalError as exc:
            raise DatabaseConnectionError(
                f"Cannot connect to database at {self._safe_url()}.",
                cause=exc,
                url=self._safe_url(),
            ) from exc
        except Exception as exc:
            raise InvalidDatabaseStateError(
                "Database initialization failed.",
                cause=exc,
            ) from exc
        _logger.info("Database initialized — all tables ready.")

    def dispose(self) -> None:
        """Dispose the connection pool and release all resources."""
        if self._engine is not None:
            _logger.info("Disposing database engine.")
            self._engine.dispose()
            self._engine = None

    # -- Health check ------------------------------------------------------- #
    def health_check(self) -> bool:
        """Return ``True`` when the database responds to a ping, ``False`` otherwise."""
        if self._engine is None:
            _logger.warning("health_check called before initialize(); returning False.")
            return False
        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            _logger.exception("Database health check failed.")
            return False

    # -- Property ----------------------------------------------------------- #
    @property
    def engine(self) -> Engine:
        """The SQLAlchemy :class:`~sqlalchemy.engine.Engine`.

        Raises:
            InvalidDatabaseStateError: If :meth:`initialize` has not been called.
        """
        if self._engine is None:
            raise InvalidDatabaseStateError(
                "DatabaseManager has not been initialized. Call initialize() first."
            )
        return self._engine

    @property
    def is_initialized(self) -> bool:
        """Return whether the engine has been created."""
        return self._engine is not None

    # -- Private helpers ---------------------------------------------------- #
    def _create_engine(self) -> Engine:
        """Build a dialect-aware SQLAlchemy engine from config."""
        url = self._config.url
        is_sqlite = url.split(":", 1)[0].split("+", 1)[0].lower() == _SQLITE_BACKEND
        is_memory = ":memory:" in url

        if is_sqlite:
            connect_args: dict = {"check_same_thread": False}
            if is_memory:
                # In-memory SQLite: use StaticPool so the same connection is
                # reused across threads (critical for tests).
                return create_engine(
                    url,
                    echo=self._config.echo,
                    connect_args=connect_args,
                    poolclass=StaticPool,
                )
            return create_engine(url, echo=self._config.echo, connect_args=connect_args)

        # Pooled backends (PostgreSQL, MySQL, etc.)
        return create_engine(
            url,
            echo=self._config.echo,
            pool_size=self._config.pool_size,
            max_overflow=self._config.max_overflow,
            pool_timeout=self._config.pool_timeout_seconds,
            connect_args={"connect_timeout": self._config.connect_timeout_seconds},
        )

    @staticmethod
    def _configure_sqlite_pragma(engine: Engine) -> None:
        """Enable foreign-key enforcement for SQLite on every new connection."""
        if engine.dialect.name != _SQLITE_BACKEND:
            return

        @event.listens_for(engine, "connect")
        def _on_connect(dbapi_connection, connection_record):  # type: ignore[no-untyped-def]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    def _create_tables(self) -> None:
        """Run ``CREATE TABLE IF NOT EXISTS`` for all registered models."""
        if self._engine is None:
            raise InvalidDatabaseStateError(
                "Cannot create tables: engine has not been initialized."
            )
        Base.metadata.create_all(self._engine)

    def _safe_url(self) -> str:
        """Return the DB URL with any password masked."""
        try:
            from sqlalchemy.engine import make_url

            return make_url(self._config.url).render_as_string(hide_password=True)
        except Exception:
            return "<invalid-url>"
