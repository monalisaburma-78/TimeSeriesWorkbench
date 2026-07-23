"""Dataset entity: metadata describing an ingested/transformed dataset."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from tsaistudio.domain.enums import DataSourceType


@dataclass(slots=True)
class Dataset:
    """Metadata describing a dataset flowing through the pipeline.

    The entity intentionally holds *metadata only* — the actual tabular data is
    referenced via ``location`` (e.g. a SQLite table or Parquet path) so that the
    domain layer never depends on pandas/pyarrow.

    TODO: extend with schema reference, row/column counts and lineage.
    """

    name: str
    source_type: DataSourceType
    location: str  # table name, file path or URI
    id: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)
