"""Dependency-injection container.

Usage::

    from tsaistudio.infrastructure.di import bootstrap_container
    container = bootstrap_container()
    config = container.resolve(AppConfig)
"""
from __future__ import annotations

from .container import Container, Key, get_container
from .bootstrap import bootstrap_container

__all__ = ["Container", "Key", "get_container", "bootstrap_container"]
