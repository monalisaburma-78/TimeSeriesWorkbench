"""Port: hyperparameter tuning strategy."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.interfaces.model import IModel


class IHyperparameterTuner(ABC):
    """Searches a hyperparameter space to optimize a model."""

    @abstractmethod
    def tune(self, model: IModel, X: Any, y: Any | None, search_space: Any) -> IModel:
        """Return the best model found over ``search_space``."""
        raise NotImplementedError
