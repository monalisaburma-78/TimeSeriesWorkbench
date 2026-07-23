"""Port: an evaluation metric plugin."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.value_objects import MetricResult


class IEvaluationMetric(ABC):
    """Computes a single metric from ground truth and predictions."""

    #: Stable identifier, e.g. ``"rmse"``.
    name: str = "metric"

    @abstractmethod
    def compute(self, y_true: Any, y_pred: Any, **kwargs: Any) -> MetricResult:
        """Return the metric result for the given arrays."""
        raise NotImplementedError
