"""dbt configuration for the transformation layer.

Holds only *settings*. The dbt layer (:mod:`tsaistudio.dbt_layer`) reads these to
render profiles and invoke dbt — the user never sees any of this.
"""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from tsaistudio.infrastructure.config.environment import PROJECT_ROOT


class DbtConfig(BaseModel):
    """Settings that locate and drive the managed dbt project."""

    project_dir: Path = Field(
        default=PROJECT_ROOT / "dbt_project",
        description="Path to the managed dbt project.",
    )
    profiles_dir: Path = Field(
        default=PROJECT_ROOT / "dbt_project",
        description="Directory where the generated profiles.yml is written.",
    )
    target: str = Field(default="local", description="dbt output/target name to run against.")
    threads: int = Field(default=1, ge=1, description="dbt threads.")
    full_refresh: bool = Field(default=False, description="Force full-refresh materializations.")
    fail_fast: bool = Field(default=True, description="Abort the run on the first failure.")
