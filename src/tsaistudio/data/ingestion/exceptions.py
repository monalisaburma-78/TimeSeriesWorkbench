"""Ingestion-specific exceptions.

These subclass the centralized hierarchy in
:mod:`tsaistudio.infrastructure.exceptions` so callers can still catch broadly
(``DataError`` / ``ApplicationError``) while ingestion code raises precise types.
Defined locally to keep the module self-contained.
"""
from __future__ import annotations

from tsaistudio.infrastructure.exceptions import DataIngestionError, ValidationError


class UnsupportedSourceError(DataIngestionError):
    """Raised when no loader can handle the requested source."""

    default_message = "No loader is available for the requested source."


class SourceNotFoundError(DataIngestionError):
    """Raised when a file source does not exist."""

    default_message = "The data source could not be found."


class FileSizeExceededError(DataIngestionError):
    """Raised when a file exceeds the configured size ceiling."""

    default_message = "The file exceeds the maximum allowed size."


class ReaderError(DataIngestionError):
    """Raised when the underlying pandas/SQL reader fails."""

    default_message = "Failed to read the data source."


class MissingDependencyError(DataIngestionError):
    """Raised when an optional reader dependency is not installed."""

    default_message = "A required reader dependency is not installed."


# --- Validation-flavoured ingestion errors (also catchable as ValidationError) --
class EmptyDatasetError(ValidationError):
    """Raised when a source yields zero rows or zero columns."""

    default_message = "The loaded dataset is empty."


class DuplicateColumnsError(ValidationError):
    """Raised when duplicate column names are found under a strict policy."""

    default_message = "The dataset contains duplicate column names."


class MissingTargetColumnError(ValidationError):
    """Raised when a requested target column is absent from the dataset."""

    default_message = "The requested target column is not present in the dataset."


class SchemaValidationError(ValidationError):
    """Raised when the dataset fails basic schema validation."""

    default_message = "The dataset failed basic schema validation."
