from __future__ import annotations

import asyncio

from api.routes import dashboard


def test_history_endpoint_preserves_missing_jd_similarity_as_null(monkeypatch):
    monkeypatch.setattr(
        dashboard,
        "prune_history",
        lambda: ([
            {
                "ts": "2026-11-18T10:00:00+00:00",
                "filename": "legacy_resume.pdf",
                "category": "Data Analyst",
                "confidence": 82.5,
                "jd_match": None,
            }
        ], 0),
    )

    response = asyncio.run(dashboard.get_history(page=1, page_size=10))
    assert response.total == 1
    assert response.items[0].jd_match is None
    assert response.items[0].jd_semantic_similarity is None
    assert response.items[0].confidence == 82.5


def test_history_endpoint_uses_existing_numeric_legacy_jd_match(monkeypatch):
    monkeypatch.setattr(
        dashboard,
        "prune_history",
        lambda: ([
            {
                "ts": "2026-11-18T10:00:00+00:00",
                "filename": "legacy_resume.pdf",
                "category": "Data Analyst",
                "confidence": 82.5,
                "jd_match": 71.25,
                "jd_semantic_similarity": None,
            }
        ], 0),
    )

    response = asyncio.run(dashboard.get_history(page=1, page_size=10))
    assert response.items[0].jd_match == 71.25
    assert response.items[0].jd_semantic_similarity == 71.25
