"""Port: a single stage of the unified pipeline (Chain of Responsibility)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tsaistudio.domain.enums import PipelineStage as PipelineStageEnum


class IPipelineStage(ABC):
    """One executable stage that reads and mutates a shared pipeline context."""

    #: Which logical stage this implements.
    stage: PipelineStageEnum

    @abstractmethod
    def execute(self, context: Any) -> Any:
        """Run the stage against ``context`` and return the updated context."""
        raise NotImplementedError
