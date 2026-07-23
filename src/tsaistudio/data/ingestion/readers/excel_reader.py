"""Excel loader (.xlsx / .xls)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tsaistudio.data.ingestion.base_loader import FileDataLoader
from tsaistudio.data.ingestion.exceptions import MissingDependencyError
from tsaistudio.data.ingestion.models import IngestionRequest
from tsaistudio.domain.enums import FileFormat

if TYPE_CHECKING:
    import pandas as pd


class ExcelLoader(FileDataLoader):
    """Loads spreadsheet files (``.xlsx`` / ``.xls``) via :func:`pandas.read_excel`.

    By default the first sheet is read; pass ``sheet_name`` (and any other
    ``read_excel`` keyword) through ``request.options``.

    Requires the appropriate engine: ``openpyxl`` for ``.xlsx`` and ``xlrd`` for
    legacy ``.xls`` files.
    """

    supported_formats: tuple[FileFormat, ...] = (FileFormat.XLSX, FileFormat.XLS)

    def _read_file(self, path: Path, request: IngestionRequest) -> "pd.DataFrame":
        import pandas as pd

        options = dict(request.options)
        options.setdefault("sheet_name", 0)  # single DataFrame from the first sheet
        try:
            return pd.read_excel(path, **options)
        except ImportError as exc:  # missing openpyxl/xlrd
            raise MissingDependencyError(
                "Reading Excel files requires 'openpyxl' (.xlsx) or 'xlrd' (.xls).",
                cause=exc,
                path=str(path),
            ) from exc
