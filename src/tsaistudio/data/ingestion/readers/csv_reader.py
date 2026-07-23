"""CSV loader."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tsaistudio.data.ingestion.base_loader import FileDataLoader
from tsaistudio.data.ingestion.inspection import detect_encoding
from tsaistudio.data.ingestion.models import IngestionRequest
from tsaistudio.domain.enums import FileFormat

if TYPE_CHECKING:
    import pandas as pd


class CSVLoader(FileDataLoader):
    """Loads delimited text files (``.csv``) via :func:`pandas.read_csv`.

    Encoding is auto-detected when not supplied in ``request.options``. Any other
    pandas ``read_csv`` keyword (``sep``, ``parse_dates``, ``dtype``, ...) may be
    passed through ``request.options``.
    """

    supported_formats: tuple[FileFormat, ...] = (FileFormat.CSV,)

    def _resolve_encoding(self, request: IngestionRequest) -> str | None:
        encoding = request.options.get("encoding")
        if encoding:
            return str(encoding)
        if request.path is not None:
            return detect_encoding(request.path)
        return None

    def _read_file(self, path: Path, request: IngestionRequest) -> "pd.DataFrame":
        import pandas as pd

        options = dict(request.options)
        options.setdefault("encoding", self._resolve_encoding(request))
        return pd.read_csv(path, **options)
