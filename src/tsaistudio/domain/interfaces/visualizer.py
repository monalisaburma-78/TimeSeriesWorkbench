"""Port: a visualization plugin returning a renderable figure object."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IVisualizer(ABC):
    """Builds a figure (e.g. a Plotly ``Figure``) from inputs."""

    @abstractmethod
    def render(self, *args: Any, **kwargs: Any) -> Any:
        """Return a renderable figure object."""
        raise NotImplementedError
