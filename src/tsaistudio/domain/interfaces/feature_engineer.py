"""Port: derive new features (lags, rolling windows, calendar features, ...)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IFeatureEngineer(ABC):
    """Generates engineered features from a dataset."""

    @abstractmethod
    def generate(self, data: Any) -> Any:
        """Return ``data`` augmented with engineered features."""
        raise NotImplementedError

    def to_sql(self, source_relation: str) -> str | None:
        """Optionally return a SQL SELECT implementing the feature step."""
        return None
