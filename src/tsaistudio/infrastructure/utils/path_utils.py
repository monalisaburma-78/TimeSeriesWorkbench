"""Filesystem path utilities.

Pure, dependency-free helpers for resolving, creating and reasoning about paths.
No business logic and no data reading (that belongs to the data layer).
"""
from __future__ import annotations

from pathlib import Path

from tsaistudio.infrastructure.config.environment import PROJECT_ROOT


class PathUtils:
    """Stateless collection of path helpers (all methods are static)."""

    @staticmethod
    def project_root() -> Path:
        """Return the repository root directory."""
        return PROJECT_ROOT

    @staticmethod
    def to_path(value: str | Path) -> Path:
        """Coerce ``value`` to a :class:`~pathlib.Path`."""
        return value if isinstance(value, Path) else Path(value)

    @staticmethod
    def resolve(value: str | Path) -> Path:
        """Return the absolute, symlink-resolved path for ``value``."""
        return PathUtils.to_path(value).expanduser().resolve()

    @staticmethod
    def ensure_dir(path: str | Path) -> Path:
        """Create ``path`` (and parents) as a directory if needed; return it."""
        p = PathUtils.to_path(path)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @staticmethod
    def ensure_parent(path: str | Path) -> Path:
        """Ensure the parent directory of a file ``path`` exists; return ``path``."""
        p = PathUtils.to_path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    @staticmethod
    def is_within(path: str | Path, root: str | Path) -> bool:
        """Return ``True`` if ``path`` is located inside ``root``.

        Useful for guarding against path-traversal when handling user-supplied
        filenames.
        """
        resolved = PathUtils.resolve(path)
        base = PathUtils.resolve(root)
        return base == resolved or base in resolved.parents

    @staticmethod
    def with_suffix(path: str | Path, suffix: str) -> Path:
        """Return ``path`` with its extension replaced by ``suffix`` (``".csv"``)."""
        return PathUtils.to_path(path).with_suffix(suffix)
