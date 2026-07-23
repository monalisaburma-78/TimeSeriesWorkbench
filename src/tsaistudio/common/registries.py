"""Named, process-wide registries for the platform's extensible capabilities.

These are the concrete :class:`~tsaistudio.common.registry.Registry` instances
future modules populate. **Nothing is registered here yet** — registration
happens in each capability's own module (or via plugin discovery) during later
milestones.

Keys are stable string identifiers; values are typically classes or factories.
"""
from __future__ import annotations

from typing import Any

from tsaistudio.common.registry import Registry

#: Model plugins (forecasting / regression / classification / anomaly detection).
MODEL_REGISTRY: Registry[type[Any]] = Registry("models")

#: Preprocessing engines/strategies (missing values, outliers, scaling, ...).
PREPROCESSING_REGISTRY: Registry[type[Any]] = Registry("preprocessing")

#: Feature-engineering methods (lags, rolling windows, calendar features, ...).
FEATURE_ENGINEERING_REGISTRY: Registry[type[Any]] = Registry("feature_engineering")

#: Evaluation metrics.
METRIC_REGISTRY: Registry[type[Any]] = Registry("metrics")

#: Visualization components.
VISUALIZATION_REGISTRY: Registry[type[Any]] = Registry("visualizations")

#: Explainability methods.
EXPLAINABILITY_REGISTRY: Registry[type[Any]] = Registry("explainability")

#: Report generators.
REPORT_REGISTRY: Registry[type[Any]] = Registry("reports")

#: Exporters.
EXPORTER_REGISTRY: Registry[type[Any]] = Registry("exporters")


#: Convenience lookup of every named registry by its logical name.
ALL_REGISTRIES: dict[str, Registry[type[Any]]] = {
    r.name: r
    for r in (
        MODEL_REGISTRY,
        PREPROCESSING_REGISTRY,
        FEATURE_ENGINEERING_REGISTRY,
        METRIC_REGISTRY,
        VISUALIZATION_REGISTRY,
        EXPLAINABILITY_REGISTRY,
        REPORT_REGISTRY,
        EXPORTER_REGISTRY,
    )
}

# NOTE: The plugin *system* (tsaistudio.plugins) has its own PluginRegistry keyed
# by PluginMetadata. These named registries are the lightweight, capability-
# specific lookups used internally by the factories in
# tsaistudio.common.factories. A later milestone will reconcile plugin discovery
# so registering a plugin also populates the relevant registry above.
