"""SQLite loader.

Specializes the generic SQLAlchemy loader for local SQLite databases, adding the
convenience of pointing directly at a ``.db`` file path (no URL required).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tsaistudio.data.ingestion.base_loader import SqlDataLoader
from tsaistudio.data.ingestion.exceptions import UnsupportedSourceError
from tsaistudio.data.ingestion.models import IngestionRequest

#: File extensions recognized as SQLite database files.
_SQLITE_EXTENSIONS = {".db", ".sqlite", ".sqlite3", ".db3"}


class SQLiteLoader(SqlDataLoader):
    """Loads a table or query result from a SQLite database.

    Accepts either a SQLAlchemy ``sqlite://`` URL / ``engine`` **or** a direct
    filesystem ``path`` to a ``.db``/``.sqlite`` file. In all cases provide either
    ``query`` or ``table`` on the :class:`IngestionRequest`.
    """

    def supports(self, request: IngestionRequest) -> bool:
        if request.is_sql and self._backend_name(request) == "sqlite":
            return True
        return (
            request.path is not None
            and Path(request.path).suffix.lower() in _SQLITE_EXTENSIONS
        )

    def _accepts_backend(self, backend: str) -> bool:
        return backend == "sqlite"

    def _validate_request(self, request: IngestionRequest) -> None:
        if not (request.is_sql or request.path is not None):
            raise UnsupportedSourceError(
                "SQLiteLoader requires a 'connection', 'engine' or a file 'path'."
            )
        if not request.query and not request.table:
            raise UnsupportedSourceError(
                "A SQLite request requires either 'query' or 'table'."
            )

    def _effective_connection(self, request: IngestionRequest) -> str | None:
        """Return the SQLAlchemy URL, deriving one from a file path if needed."""
        if request.connection:
            return request.connection
        if request.path is not None:
            return f"sqlite:///{Path(request.path).expanduser().resolve()}"
        return None

    def _get_engine(self, request: IngestionRequest) -> tuple[Any, bool]:
        if request.engine is not None:
            return request.engine, False
        from sqlalchemy import create_engine

        return create_engine(self._effective_connection(request)), True

    def _safe_location(self, request: IngestionRequest) -> str:  # type: ignore[override]
        if request.path is not None and not request.connection and request.engine is None:
            return str(Path(request.path).expanduser().resolve())
        return SqlDataLoader._safe_location(request)
