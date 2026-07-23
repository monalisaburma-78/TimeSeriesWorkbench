"""Centralized, non-enum constants.

Enumerated vocabularies live in :mod:`tsaistudio.domain.enums`. This module holds
the remaining fixed values (names, extensions, defaults) so magic strings never
appear inline in business code.
"""
from __future__ import annotations

from typing import Final

from tsaistudio.domain.enums import FileFormat

# --------------------------------------------------------------------------- #
# Application metadata
# --------------------------------------------------------------------------- #
APP_NAME: Final[str] = "TimeSeriesAIStudio"
APP_VERSION: Final[str] = "0.1.0"

#: setuptools entry-point group third-party plugins advertise under.
PLUGIN_ENTRY_POINT_GROUP: Final[str] = "tsaistudio.plugins"

# --------------------------------------------------------------------------- #
# File handling
# --------------------------------------------------------------------------- #
#: Canonical file extension for each supported :class:`FileFormat`.
FILE_FORMAT_EXTENSIONS: Final[dict[FileFormat, tuple[str, ...]]] = {
    FileFormat.CSV: (".csv",),
    FileFormat.XLSX: (".xlsx",),
    FileFormat.XLS: (".xls",),
    FileFormat.PARQUET: (".parquet", ".pq"),
}

#: Reverse lookup: lowercase extension -> :class:`FileFormat`.
EXTENSION_TO_FILE_FORMAT: Final[dict[str, FileFormat]] = {
    ext: fmt for fmt, exts in FILE_FORMAT_EXTENSIONS.items() for ext in exts
}

DEFAULT_ENCODING: Final[str] = "utf-8"
DEFAULT_CSV_DELIMITER: Final[str] = ","

# --------------------------------------------------------------------------- #
# Filesystem layout (folder names relative to project root)
# --------------------------------------------------------------------------- #
DIR_OUTPUTS: Final[str] = "outputs"
DIR_MODELS: Final[str] = "models"
DIR_LOGS: Final[str] = "logs"
DIR_DATA: Final[str] = "sample_datasets"
DIR_DBT_PROJECT: Final[str] = "dbt_project"
DIR_CONFIGS: Final[str] = "configs"

# --------------------------------------------------------------------------- #
# Sensible defaults (mirrored by config models; kept here for non-config callers)
# --------------------------------------------------------------------------- #
DEFAULT_RANDOM_SEED: Final[int] = 42
DEFAULT_TEST_SIZE: Final[float] = 0.2
DEFAULT_CV_FOLDS: Final[int] = 5
