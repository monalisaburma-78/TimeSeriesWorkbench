"""I/O helpers (compatibility shim).

The original scaffold exposed a single ``io_utils`` module. Its responsibilities
were split into the focused :mod:`.path_utils` and :mod:`.file_utils` modules.
This module re-exports both so existing imports keep working.
"""
from __future__ import annotations

from tsaistudio.infrastructure.utils.file_utils import FileUtils
from tsaistudio.infrastructure.utils.path_utils import PathUtils

__all__ = ["PathUtils", "FileUtils"]
