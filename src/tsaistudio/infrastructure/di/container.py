"""Dependency-injection container.

A small, dependency-free service container supporting three binding styles:

    * **instance / singleton** — a pre-built object shared on every resolve;
    * **lazy singleton** — a factory invoked once, then cached;
    * **transient factory** — a factory invoked on every resolve.

Bindings are keyed by a *type* (usually a domain interface) or a *string* name.
The container is the composition root's tool for enforcing the Dependency
Inversion Principle: only the composition root (see :mod:`.bootstrap`) knows
concrete types; everything else depends on abstractions and resolves them here.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Callable, TypeVar

from tsaistudio.infrastructure.exceptions import DependencyInjectionError

T = TypeVar("T")

#: A binding key may be a type (preferred) or a string name.
Key = type | str


@dataclass(slots=True)
class _Binding:
    """Internal record describing how to produce a service."""

    factory: Callable[[], Any]
    singleton: bool
    instance: Any = None
    resolved: bool = False


class Container:
    """Thread-safe service container.

    Example:
        >>> c = Container()
        >>> c.register_instance(str, "hello")
        >>> c.resolve(str)
        'hello'
    """

    def __init__(self) -> None:
        self._bindings: dict[Key, _Binding] = {}
        self._lock = threading.RLock()

    # -- Registration ------------------------------------------------------- #
    def register_instance(self, key: Key, instance: T) -> None:
        """Bind ``key`` to an already-constructed singleton ``instance``."""
        with self._lock:
            self._bindings[key] = _Binding(
                factory=lambda: instance, singleton=True, instance=instance, resolved=True
            )

    def register_singleton(self, key: Key, factory: Callable[[], T]) -> None:
        """Bind ``key`` to a ``factory`` invoked once; the result is cached."""
        with self._lock:
            self._bindings[key] = _Binding(factory=factory, singleton=True)

    def register_factory(self, key: Key, factory: Callable[[], T]) -> None:
        """Bind ``key`` to a ``factory`` invoked on **every** resolve (transient)."""
        with self._lock:
            self._bindings[key] = _Binding(factory=factory, singleton=False)

    # -- Resolution --------------------------------------------------------- #
    def resolve(self, key: Key) -> Any:
        """Return the service bound to ``key``.

        Raises:
            DependencyInjectionError: If ``key`` is not registered or its factory
                raises while constructing the service.
        """
        with self._lock:
            binding = self._bindings.get(key)
            if binding is None:
                raise DependencyInjectionError(
                    f"No binding registered for {key!r}.", key=repr(key)
                )
            if binding.singleton and binding.resolved:
                return binding.instance
            try:
                instance = binding.factory()
            except Exception as exc:  # surface construction failures clearly
                raise DependencyInjectionError(
                    f"Failed constructing service for {key!r}.", cause=exc, key=repr(key)
                ) from exc
            if binding.singleton:
                binding.instance = instance
                binding.resolved = True
            return instance

    # -- Introspection ------------------------------------------------------ #
    def has(self, key: Key) -> bool:
        """Return whether ``key`` has a binding."""
        return key in self._bindings

    def unregister(self, key: Key) -> None:
        """Remove the binding for ``key`` if present."""
        with self._lock:
            self._bindings.pop(key, None)

    def clear(self) -> None:
        """Remove all bindings (primarily for tests)."""
        with self._lock:
            self._bindings.clear()


@lru_cache
def get_container() -> Container:
    """Return the process-wide container.

    The composition root (:func:`tsaistudio.infrastructure.di.bootstrap.bootstrap_container`)
    populates it. Prefer resolving from the injected container over calling this
    global in business code.
    """
    return Container()
