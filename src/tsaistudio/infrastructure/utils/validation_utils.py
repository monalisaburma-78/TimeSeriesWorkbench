"""Generic argument/guard validation helpers.

These are lightweight precondition checks (non-null, type, range, choice) used
throughout the codebase to fail fast with a consistent
:class:`~tsaistudio.infrastructure.exceptions.ValidationError`.

This is **not** dataset validation (that is the data layer's
``IDataValidator``) and contains no preprocessing logic.
"""
from __future__ import annotations

from typing import Any, TypeVar

from tsaistudio.infrastructure.exceptions import ValidationError

T = TypeVar("T")


class ValidationUtils:
    """Stateless collection of guard helpers (all methods are static)."""

    @staticmethod
    def require(condition: bool, message: str, **context: Any) -> None:
        """Raise :class:`ValidationError` when ``condition`` is falsy."""
        if not condition:
            raise ValidationError(message, **context)

    @staticmethod
    def require_not_none(value: T | None, name: str) -> T:
        """Return ``value`` if not ``None``, else raise :class:`ValidationError`."""
        if value is None:
            raise ValidationError(f"{name!r} must not be None.", field=name)
        return value

    @staticmethod
    def require_non_empty_str(value: Any, name: str) -> str:
        """Return a non-empty, stripped string or raise :class:`ValidationError`."""
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name!r} must be a non-empty string.", field=name)
        return value

    @staticmethod
    def require_type(value: T, expected: type | tuple[type, ...], name: str) -> T:
        """Return ``value`` if it is an instance of ``expected``, else raise."""
        if not isinstance(value, expected):
            raise ValidationError(
                f"{name!r} must be of type {expected!r}, got {type(value)!r}.",
                field=name,
            )
        return value

    @staticmethod
    def require_in_range(
        value: float,
        name: str,
        *,
        minimum: float | None = None,
        maximum: float | None = None,
    ) -> float:
        """Return ``value`` if within ``[minimum, maximum]``, else raise."""
        if minimum is not None and value < minimum:
            raise ValidationError(f"{name!r} must be >= {minimum}.", field=name, value=value)
        if maximum is not None and value > maximum:
            raise ValidationError(f"{name!r} must be <= {maximum}.", field=name, value=value)
        return value

    @staticmethod
    def require_choice(value: T, choices: tuple[T, ...] | list[T], name: str) -> T:
        """Return ``value`` if it is one of ``choices``, else raise."""
        if value not in choices:
            raise ValidationError(
                f"{name!r} must be one of {list(choices)!r}, got {value!r}.",
                field=name,
            )
        return value
