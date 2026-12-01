# services/file_watcher.py
"""File watcher utility for real-time updates using fragment polling."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class WatchedFile:
    """Information about a watched file."""
    path: Path
    last_modified: float = 0
    last_size: int = 0
    callback: Optional[Callable] = None


class FileWatcher:
    """Watch files for changes - designed for fragment polling, not background threads."""

    def __init__(self, poll_interval: float = 2.0):
        self.poll_interval = poll_interval
        self.watched_files: dict[str, WatchedFile] = {}

    def watch(self, file_path: str | Path, callback: Callable) -> None:
        """Add a file to watch."""
        path = Path(file_path).resolve()
        self.watched_files[str(path)] = WatchedFile(
            path=path,
            last_modified=path.stat().st_mtime if path.exists() else 0,
            last_size=path.stat().st_size if path.exists() else 0,
            callback=callback,
        )

    def unwatch(self, file_path: str | Path) -> None:
        """Remove a file from watch list."""
        path = str(Path(file_path).resolve())
        self.watched_files.pop(path, None)

    def check_changes(self) -> bool:
        """Check for file changes and invoke callbacks. Returns True if any file changed."""
        changed = False
        for path_str, watched in list(self.watched_files.items()):
            try:
                if not watched.path.exists():
                    continue
                stat = watched.path.stat()
                if stat.st_mtime != watched.last_modified or stat.st_size != watched.last_size:
                    watched.last_modified = stat.st_mtime
                    watched.last_size = stat.st_size
                    if watched.callback:
                        watched.callback()
                    changed = True
            except Exception:
                pass  # Ignore file access errors
        return changed


# ─── Global File Watcher Instance ──────────────────────────────────────────────

_global_watcher: Optional[FileWatcher] = None


def get_file_watcher(poll_interval: float = 2.0) -> FileWatcher:
    """Get or create global file watcher."""
    global _global_watcher
    if _global_watcher is None:
        _global_watcher = FileWatcher(poll_interval=poll_interval)
    return _global_watcher


# ─── Fragment-based Watcher Integration ────────────────────────────────────────

def check_file_changes() -> bool:
    """Check for file changes. Call this from a @st.fragment for live updates.
    
    Returns True if any watched file changed.
    """
    watcher = get_file_watcher()
    return watcher.check_changes()


def watch_history_file(callback: Callable) -> None:
    """Register history file for watching. Call the callback when check_file_changes() detects changes."""
    watcher = get_file_watcher()
    from pathlib import Path as _Path
    _project_root = _Path(__file__).parent.parent
    watcher.watch(_project_root / "logs" / "screening_history.json", callback)


def watch_model_meta_file(callback: Callable) -> None:
    """Register model metadata file for watching."""
    watcher = get_file_watcher()
    from pathlib import Path as _Path
    _project_root = _Path(__file__).parent.parent
    watcher.watch(_project_root / "models" / "artifacts" / "training_meta.json", callback)


# ─── Auto-refresh Fragment Helper ──────────────────────────────────────────────

def auto_refresh_fragment(interval_seconds: int = 5, key: str = "auto_refresh") -> bool:
    """Fragment that auto-reruns at specified interval.
    
    Usage in a page:
    
    @st.fragment
    def live_content():
        auto_refresh_fragment(5)  # Reruns every 5 seconds
        # ... content that updates
    
    This replaces the need for background threads or time.sleep().
    """
    import streamlit as st
    from datetime import datetime
    
    last_check_key = f"{key}_last_check"
    if last_check_key not in st.session_state:
        st.session_state[last_check_key] = datetime.now().timestamp()

    now = datetime.now().timestamp()
    elapsed = now - st.session_state[last_check_key]

    if elapsed >= interval_seconds:
        st.session_state[last_check_key] = now
        # Check for file changes
        from services.file_watcher import check_file_changes
        check_file_changes()
        # Rerun this fragment
        st.rerun(scope="fragment")
        return True

    return False