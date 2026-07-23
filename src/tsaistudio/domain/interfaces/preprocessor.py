"""Port: a preprocessing step (missing values, outliers, scaling, ...).

Preprocessors are plugin-based (see :mod:`tsaistudio.plugins`). A preprocessor
may optionally emit an equivalent SQL fragment so the dbt layer can push the
transformation down to the warehouse.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IPreprocessor(ABC):
    """Transforms a dataset in a fit/transform fashion."""

    @abstractmethod
    def fit(self, data: Any) -> "IPreprocessor":
        """Learn any state required from ``data``; return ``self``."""
        raise NotImplementedError

    @abstractmethod
    def transform(self, data: Any) -> Any:
        """Return a transformed copy of ``data``."""
        raise NotImplementedError

    def to_sql(self, source_relation: str) -> str | None:
        """Optionally return a SQL SELECT implementing this step.

        Return ``None`` when the step cannot be expressed in SQL. Used by the
        dbt model generator to build push-down transformations.
        """
        return None
