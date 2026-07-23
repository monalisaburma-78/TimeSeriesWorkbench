"""Enumeration of outlier detection/handling strategies.

Identifiers only — detection algorithms are implemented later as preprocessing
plugins in :mod:`tsaistudio.preprocessing.outliers`.
"""
from __future__ import annotations

from enum import Enum


class OutlierDetectionMethod(str, Enum):
    """Methods an outlier-detection plugin may implement."""

    Z_SCORE = "z_score"
    MODIFIED_Z_SCORE = "modified_z_score"
    IQR = "iqr"
    ISOLATION_FOREST = "isolation_forest"
    LOCAL_OUTLIER_FACTOR = "local_outlier_factor"
    DBSCAN = "dbscan"
    SEASONAL_DECOMPOSITION = "seasonal_decomposition"
    ROLLING_STATISTICS = "rolling_statistics"


class OutlierTreatment(str, Enum):
    """What to do once an outlier is detected."""

    REMOVE = "remove"
    CLIP = "clip"
    IMPUTE = "impute"
    FLAG_ONLY = "flag_only"
