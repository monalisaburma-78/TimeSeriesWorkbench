"""Port: the SQL transformation engine (implemented by the dbt layer).

The application layer depends only on this abstraction; whether transformations
run via dbt-core, a raw SQL executor, or an in-memory fallback is an
infrastructure detail.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ITransformationEngine(ABC):
    """Runs a declarative transformation pipeline over a source relation."""

    @abstractmethod
    def build(self, spec: Any) -> None:
        """Materialize/compile transformation artifacts from ``spec``."""
        raise NotImplementedError

    @abstractmethod
    def run(self) -> Any:
        """Execute the transformation pipeline and return the output handle."""
        raise NotImplementedError

    @abstractmethod
    def test(self) -> Any:
        """Run data tests over the transformed outputs."""
        raise NotImplementedError
