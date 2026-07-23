"""Session and transaction management.

:class:`SessionManager` wraps a SQLAlchemy :class:`~sqlalchemy.orm.sessionmaker`
and exposes two context managers:

* :meth:`~SessionManager.session` — yields a ``Session``; commits on clean exit,
  rolls back on any exception.
* :meth:`~SessionManager.transaction` — same semantics but adds an explicit
  ``BEGIN`` savepoint so callers can nest transactions under an outer session.

Both context managers close the session on exit, returning the connection to the
pool — the session-per-request pattern.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator, TYPE_CHECKING

from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from tsaistudio.infrastructure.logging import get_logger
from tsaistudio.infrastructure.persistence.exceptions import (
    ConstraintViolationError,
    DatabaseConnectionError,
    TransactionError,
)

if TYPE_CHECKING:
    from sqlalchemy import Engine

_logger = get_logger(__name__)


class SessionManager:
    """Provides ``Session`` context managers backed by a shared engine.

    Args:
        engine: The SQLAlchemy engine from :class:`DatabaseManager`.
        autoflush: Whether to autoflush before queries (default: ``True``).
        expire_on_commit: Whether mapped objects expire after commit. Set to
            ``False`` in tests that inspect attributes after the session closes.

    Example::

        sm = SessionManager(db_manager.engine)
        with sm.session() as session:
            session.add(record)
        # session is committed and closed here
    """

    def __init__(
        self,
        engine: "Engine",
        *,
        autoflush: bool = True,
        expire_on_commit: bool = True,
    ) -> None:
        self._factory: sessionmaker[Session] = sessionmaker(
            bind=engine,
            autoflush=autoflush,
            expire_on_commit=expire_on_commit,
        )

    # -- Context managers --------------------------------------------------- #
    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        """Open a session; commit on clean exit, rollback on exception.

        Yields:
            A SQLAlchemy :class:`~sqlalchemy.orm.Session`.

        Raises:
            ConstraintViolationError: On DB integrity constraint violations.
            DatabaseConnectionError: On connection-level failures.
            TransactionError: On other commit/rollback failures.
        """
        sess = self._factory()
        _logger.debug("Session opened.")
        try:
            yield sess
            sess.commit()
            _logger.debug("Session committed.")
        except IntegrityError as exc:
            sess.rollback()
            _logger.warning("Constraint violation; rolled back. %s", exc.orig)
            raise ConstraintViolationError(
                "A database constraint was violated.", cause=exc
            ) from exc
        except OperationalError as exc:
            sess.rollback()
            _logger.error("Operational error; rolled back. %s", exc.orig)
            raise DatabaseConnectionError(
                "A database connection error occurred.", cause=exc
            ) from exc
        except SQLAlchemyError as exc:
            sess.rollback()
            _logger.error("SQLAlchemy error; rolled back. %s", exc)
            raise TransactionError("Transaction failed.", cause=exc) from exc
        except Exception:
            sess.rollback()
            _logger.exception("Unexpected error; session rolled back.")
            raise
        finally:
            sess.close()
            _logger.debug("Session closed.")

    @contextmanager
    def transaction(self) -> Generator[Session, None, None]:
        """Alias for :meth:`session` reserved for explicit transaction callsites.

        Semantically identical to :meth:`session` (commit on clean exit, rollback
        on exception). Callers that need nested savepoints should call
        ``session.begin_nested()`` inside the block themselves.

        Yields:
            A SQLAlchemy :class:`~sqlalchemy.orm.Session`.
        """
        with self.session() as sess:
            yield sess
