"""API contract checks for canonical scores and screening-ID history context."""
from __future__ import annotations

import asyncio
import json

from fastapi import HTTPException

from api import history as history_module
from api.routes import screening as screening_route
from api.routes.config import get_upload_capabilities
from api.schemas import RankingExplanationRequest
from api.upload_security import ALLOWED_RESUME_EXTENSIONS, MAX_RESUME_BYTES, MAX_BATCH_FILES, MAX_BATCH_TOTAL_BYTES, MAX_ZIP_BYTES


def test_canonical_score_fields_remain_independent():
    result = screening_route._canonicalize_result(
        {"confidence": 87.2, "jd_match_score": 64.5},
        job_description="Python developer",
    )
    assert result["classifier_confidence"] == 87.2
    assert result["jd_semantic_similarity"] == 64.5
    assert result["confidence"] == 87.2  # compatibility alias only
    assert result["jd_match_score"] == 64.5  # compatibility alias only
    assert result["job_description_provided"] is True


def test_no_jd_does_not_expose_similarity_as_assessed():
    result = screening_route._canonicalize_result(
        {"confidence": 87.2, "jd_match_score": 64.5},
        job_description=None,
    )
    assert result["classifier_confidence"] == 87.2
    assert result["jd_semantic_similarity"] is None
    assert result["job_description_provided"] is False


def test_batch_response_keeps_stable_ids_attached_after_sort(monkeypatch):
    persisted = []
    monkeypatch.setattr(screening_route, "_persist_context", lambda result, **kwargs: persisted.append((result, kwargs)))
    identity_map = {
        "tmp-a.pdf": {"candidate_id": "candidate-a", "screening_id": "screening-a", "source_index": 0},
        "tmp-b.pdf": {"candidate_id": "candidate-b", "screening_id": "screening-b", "source_index": 1},
    }
    response = screening_route._build_batch_response(
        [
            {"filename": "tmp-a.pdf", "predicted_category": "Role A", "confidence": 80, "jd_match_score": 40},
            {"filename": "tmp-b.pdf", "predicted_category": "Role B", "confidence": 60, "jd_match_score": 90},
        ],
        {"tmp-a.pdf": "first.pdf", "tmp-b.pdf": "second.pdf"},
        "Python developer",
        identity_map,
        batch_id="batch-1",
    )
    assert response.ranking_basis == "jd_semantic_similarity"
    assert [item.filename for item in response.results] == ["second.pdf", "first.pdf"]
    assert response.results[0].screening_id == "screening-b"
    assert response.results[0].candidate_id == "candidate-b"
    assert response.results[0].source_index == 1
    assert response.results[1].source_index == 0
    assert response.results[0].rank == 1
    assert response.results[0].jd_semantic_similarity == 90
    assert len(persisted) == 2
    assert persisted[0][1]["ranking_basis"] == "jd_semantic_similarity"


def test_history_context_upsert_stores_jd_and_evidence_without_raw_resume(tmp_path, monkeypatch):
    monkeypatch.setattr(history_module, "HISTORY_PATH", tmp_path / "history.json")
    screening_route._persist_context(
        {
            "candidate_id": "candidate-1",
            "screening_id": "screening-1",
            "predicted_category": "Backend Engineer",
            "confidence": 85.0,
            "jd_match_score": 71.0,
            "skills": {"programming": ["Python"]},
            "full_text": "PRIVATE RESUME BODY",
            "email": "candidate@example.com",
            "okf": {"skills": [{"name": "Python"}], "education": []},
            "jd_okf": {"skills": [{"name": "Python"}, {"name": "AWS"}]},
            "matched_skills": ["Python"],
            "missing_skills": ["AWS"],
            "experience": {"total_years": 6, "details": [{"title": "Engineer"}]},
            "education": [],
        },
        original_filename="resume.pdf",
        job_description="Python and AWS; 5 years of experience",
        ranking_basis="jd_semantic_similarity",
    )
    saved = json.loads((tmp_path / "history.json").read_text(encoding="utf-8"))
    assert len(saved) == 1
    entry = saved[0]
    assert entry["screening_id"] == "screening-1"
    assert entry["original_jd"] == "Python and AWS; 5 years of experience"
    assert entry["original_jd_sha256"]
    assert entry["classifier_confidence"] == 85.0
    assert entry["jd_semantic_similarity"] == 71.0
    assert entry["processing_status"] == "processed"
    serialized = json.dumps(entry)
    assert "PRIVATE RESUME BODY" not in serialized
    assert "candidate@example.com" not in serialized
    assert "full_text" not in entry


def test_ranking_endpoint_uses_stored_original_jd_not_request_jd(monkeypatch):
    rows = [
        {
            "screening_id": "a", "candidate_id": "ca", "filename": "same.pdf",
            "original_jd": "Stored original JD", "original_jd_sha256": "same-digest",
            "requirement_comparison": {"skills": [{"term": "Python", "status": "matched"}]},
            "evidence": [], "ranking_basis": "jd_semantic_similarity",
        },
        {
            "screening_id": "b", "candidate_id": "cb", "filename": "same.pdf",
            "original_jd": "Stored original JD", "original_jd_sha256": "same-digest",
            "requirement_comparison": {"skills": [{"term": "Python", "status": "matched"}]},
            "evidence": [], "ranking_basis": "jd_semantic_similarity",
        },
    ]
    monkeypatch.setattr(screening_route, "_load_history", lambda: rows)
    captured = {}

    def fake_explainer(candidate_a, candidate_b, job_description=""):
        captured["job_description"] = job_description
        return {
            "candidate_a": {"name": "A", "rank": 1},
            "candidate_b": {"name": "B", "rank": 2},
            "score_difference": None,
            "ranking_reason": "No causal ranking explanation.",
            "key_factors": [], "strengths_of_a": [], "strengths_of_b": [],
            "gaps_for_b": [], "evidence": [], "summary": "Evidence only.",
            "confidence": "low", "ranking_basis": "jd_semantic_similarity",
            "comparison_status": "evidence_only",
        }

    monkeypatch.setattr(screening_route, "generate_ranking_explanation", fake_explainer)
    response = asyncio.run(screening_route.explain_ranking(RankingExplanationRequest(
        screening_a_id="a", screening_b_id="b", jd="Attacker-supplied replacement JD",
    )))
    assert captured["job_description"] == "Stored original JD"
    assert response["score_difference"] is None


def test_filename_fallback_rejects_ambiguous_history(monkeypatch):
    rows = [
        {"screening_id": "a", "filename": "duplicate.pdf", "original_jd_sha256": "x"},
        {"screening_id": "b", "filename": "duplicate.pdf", "original_jd_sha256": "x"},
        {"screening_id": "c", "filename": "other.pdf", "original_jd_sha256": "x"},
    ]
    monkeypatch.setattr(screening_route, "_load_history", lambda: rows)
    request = RankingExplanationRequest(candidate_a_filename="duplicate.pdf", candidate_b_filename="other.pdf")
    try:
        asyncio.run(screening_route.explain_ranking(request))
    except HTTPException as exc:
        assert exc.status_code == 409
        assert "ambiguous" in str(exc.detail).lower()
    else:
        raise AssertionError("Ambiguous filename fallback should be rejected")


def test_upload_capabilities_are_derived_from_backend_enforcement_constants():
    capabilities = asyncio.run(get_upload_capabilities())
    assert set(capabilities.allowed_extensions) == set(ALLOWED_RESUME_EXTENSIONS)
    assert capabilities.max_file_size_bytes == MAX_RESUME_BYTES
    assert capabilities.max_batch_files == MAX_BATCH_FILES
    assert capabilities.max_batch_total_bytes == MAX_BATCH_TOTAL_BYTES
    assert capabilities.max_zip_bytes == MAX_ZIP_BYTES


def test_screening_response_contract_includes_requirement_evidence(monkeypatch):
    from nlp import jd_requirements
    monkeypatch.setattr(
        jd_requirements,
        "extract_jd_requirements",
        lambda _jd: {"min_years_required": 5, "degrees_required": []},
    )
    result = screening_route._canonicalize_result(
        {
            "confidence": 88.0,
            "jd_match_score": 73.0,
            "skills": {"engineering": ["Python"]},
            "matched_skills": ["Python"],
            "missing_skills": ["AWS"],
            "okf": {"skills": [{"name": "Python"}], "education": []},
            "jd_okf": {"skills": [{"name": "Python"}, {"name": "AWS"}]},
            "experience": {"total_years": 6, "details": [{"title": "Engineer"}]},
            "education": [],
        },
        job_description="Python and AWS; 5 years of experience",
    )
    comparison = result["requirement_comparison"]
    statuses = {item["term"]: item["status"] for item in comparison["skills"]}
    assert statuses == {"Python": "matched", "AWS": "not_found"}
    assert comparison["experience"]["status"] == "matched"
    assert result["evidence"]
    assert all(item.get("evidence_ids") for item in comparison["skills"])
