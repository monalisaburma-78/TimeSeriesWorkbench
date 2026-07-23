"""Ingestion-time validation.

Basic, source-agnostic checks applied while loading: file existence, file-size
ceilings, non-empty frames, duplicate-column policy, and optional target-column
presence. This is deliberately *shallow* — deep dataset validation is the
separate Data Validation module's responsibility.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tsaistudio.data.ingestion.exceptions import (
    DuplicateColumnsError,
    EmptyDatasetError,
    FileSizeExceededError,
    MissingTargetColumnError,
    SchemaValidationError,
    SourceNotFoundError,
)
from tsaistudio.infrastructure.logging import get_logger

if TYPE_CHECKING:
    import pandas as pd

_logger = get_logger(__name__)

_BYTES_PER_MB = 1024 * 1024


class IngestionValidator:
    """Stateless collection of ingestion validation checks."""

    @staticmethod
    def validate_file_exists(path: str | Path) -> Path:
        """Return the resolved path if it is an existing file, else raise.

        Raises:
            SourceNotFoundError: If ``path`` is missing or not a file.
        """
        p = Path(path).expanduser()
        if not p.is_file():
            raise SourceNotFoundError(f"No file found at {p}.", path=str(p))
        return p

    @staticmethod
    def validate_file_size(path: str | Path, max_file_size_mb: float | None) -> None:
        """Raise when ``path`` exceeds ``max_file_size_mb`` (no-op when ``None``).

        Raises:
            FileSizeExceededError: If the ceiling is exceeded.
        """
        if max_file_size_mb is None:
            return
        size_bytes = Path(path).stat().st_size
        limit_bytes = max_file_size_mb * _BYTES_PER_MB
        if size_bytes > limit_bytes:
            raise FileSizeExceededError(
                f"File is {size_bytes / _BYTES_PER_MB:.1f} MB, "
                f"exceeding the {max_file_size_mb:.1f} MB limit.",
                path=str(path),
                size_bytes=size_bytes,
                max_file_size_mb=max_file_size_mb,
            )

    @staticmethod
    def validate_not_empty(df: "pd.DataFrame") -> None:
        """Raise when the frame has no rows or no columns.

        Raises:
            EmptyDatasetError: If the dataset is empty.
        """
        if df.shape[0] == 0 or df.shape[1] == 0:
            raise EmptyDatasetError(
                f"Loaded dataset is empty (shape={df.shape}).",
                shape=tuple(df.shape),
            )

    @staticmethod
    def validate_schema(df: "pd.DataFrame") -> None:
        """Basic schema sanity checks (column names present and stringifiable).

        Raises:
            SchemaValidationError: If a structural problem is detected.
        """
        if df.columns.isnull().any():
            raise SchemaValidationError("Dataset contains unnamed (null) columns.")

    _VALID_DUPLICATE_POLICIES: frozenset[str] = frozenset({"error", "warn", "ignore"})

    @staticmethod
    def handle_duplicate_columns(
        duplicate_columns: tuple[str, ...],
        policy: str,
    ) -> None:
        """Apply the configured duplicate-column ``policy``.

        Args:
            duplicate_columns: Names detected as duplicated.
            policy: ``"error"`` raises, ``"warn"`` logs, ``"ignore"`` is silent.

        Raises:
            ValueError: If ``policy`` is not one of the accepted values.
            DuplicateColumnsError: When ``policy == "error"`` and duplicates exist.
        """
        valid = {"error", "warn", "ignore"}
        if policy not in valid:
            raise ValueError(
                f"Invalid on_duplicate_columns policy {policy!r}. "
                f"Must be one of: {sorted(valid)}."
            )
        if not duplicate_columns:
            return
        if policy == "error":
            raise DuplicateColumnsError(
                f"Duplicate columns found: {list(duplicate_columns)}.",
                duplicate_columns=list(duplicate_columns),
            )
        if policy == "warn":
            _logger.warning("Duplicate columns detected: %s", list(duplicate_columns))

    @staticmethod
    def validate_target_column(df: "pd.DataFrame", target_column: str | None) -> None:
        """Optionally verify that ``target_column`` exists in the frame.

        Raises:
            MissingTargetColumnError: If a target is requested but absent.
        """
        if target_column is None:
            return
        if target_column not in df.columns:
            raise MissingTargetColumnError(
                f"Target column {target_column!r} is not present.",
                target_column=target_column,
                available_columns=[str(c) for c in df.columns],
            )
