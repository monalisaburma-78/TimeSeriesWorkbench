"""Enumeration of missing-value handling strategies.

These are *identifiers only* — the actual imputation algorithms are implemented
later as preprocessing plugins. This enum exists so the UI and configuration can
reference strategies before any are implemented.
"""
from __future__ import annotations

from enum import Enum


class MissingValueStrategy(str, Enum):
    """Strategies a missing-value plugin may implement.

    .. note::
        No algorithm is implemented here. See
        :mod:`tsaistudio.preprocessing.missing_values`.
    """

    DROP = "drop"
    FORWARD_FILL = "forward_fill"
    BACKWARD_FILL = "backward_fill"
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    CONSTANT = "constant"
    LINEAR_INTERPOLATION = "linear_interpolation"
    TIME_INTERPOLATION = "time_interpolation"
    SPLINE_INTERPOLATION = "spline_interpolation"
    KNN = "knn"
    MODEL_BASED = "model_based"
