"""Persistence-specific exception hierarchy.

These subclass the centralized roots (:class:`DatabaseError`,
:class:`RepositoryError`) so callers can catch at either level. Every exception
carries structured context through the ``**context`` kwargs.
"""
from __future__ import annotations

from tsaistudio.infrastructure.exceptions import DatabaseError, RepositoryError


class DatabaseConnectionError(DatabaseError):
    """Raised when a database connection cannot be established or is lost."""

    default_message = "Failed to connect to the database."


class ConstraintViolationError(DatabaseError):
    """Raised when an INSERT/UPDATE violates a database constraint (unique, FK, …)."""

    default_message = "A database constraint was violated."


class TransactionError(DatabaseError):
    """Raised when a transaction cannot be committed or rolled back cleanly."""

    default_message = "A database transaction failed."


class RecordNotFoundError(RepositoryError):
    """Raised when a requested record does not exist in the database."""

    default_message = "The requested record was not found."


class InvalidDatabaseStateError(DatabaseError):
    """Raised when the database is in an unexpected or unusable state."""

    default_message = "The database is in an invalid state."


class BulkInsertError(RepositoryError):
    """Raised when a batch insert only partially succeeds or fails entirely."""

    default_message = "A bulk insert operation failed."
