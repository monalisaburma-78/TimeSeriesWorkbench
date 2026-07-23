"""Generic SQLAlchemy loader.

Reads from any database reachable through a SQLAlchemy URL or a pre-built
``Engine``. This is the catch-all SQL loader; :class:`SQLiteLoader` specializes
it for local SQLite files.
"""
from __future__ import annotations

from tsaistudio.data.ingestion.base_loader import SqlDataLoader


class SQLAlchemyLoader(SqlDataLoader):
    """Loads a table or query result from any SQLAlchemy-supported backend.

    Provide either ``connection`` (a SQLAlchemy URL such as
    ``postgresql+psycopg://user:pass@host/db``) or a pre-built ``engine``, plus
    either ``query`` or ``table`` on the :class:`IngestionRequest`.
    """

    def _accepts_backend(self, backend: str) -> bool:
        # Generic loader: handle any resolvable backend.
        return bool(backend)
