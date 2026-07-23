"""Dataset inspection helpers.

Automatic datatype detection, datetime-column detection, frequency inference,
duplicate-column detection, schema/metadata construction, and file encoding
detection. All computation is read-only — nothing here mutates the frame or
performs preprocessing.
"""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import TYPE_CHECKING

from tsaistudio.common.constants import DEFAULT_ENCODING
from tsaistudio.data.ingestion.models import (
    ColumnSchema,
    DatasetMetadata,
    DatasetSchema,
    InferredDataType,
)
from tsaistudio.infrastructure.logging import get_logger

if TYPE_CHECKING:
    import pandas as pd

_logger = get_logger(__name__)

#: Minimum share of a sample that must parse as datetimes to treat a column as one.
_DATETIME_PARSE_THRESHOLD = 0.9
#: Number of non-null values sampled when sniffing object columns for datetimes.
_DATETIME_SAMPLE_SIZE = 200
#: Column-name hints that make a column a datetime *candidate*.
_DATETIME_NAME_HINTS = ("date", "time", "timestamp", "datetime", "ds", "period")


def detect_encoding(path: str | Path, *, sample_bytes: int = 65536) -> str:
    """Best-effort file encoding detection.

    Uses ``charset-normalizer`` then ``chardet`` when available, falling back to
    UTF-8. Only the first ``sample_bytes`` are inspected for speed.

    Args:
        path: File to inspect.
        sample_bytes: Number of leading bytes to sample.

    Returns:
        A codec name (e.g. ``"utf-8"``); never raises on detection failure.
    """
    with Path(path).open("rb") as fh:
        raw = fh.read(sample_bytes)
    if not raw:
        return DEFAULT_ENCODING
    try:  # preferred: charset-normalizer
        from charset_normalizer import from_bytes

        best = from_bytes(raw).best()
        if best and best.encoding:
            return best.encoding
    except Exception:  # pragma: no cover - optional dependency path
        pass
    try:  # fallback: chardet
        import chardet

        guess = chardet.detect(raw)
        if guess and guess.get("encoding"):
            return str(guess["encoding"])
    except Exception:  # pragma: no cover
        pass
    return DEFAULT_ENCODING


class DatasetInspector:
    """Read-only inspector that derives schema, metadata and time-series hints."""

    # -- type detection ----------------------------------------------------- #
    @staticmethod
    def infer_logical_type(series: "pd.Series") -> InferredDataType:
        """Map a pandas ``Series`` dtype to an :class:`InferredDataType`."""
        import pandas as pd

        dtype = series.dtype
        if pd.api.types.is_datetime64_any_dtype(dtype):
            return InferredDataType.DATETIME
        if pd.api.types.is_bool_dtype(dtype):
            return InferredDataType.BOOLEAN
        if pd.api.types.is_integer_dtype(dtype):
            return InferredDataType.INTEGER
        if pd.api.types.is_float_dtype(dtype):
            return InferredDataType.FLOAT
        if isinstance(dtype, pd.CategoricalDtype):
            return InferredDataType.CATEGORICAL
        if pd.api.types.is_string_dtype(dtype) or pd.api.types.is_object_dtype(dtype):
            return InferredDataType.STRING
        return InferredDataType.OTHER

    # -- datetime detection ------------------------------------------------- #
    @classmethod
    def detect_datetime_columns(
        cls,
        df: "pd.DataFrame",
        hints: list[str] | None = None,
    ) -> tuple[str, ...]:
        """Detect datetime columns.

        A column qualifies if it already has a datetime dtype, is listed in
        ``hints``, or (for object/string columns whose name looks temporal) a
        sampled parse succeeds for at least 90% of non-null values.
        """
        import pandas as pd

        detected: list[str] = []
        hint_set = set(hints or [])

        for name in df.columns:
            series = df[name]
            if pd.api.types.is_datetime64_any_dtype(series.dtype):
                detected.append(name)
                continue
            looks_temporal = name in hint_set or any(
                h in str(name).lower() for h in _DATETIME_NAME_HINTS
            )
            if not looks_temporal:
                continue
            if cls._parses_as_datetime(series):
                detected.append(name)

        return tuple(detected)

    @staticmethod
    def _parses_as_datetime(series: "pd.Series") -> bool:
        """Return whether a sampled parse of ``series`` clears the threshold."""
        import pandas as pd

        sample = series.dropna()
        if sample.empty:
            return False
        sample = sample.head(_DATETIME_SAMPLE_SIZE)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                parsed = pd.to_datetime(sample, errors="coerce")
            except Exception:  # pragma: no cover - defensive
                return False
        success_ratio = parsed.notna().mean()
        return bool(success_ratio >= _DATETIME_PARSE_THRESHOLD)

    # -- frequency inference ------------------------------------------------ #
    @staticmethod
    def infer_frequency(
        df: "pd.DataFrame",
        datetime_columns: tuple[str, ...],
    ) -> str | None:
        """Infer a pandas offset alias (e.g. ``"D"``, ``"h"``) from the primary
        datetime column, or return ``None`` when it cannot be determined.
        """
        import pandas as pd

        if not datetime_columns:
            return None
        col = datetime_columns[0]
        try:
            values = pd.to_datetime(df[col], errors="coerce").dropna().sort_values()
            unique = pd.DatetimeIndex(values.unique())
            if len(unique) < 3:
                return None
            return pd.infer_freq(unique)
        except Exception:  # pragma: no cover - inference is best-effort
            _logger.debug("Frequency inference failed for column %r", col)
            return None

    # -- duplicate columns -------------------------------------------------- #
    @staticmethod
    def find_duplicate_columns(df: "pd.DataFrame") -> tuple[str, ...]:
        """Return the names that appear more than once in ``df.columns``."""
        seen: set[str] = set()
        duplicates: list[str] = []
        for name in map(str, df.columns):
            if name in seen and name not in duplicates:
                duplicates.append(name)
            seen.add(name)
        return tuple(duplicates)

    # -- schema / metadata -------------------------------------------------- #
    @classmethod
    def build_schema(
        cls,
        df: "pd.DataFrame",
        datetime_columns: tuple[str, ...],
    ) -> DatasetSchema:
        """Construct a :class:`DatasetSchema` describing every column."""
        dt_set = set(datetime_columns)
        columns: list[ColumnSchema] = []
        for name in df.columns:
            series = df[name]
            null_count = int(series.isna().sum())
            columns.append(
                ColumnSchema(
                    name=str(name),
                    pandas_dtype=str(series.dtype),
                    inferred_type=cls.infer_logical_type(series),
                    nullable=null_count > 0,
                    null_count=null_count,
                    is_datetime=name in dt_set,
                )
            )
        return DatasetSchema(columns=tuple(columns))

    @staticmethod
    def build_metadata(
        df: "pd.DataFrame",
        duplicate_columns: tuple[str, ...],
    ) -> DatasetMetadata:
        """Compute :class:`DatasetMetadata` from the loaded frame."""
        dtype_counts: dict[str, int] = {}
        for dtype in df.dtypes:
            dtype_counts[str(dtype)] = dtype_counts.get(str(dtype), 0) + 1
        return DatasetMetadata(
            row_count=int(len(df)),
            column_count=int(df.shape[1]),
            memory_usage_bytes=int(df.memory_usage(deep=True).sum()),
            total_null_count=int(df.isna().sum().sum()),
            dtype_counts=dtype_counts,
            duplicate_columns=duplicate_columns,
        )
