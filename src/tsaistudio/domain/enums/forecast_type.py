"""Forecast-type enumeration describing the shape of a forecasting request."""
from __future__ import annotations

from enum import Enum


class ForecastType(str, Enum):
    """The kind of forecast a model produces."""

    #: A single future value / horizon step.
    POINT = "point"
    #: Point forecast plus prediction intervals (uncertainty bounds).
    PROBABILISTIC = "probabilistic"
    #: Full predictive distribution / quantiles.
    QUANTILE = "quantile"


class ForecastStrategy(str, Enum):
    """How a multi-step-ahead forecast is generated."""

    #: Predict each future step independently.
    DIRECT = "direct"
    #: Feed predictions back as inputs for subsequent steps.
    RECURSIVE = "recursive"
    #: Predict the whole horizon vector at once.
    MULTI_OUTPUT = "multi_output"
