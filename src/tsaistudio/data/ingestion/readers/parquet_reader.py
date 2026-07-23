"""Parquet loader."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tsaistudio.data.ingestion.base_loader import FileDataLoader
from tsaistudio.data.ingestion.exceptions import MissingDependencyError
from tsaistudio.data.ingestion.models import IngestionRequest
from tsaistudio.domain.enums import FileFormat

if TYPE_CHECKING:
    import pandas as pd


class ParquetLoader(FileDataLoader):
    """Loads Apache Parquet files (``.parquet`` / ``.pq``) via
    :func:`pandas.read_parquet`.

    Pass reader keywords (``columns``, ``engine``, ...) through
    ``request.options``. Requires ``pyarrow`` (or ``fastparquet``).
    """

    supported_formats: tuple[FileFormat, ...] = (FileFormat.PARQUET,)

    def _read_file(self, path: Path, request: IngestionRequest) -> "pd.DataFrame":
        import pandas as pd

        try:
            return pd.read_parquet(path, **dict(request.options))
        except ImportError as exc:  # missing pyarrow/fastparquet
            raise MissingDependencyError(
                "Reading Parquet files requires 'pyarrow' or 'fastparquet'.",
                cause=exc,
                path=str(path),
            ) from exc
