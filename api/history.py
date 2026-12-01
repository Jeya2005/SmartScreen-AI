"""Atomic, retention-aware access to the local JSON screening history."""
from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
HISTORY_PATH = PROJECT_ROOT / "logs" / "screening_history.json"
_HISTORY_LOCK = threading.RLock()


def retention_days() -> int:
    raw = os.getenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "90")
    try:
        value = int(raw)
    except ValueError:
        logger.warning("Invalid SMARTSCREEN_HISTORY_RETENTION_DAYS; using 90 days")
        return 90
    if value < 0 or value > 3650:
        logger.warning("SMARTSCREEN_HISTORY_RETENTION_DAYS must be 0–3650; using 90 days")
        return 90
    return value


def read_history() -> list[dict]:
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8")) if HISTORY_PATH.exists() else []
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        logger.warning("Screening history could not be read")
        return []


def _strip_unnecessary_fields(entries: list[dict]) -> tuple[list[dict], bool]:
    """Remove legacy narrative summaries that are not needed by the dashboard."""
    sanitized: list[dict] = []
    changed = False
    for entry in entries:
        if isinstance(entry, dict) and "okf_summary" in entry:
            entry = dict(entry)
            entry.pop("okf_summary", None)
            changed = True
        sanitized.append(entry)
    return sanitized, changed

def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _write_history_unlocked(entries: list[dict]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="screening-history-", suffix=".tmp", dir=str(HISTORY_PATH.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(entries, handle, indent=2, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, HISTORY_PATH)
        try:
            os.chmod(HISTORY_PATH, 0o600)
        except OSError:
            pass  # Windows ACLs are inherited; protect the logs directory at OS level.
    finally:
        try:
            if os.path.exists(temp_name):
                os.remove(temp_name)
        except OSError:
            logger.warning("Could not remove a temporary history file")

def write_history(entries: list[dict]) -> None:
    with _HISTORY_LOCK:
        _write_history_unlocked(entries)

def append_history_entry(entry: dict, *, max_records: int = 500) -> int:
    """Append and prune under one lock so dashboard cleanup cannot race a write."""
    with _HISTORY_LOCK:
        entries, _ = _strip_unnecessary_fields(read_history())
        minimal_entry = dict(entry)
        minimal_entry.pop("okf_summary", None)
        entries.append(minimal_entry)
        if max_records > 0:
            entries = entries[-max_records:]

        days = retention_days()
        removed = 0
        if days > 0:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            retained: list[dict] = []
            for item in entries:
                timestamp = _parse_timestamp(item.get("ts")) if isinstance(item, dict) else None
                if timestamp is not None and timestamp < cutoff:
                    removed += 1
                else:
                    retained.append(item)
            entries = retained

        _write_history_unlocked(entries)
        if removed:
            logger.info("Applied screening-history retention during write: removed %d expired record(s)", removed)
        return len(entries)


def prune_history(*, now: datetime | None = None) -> tuple[list[dict], int]:
    """Retain recent records; preserve records with unparseable timestamps for review.

    SMARTSCREEN_HISTORY_RETENTION_DAYS=0 disables automatic age-based deletion.
    """
    days = retention_days()
    with _HISTORY_LOCK:
        entries, fields_changed = _strip_unnecessary_fields(read_history())
        if days == 0:
            if fields_changed:
                write_history(entries)
            return entries, 0
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        cutoff = now - timedelta(days=days)
        retained: list[dict] = []
        removed = 0
        for entry in entries:
            timestamp = _parse_timestamp(entry.get("ts")) if isinstance(entry, dict) else None
            if timestamp is not None and timestamp < cutoff:
                removed += 1
            else:
                retained.append(entry)
        if removed or fields_changed:
            write_history(retained)
        if removed:
            logger.info("Applied screening-history retention: removed %d expired record(s)", removed)
        return retained, removed



def get_history_entry_by_screening_id(screening_id: str) -> dict | None:
    """Return a copy of one history row by its stable screening ID."""
    if not screening_id:
        return None
    with _HISTORY_LOCK:
        entries, _ = _strip_unnecessary_fields(read_history())
        for entry in reversed(entries):
            if isinstance(entry, dict) and entry.get("screening_id") == screening_id:
                return dict(entry)
    return None


def upsert_history_entry_by_screening_id(
    screening_id: str,
    updates: dict,
    *,
    create_if_missing: bool = True,
    max_records: int = 500,
) -> bool:
    """Atomically merge final screening context into the matching history row.

    This is used after the API knows the original display filename and final
    batch rank. Existing legacy fields are preserved. The caller must pass a
    privacy-minimised update dictionary; raw resume text is never accepted here.
    """
    if not screening_id:
        return False
    safe_updates = dict(updates)
    for forbidden in ("full_text", "resume_text", "raw_resume_text", "text"):
        safe_updates.pop(forbidden, None)

    with _HISTORY_LOCK:
        entries, _ = _strip_unnecessary_fields(read_history())
        target = None
        for entry in reversed(entries):
            if isinstance(entry, dict) and entry.get("screening_id") == screening_id:
                target = entry
                break

        if target is None:
            if not create_if_missing:
                return False
            target = {"screening_id": screening_id, "ts": datetime.now(timezone.utc).isoformat()}
            entries.append(target)

        target.update(safe_updates)
        target["screening_id"] = screening_id
        if max_records > 0:
            entries = entries[-max_records:]

        days = retention_days()
        if days > 0:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            retained = []
            for item in entries:
                timestamp = _parse_timestamp(item.get("ts")) if isinstance(item, dict) else None
                if timestamp is None or timestamp >= cutoff:
                    retained.append(item)
            entries = retained

        _write_history_unlocked(entries)
        return True

def delete_all_history() -> int:
    with _HISTORY_LOCK:
        entries = read_history()
        write_history([])
        return len(entries)
