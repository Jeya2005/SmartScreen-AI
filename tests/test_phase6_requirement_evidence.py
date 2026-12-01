"""Focused tests for deterministic Phase 6 requirement evidence contracts."""
from __future__ import annotations

import sys
import types

from nlp.requirement_evidence import build_history_context, build_requirement_context


def install_jd_requirement_stub(monkeypatch, *, years=5, degrees=None):
    module = types.ModuleType("nlp.jd_requirements")
    module.extract_jd_requirements = lambda _jd: {
        "min_years_required": years,
        "degrees_required": list(degrees if degrees is not None else ["bachelor"]),
    }
    monkeypatch.setitem(sys.modules, "nlp.jd_requirements", module)


def sample_result():
    return {
        "candidate_id": "candidate-1",
        "screening_id": "screening-1",
        "filename": "resume.pdf",
        "predicted_category": "Software Engineer - Backend",
        "confidence": 87.5,
        "jd_match_score": 72.0,
        "okf": {"skills": [{"name": "Python"}]},
        "jd_okf": {"skills": [{"name": "Python"}, {"name": "AWS"}, {"name": "Kubernetes"}]},
        "matched_skills": ["Python"],
        "missing_skills": ["AWS", "Kubernetes"],
        "experience": {"total_years": 6.0, "details": [{"title": "Developer"}]},
        "education": [{"degree": "Bachelor of Science", "institution": "Example University"}],
        "full_text": "PRIVATE RAW RESUME TEXT MUST NEVER BE PERSISTED",
        "email": "private@example.com",
    }


def test_no_job_description_produces_no_requirement_claims():
    result = build_requirement_context(None, sample_result())
    assert result["job_description_provided"] is False
    assert result["requirement_comparison"]["skills"] == []
    assert result["requirement_comparison"]["experience"] is None
    assert result["requirement_comparison"]["education"] == []
    assert result["evidence"] == []


def test_skill_comparison_distinguishes_matched_and_not_found(monkeypatch):
    install_jd_requirement_stub(monkeypatch)
    result = build_requirement_context("Five years, bachelor's, Python and AWS", sample_result())
    statuses = {item["term"]: item["status"] for item in result["requirement_comparison"]["skills"]}
    assert statuses["Python"] == "matched"
    assert statuses["AWS"] == "not_found"
    assert statuses["Kubernetes"] == "not_found"


def test_experience_and_education_requirements_are_evidence_backed(monkeypatch):
    install_jd_requirement_stub(monkeypatch, years=5, degrees=["bachelor"])
    result = build_requirement_context("Five years and bachelor's degree required", sample_result())
    assert result["requirement_comparison"]["experience"]["status"] == "matched"
    assert result["requirement_comparison"]["experience"]["extracted_total_years"] == 6.0
    assert result["requirement_comparison"]["education"][0]["status"] == "matched"
    assert all(item["evidence_ids"] for item in result["requirement_comparison"]["education"])


def test_zero_default_experience_is_unavailable_not_zero_years(monkeypatch):
    install_jd_requirement_stub(monkeypatch, years=3, degrees=[])
    candidate = {"experience": {"total_years": 0, "details": []}, "education": []}
    result = build_requirement_context("At least 3 years of experience", candidate)
    assert result["requirement_comparison"]["experience"]["status"] == "unavailable"
    assert result["requirement_comparison"]["experience"]["extracted_total_years"] is None


def test_empty_education_extraction_is_unavailable(monkeypatch):
    install_jd_requirement_stub(monkeypatch, years=None, degrees=["bachelor"])
    result = build_requirement_context("Bachelor's degree required", {"education": []})
    assert result["requirement_comparison"]["education"][0]["status"] == "unavailable"


def test_evidence_ids_are_stable_for_same_screening_inputs(monkeypatch):
    install_jd_requirement_stub(monkeypatch)
    first = build_requirement_context("Python and AWS", sample_result())
    second = build_requirement_context("Python and AWS", sample_result())
    assert first["evidence"] == second["evidence"]
    assert [item["evidence_id"] for item in first["evidence"]]


def test_history_context_keeps_original_jd_and_excludes_raw_resume_and_contact_data(monkeypatch):
    install_jd_requirement_stub(monkeypatch)
    context = build_history_context("Python and AWS", sample_result(), batch_id="batch-1", rank=2)
    serialized = repr(context)
    assert context["original_jd"] == "Python and AWS"
    assert context["original_jd_sha256"]
    assert context["screening_id"] == "screening-1"
    assert context["batch_id"] == "batch-1"
    assert context["rank"] == 2
    assert "PRIVATE RAW RESUME TEXT" not in serialized
    assert "private@example.com" not in serialized
    assert "full_text" not in context
    assert "email" not in context


def test_history_preserves_exact_original_job_description_whitespace(monkeypatch):
    install_jd_requirement_stub(monkeypatch)
    original = "  Python and AWS  \n"
    context = build_history_context(original, sample_result())
    assert context["original_jd"] == original
