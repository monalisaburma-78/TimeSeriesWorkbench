"""A generic, reusable registry.

The registry is the backbone of the platform's extensibility: capabilities
(models, metrics, engines, ...) register themselves under a string key and are
resolved by name at runtime. This decouples the code that *uses* a capability
from the code that *provides* it (Open/Closed + Dependency Inversion).

This is a general-purpose container. Concrete, named registries live in
:mod:`tsaistudio.common.registries`.
"""
from __future__ import annotations

from typing import Callable, Generic, ItemsView, Iterator, KeysView, TypeVar

from tsaistudio.infrastructure.exceptions import RegistryError

T = TypeVar("T")


class Registry(Generic[T]):
    """A named collection mapping string keys to registered items of type ``T``.

    Items are typically classes (e.g. a model plugin class) or factory callables.

    Example:
        >>> reg: Registry[type] = Registry("models")
        >>> @reg.register("naive")
        ... class Naive: ...
        >>> reg.get("naive") is Naive
        True
    """

    def __init__(self, name: str) -> None:
        self._name = name
        self._items: dict[str, T] = {}

    @property
    def name(self) -> str:
        """The human-readable registry name (used in error messages)."""
        return self._name

    def register(self, key: str, item: T | None = None, *, override: bool = False) -> Callable[[T], T] | T:
        """Register ``item`` under ``key``.

        Usable directly (``reg.register("k", value)``) or as a decorator
        (``@reg.register("k")``).

        Args:
            key: Unique identifier within this registry.
            item: The item to register; omit to use decorator form.
            override: Allow replacing an existing key.

        Raises:
            RegistryError: On duplicate ``key`` when ``override`` is False.
        """
        def _do_register(value: T) -> T:
            if not override and key in self._items:
                raise RegistryError(
                    f"Key {key!r} already registered in {self._name!r} registry.",
                    registry=self._name,
                    key=key,
                )
            self._items[key] = value
            return value

        if item is None:  # decorator form: @reg.register("key")
            return _do_register
        return _do_register(item)

    def get(self, key: str) -> T:
        """Return the item registered under ``key``.

        Raises:
            RegistryError: If ``key`` is not registered.
        """
        try:
            return self._items[key]
        except KeyError as exc:
            raise RegistryError(
                f"Key {key!r} not found in {self._name!r} registry.",
                registry=self._name,
                key=key,
                available=sorted(self._items),
            ) from exc

    def unregister(self, key: str) -> None:
        """Remove ``key`` from the registry if present."""
        self._items.pop(key, None)

    def contains(self, key: str) -> bool:
        """Return whether ``key`` is registered."""
        return key in self._items

    def keys(self) -> KeysView[str]:
        """Return a view of registered keys."""
        return self._items.keys()

    def items(self) -> ItemsView[str, T]:
        """Return a view of ``(key, item)`` pairs."""
        return self._items.items()

    def clear(self) -> None:
        """Remove all registrations (primarily for tests)."""
        self._items.clear()

    def __contains__(self, key: str) -> bool:  # pragma: no cover - trivial
        return key in self._items

    def __iter__(self) -> Iterator[str]:  # pragma: no cover - trivial
        return iter(self._items)

    def __len__(self) -> int:  # pragma: no cover - trivial
        return len(self._items)

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"Registry(name={self._name!r}, size={len(self._items)})"
