"""Datetime helpers.

Dependency-free (standard library only) time utilities: timezone-aware "now",
ISO parsing/formatting, filesystem-safe timestamps and duration formatting.

Time-series *frequency inference* over pandas objects belongs to the data layer,
not here.
"""
from __future__ import annotations

from datetime import datetime, timezone

#: Timestamp pattern safe for filenames (no colons/spaces).
FILENAME_TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"


class TimeUtils:
    """Stateless collection of datetime helpers (all methods are static)."""

    @staticmethod
    def utc_now() -> datetime:
        """Return the current timezone-aware UTC time."""
        return datetime.now(timezone.utc)

    @staticmethod
    def to_iso(dt: datetime) -> str:
        """Return the ISO-8601 representation of ``dt``."""
        return dt.isoformat()

    @staticmethod
    def parse_iso(value: str) -> datetime:
        """Parse an ISO-8601 string into a :class:`~datetime.datetime`.

        Raises:
            ValueError: If ``value`` is not valid ISO-8601.
        """
        return datetime.fromisoformat(value)

    @staticmethod
    def timestamp_slug(dt: datetime | None = None) -> str:
        """Return a filesystem-safe timestamp (e.g. ``"20260722_153000"``).

        Args:
            dt: Time to format; defaults to :meth:`utc_now`.
        """
        return (dt or TimeUtils.utc_now()).strftime(FILENAME_TIMESTAMP_FORMAT)

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Format a duration in seconds as ``"1h 02m 03s"`` (or ``"450ms"``)."""
        if seconds < 1:
            return f"{seconds * 1000:.0f}ms"
        total = int(seconds)
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        parts = []
        if hours:
            parts.append(f"{hours}h")
        if hours or minutes:
            parts.append(f"{minutes:02d}m")
        parts.append(f"{secs:02d}s")
        return " ".join(parts)
