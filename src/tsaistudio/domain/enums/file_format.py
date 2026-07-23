"""Supported file formats for ingestion/export."""
from __future__ import annotations

from enum import Enum


class FileFormat(str, Enum):
    """File formats the ingestion layer can read (and the export layer write)."""

    CSV = "csv"
    XLSX = "xlsx"
    XLS = "xls"
    PARQUET = "parquet"
