"""Port: a machine-learning model plugin (task-agnostic).

A single generic contract backs forecasting, regression, classification and
anomaly detection. Concrete plugins declare which :class:`TaskType` values they
support via :attr:`supported_tasks`, so new algorithms slot in without changing
the engine (Open/Closed Principle).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.enums import TaskType


class IModel(ABC):
    """Generic fit/predict contract for every model plugin."""

    #: Task families this model supports. Override in each plugin.
    supported_tasks: tuple[TaskType, ...] = ()

    @abstractmethod
    def fit(self, X: Any, y: Any | None = None, **kwargs: Any) -> "IModel":
        """Train the model. ``y`` may be ``None`` for unsupervised tasks."""
        raise NotImplementedError

    @abstractmethod
    def predict(self, X: Any, **kwargs: Any) -> Any:
        """Return predictions/forecasts/labels/anomaly-scores for ``X``."""
        raise NotImplementedError

    def get_params(self) -> dict[str, Any]:
        """Return the model's hyperparameters (for tuning/serialization)."""
        return {}

    def set_params(self, **params: Any) -> "IModel":
        """Set hyperparameters; return ``self``."""
        return self
