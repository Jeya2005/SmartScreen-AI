# core/temp_files.py
"""Shared temp-file tracking and cleanup, used by both api.dependencies and services.backend."""

from __future__ import annotations

import atexit
import os

_temp_files: list[str] = []


def track(fp: str) -> str:
    """Track a temp file for automatic cleanup on exit."""
    _temp_files.append(fp)
    return fp


def cleanup(fp: str) -> None:
    """Remove a specific temp file and stop tracking it."""
    try:
        if os.path.exists(fp):
            os.remove(fp)
    except OSError:
        pass
    if fp in _temp_files:
        _temp_files.remove(fp)


def _cleanup_all() -> None:
    """Clean up all tracked temp files on exit."""
    for fp in _temp_files:
        try:
            if os.path.exists(fp):
                os.remove(fp)
        except OSError:
            pass


atexit.register(_cleanup_all)