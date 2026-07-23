"""Project entity: a unit of work with its datasets, models and settings."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class Project:
    """Top-level container for a user's work.

    TODO: link datasets, model runs, and configuration snapshots.
    """

    name: str
    id: str | None = None
    description: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    settings: dict[str, Any] = field(default_factory=dict)
