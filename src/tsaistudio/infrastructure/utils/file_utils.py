"""File utilities.

Generic, format-agnostic file helpers (existence, size, hashing, extension ->
format detection, small text I/O). Tabular *data* reading lives in the data
layer; nothing here parses datasets.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from tsaistudio.common.constants import DEFAULT_ENCODING, EXTENSION_TO_FILE_FORMAT
from tsaistudio.domain.enums import FileFormat
from tsaistudio.infrastructure.utils.path_utils import PathUtils


class FileUtils:
    """Stateless collection of file helpers (all methods are static)."""

    @staticmethod
    def exists(path: str | Path) -> bool:
        """Return whether ``path`` exists as a file."""
        return PathUtils.to_path(path).is_file()

    @staticmethod
    def size_bytes(path: str | Path) -> int:
        """Return the size of ``path`` in bytes."""
        return PathUtils.to_path(path).stat().st_size

    @staticmethod
    def human_size(num_bytes: int) -> str:
        """Format a byte count as a human-readable string (e.g. ``"1.5 MB"``)."""
        size = float(num_bytes)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
            size /= 1024
        return f"{size:.1f} PB"

    @staticmethod
    def detect_format(path: str | Path) -> FileFormat | None:
        """Infer the :class:`FileFormat` from a path's extension.

        Returns:
            The detected format, or ``None`` if the extension is unrecognized.
        """
        suffix = PathUtils.to_path(path).suffix.lower()
        return EXTENSION_TO_FILE_FORMAT.get(suffix)

    @staticmethod
    def checksum(path: str | Path, *, algorithm: str = "sha256", chunk_size: int = 65536) -> str:
        """Return the hex digest of ``path`` using ``algorithm`` (streamed)."""
        digest = hashlib.new(algorithm)
        with PathUtils.to_path(path).open("rb") as fh:
            for chunk in iter(lambda: fh.read(chunk_size), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def read_text(path: str | Path, *, encoding: str = DEFAULT_ENCODING) -> str:
        """Read and return the full text content of ``path``."""
        return PathUtils.to_path(path).read_text(encoding=encoding)

    @staticmethod
    def write_text(path: str | Path, content: str, *, encoding: str = DEFAULT_ENCODING) -> Path:
        """Write ``content`` to ``path`` (creating parents); return the path."""
        p = PathUtils.ensure_parent(path)
        p.write_text(content, encoding=encoding)
        return p

    @staticmethod
    def list_files(directory: str | Path, pattern: str = "*") -> list[Path]:
        """Return files in ``directory`` matching a glob ``pattern`` (non-recursive)."""
        base = PathUtils.to_path(directory)
        if not base.is_dir():
            return []
        return sorted(p for p in base.glob(pattern) if p.is_file())
