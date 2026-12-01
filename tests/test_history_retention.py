from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import api.history as history


def test_prune_history_removes_expired_records_and_preserves_recent_or_unparseable(tmp_path, monkeypatch):
    path = tmp_path / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "30")
    now = datetime(2026, 11, 17, tzinfo=timezone.utc)
    old = (now - timedelta(days=31)).isoformat()
    recent = (now - timedelta(days=5)).isoformat()
    path.write_text(json.dumps([
        {"ts": old, "filename": "old-candidate.pdf"},
        {"ts": recent, "filename": "recent-candidate.pdf"},
        {"ts": "unknown-date", "filename": "legacy-record.pdf"},
    ]), encoding="utf-8")

    retained, removed = history.prune_history(now=now)
    assert removed == 1
    assert [item["filename"] for item in retained] == ["recent-candidate.pdf", "legacy-record.pdf"]
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 2


def test_zero_retention_disables_automatic_cleanup(tmp_path, monkeypatch):
    path = tmp_path / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "0")
    path.write_text(json.dumps([{"ts": "2020-01-01T00:00:00+00:00", "filename": "keep.pdf"}]), encoding="utf-8")
    retained, removed = history.prune_history(now=datetime.now(timezone.utc))
    assert removed == 0
    assert len(retained) == 1


def test_delete_all_history_clears_json_store(tmp_path, monkeypatch):
    path = tmp_path / "logs" / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    history.write_history([{"ts": "2026-11-17T00:00:00+00:00", "filename": "one.pdf"}])
    assert history.delete_all_history() == 1
    assert json.loads(path.read_text(encoding="utf-8")) == []


def test_append_history_entry_applies_retention_and_record_cap_atomically(tmp_path, monkeypatch):
    path = tmp_path / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "30")
    now = datetime.now(timezone.utc)
    expired = (now - timedelta(days=31)).isoformat()
    path.write_text(json.dumps([{"ts": expired, "filename": "expired.pdf"}]), encoding="utf-8")

    for index in range(4):
        history.append_history_entry({"ts": now.isoformat(), "filename": f"candidate-{index}.pdf"}, max_records=3)

    saved = history.read_history()
    assert len(saved) == 3
    assert [entry["filename"] for entry in saved] == ["candidate-1.pdf", "candidate-2.pdf", "candidate-3.pdf"]


def test_history_pruning_removes_legacy_okf_narrative_field(tmp_path, monkeypatch):
    path = tmp_path / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "0")
    path.write_text(json.dumps([{
        "ts": "2026-11-17T00:00:00+00:00",
        "filename": "candidate.pdf",
        "okf_summary": "Legacy narrative containing candidate information",
    }]), encoding="utf-8")

    retained, removed = history.prune_history()
    assert removed == 0
    assert retained == [{"ts": "2026-11-17T00:00:00+00:00", "filename": "candidate.pdf"}]
    assert "okf_summary" not in json.loads(path.read_text(encoding="utf-8"))[0]


def test_new_history_entries_do_not_store_okf_narratives(tmp_path, monkeypatch):
    path = tmp_path / "screening_history.json"
    monkeypatch.setattr(history, "HISTORY_PATH", path)
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "0")
    history.append_history_entry({
        "ts": "2026-11-17T00:00:00+00:00",
        "filename": "candidate.pdf",
        "okf_summary": "Narrative that is not needed in history",
    })
    assert "okf_summary" not in history.read_history()[0]
