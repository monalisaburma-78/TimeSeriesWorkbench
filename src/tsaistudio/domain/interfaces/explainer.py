"""Port: a model-explainability plugin."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.interfaces.model import IModel


class IExplainer(ABC):
    """Produces explanations (feature importance, SHAP-like values, ...)."""

    @abstractmethod
    def explain(self, model: IModel, X: Any, **kwargs: Any) -> dict[str, Any]:
        """Return a structured explanation for ``model`` over ``X``."""
        raise NotImplementedError
