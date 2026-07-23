"""ModelSpec entity: a declarative description of a model to train."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tsaistudio.domain.enums import TaskType


@dataclass(slots=True)
class ModelSpec:
    """Declarative specification of a model and its hyperparameters.

    This is what the UI produces and the :class:`ModelEngine` consumes. It never
    references a concrete library — the plugin registry resolves ``plugin_id`` to
    an actual implementation.
    """

    task_type: TaskType
    plugin_id: str
    hyperparameters: dict[str, Any] = field(default_factory=dict)
