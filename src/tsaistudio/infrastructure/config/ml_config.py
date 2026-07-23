"""Machine-learning configuration (defaults for the ML layer).

Settings only — no training logic. The ML engine and tuner read these defaults;
the UI can override them per project/run.
"""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from tsaistudio.domain.enums import TaskType
from tsaistudio.infrastructure.config.environment import PROJECT_ROOT


class MLConfig(BaseModel):
    """Default machine-learning settings."""

    default_task: TaskType = Field(default=TaskType.FORECASTING)
    random_seed: int = Field(default=42, description="Global RNG seed for reproducibility.")

    # Cross-validation / splitting
    cv_folds: int = Field(default=5, ge=2, description="Number of CV folds.")
    test_size: float = Field(default=0.2, gt=0.0, lt=1.0, description="Hold-out fraction.")

    # Hyperparameter tuning budget
    tuning_enabled: bool = Field(default=False)
    tuning_max_trials: int = Field(default=50, ge=1)
    tuning_timeout_seconds: int | None = Field(default=None, description="None = no time limit.")

    # Artifacts
    models_dir: Path = Field(default=PROJECT_ROOT / "models")
    n_jobs: int = Field(default=-1, description="Parallelism for fit/tune (-1 = all cores).")
