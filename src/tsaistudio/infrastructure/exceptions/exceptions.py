"""Application-wide exception hierarchy.

A single root (:class:`ApplicationError`) lets callers catch everything the
application can raise, while granular subclasses enable targeted handling and
clean UI error messages.

Every exception:
    * carries a human-readable ``message``;
    * supports **exception chaining** (pass ``cause=`` or use ``raise ... from``);
    * can carry structured ``context`` for logging (:meth:`ApplicationError.to_dict`).

No control-flow logic lives here — these are pure data/typing constructs.
"""
from __future__ import annotations

from typing import Any


class ApplicationError(Exception):
    """Root of the application exception hierarchy.

    Args:
        message: Human-readable description of what went wrong.
        cause: The originating exception, if any. Stored and wired into
            ``__cause__`` so tracebacks show the full chain (equivalent to
            ``raise ApplicationError(...) from cause``).
        **context: Arbitrary structured key/values useful for logging/telemetry.

    Example:
        >>> try:
        ...     int("nope")
        ... except ValueError as exc:
        ...     raise ConfigurationError("bad port", cause=exc, key="PORT")
        ... except ConfigurationError as e:
        ...     e.context["key"]
        'PORT'
    """

    #: Default message used when none is supplied.
    default_message: str = "An application error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        cause: BaseException | None = None,
        **context: Any,
    ) -> None:
        self.message: str = message or self.default_message
        self.context: dict[str, Any] = context
        super().__init__(self.message)
        if cause is not None:
            # Wire chaining explicitly so callers may pass ``cause=`` instead of
            # the ``raise ... from`` syntax.
            self.__cause__ = cause

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation for structured logging."""
        return {
            "error": type(self).__name__,
            "message": self.message,
            "context": self.context,
            "cause": repr(self.__cause__) if self.__cause__ else None,
        }

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"{type(self).__name__}({self.message!r}, context={self.context!r})"


# --------------------------------------------------------------------------- #
# Configuration / infrastructure
# --------------------------------------------------------------------------- #
class ConfigurationError(ApplicationError):
    """Raised when configuration is missing, malformed or invalid."""

    default_message = "Invalid or missing configuration."


class DependencyInjectionError(ApplicationError):
    """Raised when a dependency cannot be resolved from the DI container."""

    default_message = "Failed to resolve a dependency."


class RegistryError(ApplicationError):
    """Raised on registry misuse (duplicate/unknown keys)."""

    default_message = "Registry operation failed."


# --------------------------------------------------------------------------- #
# Data layer
# --------------------------------------------------------------------------- #
class DataError(ApplicationError):
    """Base class for data-layer failures."""

    default_message = "A data error occurred."


class DataIngestionError(DataError):
    """Raised when a data source cannot be read."""

    default_message = "Failed to ingest data."


class ValidationError(DataError):
    """Raised when data fails validation."""

    default_message = "Data validation failed."


class ProfilingError(DataError):
    """Raised when dataset profiling fails."""

    default_message = "Dataset profiling failed."


class DatabaseError(ApplicationError):
    """Raised on database connection/query failures."""

    default_message = "A database error occurred."


class RepositoryError(ApplicationError):
    """Raised on persistence/repository failures."""

    default_message = "A repository error occurred."


# --------------------------------------------------------------------------- #
# Preprocessing / features
# --------------------------------------------------------------------------- #
class PreprocessingError(ApplicationError):
    """Raised when a preprocessing step fails."""

    default_message = "A preprocessing error occurred."


class FeatureEngineeringError(ApplicationError):
    """Raised when feature engineering fails."""

    default_message = "A feature-engineering error occurred."


# --------------------------------------------------------------------------- #
# dbt / transformation
# --------------------------------------------------------------------------- #
class DbtError(ApplicationError):
    """Base class for dbt / SQL-transformation failures."""

    default_message = "A dbt transformation error occurred."


class TransformationError(DbtError):
    """Raised when the transformation pipeline fails."""

    default_message = "The transformation pipeline failed."


class DbtExecutionError(DbtError):
    """Raised when an underlying dbt command exits non-zero."""

    default_message = "A dbt command failed."


# --------------------------------------------------------------------------- #
# Machine learning
# --------------------------------------------------------------------------- #
class ModelError(ApplicationError):
    """Base class for model-related failures."""

    default_message = "A model error occurred."


class TrainingError(ModelError):
    """Raised when model training fails."""

    default_message = "Model training failed."


class TuningError(ModelError):
    """Raised when hyperparameter tuning fails."""

    default_message = "Hyperparameter tuning failed."


class EvaluationError(ApplicationError):
    """Raised when metric computation fails."""

    default_message = "Evaluation failed."


class ExplainabilityError(ApplicationError):
    """Raised when explanation generation fails."""

    default_message = "Explainability computation failed."


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #
class VisualizationError(ApplicationError):
    """Raised when a visualization cannot be produced."""

    default_message = "A visualization error occurred."


class ReportGenerationError(ApplicationError):
    """Raised when a report cannot be generated."""

    default_message = "Report generation failed."


class ExportError(ApplicationError):
    """Raised when an export fails."""

    default_message = "An export error occurred."


# --------------------------------------------------------------------------- #
# Plugins
# --------------------------------------------------------------------------- #
class PluginError(ApplicationError):
    """Base class for plugin-related failures."""

    default_message = "A plugin error occurred."


class PluginNotFoundError(PluginError):
    """Raised when a requested plugin id is not registered."""

    default_message = "The requested plugin was not found."


# --------------------------------------------------------------------------- #
# Backwards-compatible aliases (kept so early scaffolding imports keep working).
# --------------------------------------------------------------------------- #
#: Deprecated alias for :class:`ApplicationError`.
TSAIStudioError = ApplicationError
#: Deprecated alias for :class:`ValidationError`.
DataValidationError = ValidationError
