"""Environment configuration (deployment environment + base filesystem paths)."""
from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

#: Repository root: .../src/tsaistudio/infrastructure/config/environment.py -> parents[4]
PROJECT_ROOT: Path = Path(__file__).resolve().parents[4]


class Environment(str, Enum):
    """Named deployment environments."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class EnvironmentConfig(BaseModel):
    """Deployment environment and the canonical project directory layout.

    All paths default to folders inside the repository so the app runs
    out-of-the-box locally. Override any of them via environment variables or a
    config file.
    """

    environment: Environment = Field(
        default=Environment.LOCAL,
        description="Active deployment environment.",
    )
    debug: bool = Field(default=False, description="Enable verbose/debug behaviour.")

    project_root: Path = Field(default=PROJECT_ROOT)
    data_dir: Path = Field(default=PROJECT_ROOT / "sample_datasets")
    models_dir: Path = Field(default=PROJECT_ROOT / "models")
    outputs_dir: Path = Field(default=PROJECT_ROOT / "outputs")
    logs_dir: Path = Field(default=PROJECT_ROOT / "logs")
    assets_dir: Path = Field(default=PROJECT_ROOT / "assets")

    @property
    def is_production(self) -> bool:
        """Return ``True`` when running in the production environment."""
        return self.environment is Environment.PRODUCTION

    def ensure_directories(self) -> None:
        """Create the writable runtime directories if they do not exist.

        TODO: called by the composition root during app bootstrap.
        """
        for path in (self.models_dir, self.outputs_dir, self.logs_dir):
            path.mkdir(parents=True, exist_ok=True)
