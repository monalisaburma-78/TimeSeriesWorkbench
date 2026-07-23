"""Model-family enumeration (the algorithm backends the ML layer can wrap)."""
from __future__ import annotations

from enum import Enum


class ModelType(str, Enum):
    """High-level model families the platform intends to support.

    This is a *discovery/UI* categorization only. Concrete algorithms are
    provided by model plugins (see :mod:`tsaistudio.plugins`); adding a new
    algorithm does not require changing this enum unless it introduces a genuinely
    new family.
    """

    # Statistical / classical time-series
    NAIVE = "naive"
    ARIMA = "arima"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    PROPHET = "prophet"
    STATSFORECAST = "statsforecast"

    # Gradient-boosted trees
    XGBOOST = "xgboost"
    LIGHTGBM = "lightgbm"
    CATBOOST = "catboost"

    # Generic scikit-learn estimators
    SKLEARN = "sklearn"

    # Deep learning (TensorFlow/Keras)
    KERAS = "keras"

    # Fallback for user/third-party plugins that don't fit a family above
    CUSTOM = "custom"
