"""
Integration test for Phase 5 — confirms OKF data flows correctly through the
full FastAPI request/response cycle, not just that the Pydantic models
import cleanly in isolation.

Requires model artifacts to be present for a full prediction (models/artifacts/*.joblib);
if absent, _predict() falls back to ('N/A', 0.0, 0) per app.services, so this
test still exercises the OKF path even without a trained model — it just
won't get a meaningful predicted_category in that case.
"""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_resume.docx"


@pytest.fixture
def fixture_bytes():
    if not FIXTURE_PATH.exists():
        pytest.skip(f"Fixture not found at {FIXTURE_PATH} — run the fixture-creation script first.")
    return FIXTURE_PATH.read_bytes()


def test_screen_resume_without_jd_returns_okf(fixture_bytes):
    """Without a JD, response should have okf populated and jd_okf absent/None."""
    response = client.post(
        "/screen/resume",
        files={"file": ("sample_resume.docx", fixture_bytes,
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert response.status_code == 200
    data = response.json()

    assert "okf" in data
    assert data["okf"] is not None
    assert data["okf"]["doc_type"] == "resume"
    assert isinstance(data["okf"]["skills"], list)

    # No JD provided — jd_okf should be absent
    assert data.get("jd_okf") is None

    # Existing fields still present and correctly shaped (regression check)
    assert "predicted_category" in data
    assert "confidence" in data
    assert "matched_skills" in data
    assert "missing_skills" in data


def test_screen_resume_with_jd_returns_both_okf_profiles(fixture_bytes):
    """With a JD, both okf and jd_okf should be populated and correctly typed."""
    jd_text = "We require 5+ years of experience in backend development with Python and AWS. Bachelor's degree required."

    response = client.post(
        "/screen/resume",
        files={"file": ("sample_resume.docx", fixture_bytes,
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"jd": jd_text},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["okf"] is not None
    assert data["okf"]["doc_type"] == "resume"

    assert data["jd_okf"] is not None
    assert data["jd_okf"]["doc_type"] == "job_description"
    assert data["jd_okf"]["min_years_required"] == 5
    assert "bachelor" in data["jd_okf"]["degrees_required"]

    # jd_okf skills should include python (present in both fixture text and JD)
    jd_skill_names = {s["name"].lower() for s in data["jd_okf"]["skills"]}
    assert "python" in jd_skill_names


def test_screen_resume_okf_skill_items_have_required_shape(fixture_bytes):
    """Each skill item in okf.skills must conform to OKFSkillItem's required fields."""
    response = client.post(
        "/screen/resume",
        files={"file": ("sample_resume.docx", fixture_bytes,
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    data = response.json()
    for skill in data["okf"]["skills"]:
        assert "name" in skill
        assert "category" in skill
        assert "source" in skill
        assert skill["source"] == "resume"


def test_screen_resume_invalid_file_still_returns_valid_schema(tmp_path):
    """A non-resume file (e.g. plain text disguised as .docx) should still
    produce a schema-valid response with error set, not crash the endpoint."""
    bad_file = tmp_path / "not_a_real_docx.docx"
    bad_file.write_bytes(b"this is not a real docx file")

    response = client.post(
        "/screen/resume",
        files={"file": ("not_a_real_docx.docx", bad_file.read_bytes(),
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    # Should not 500 — either a 400 (invalid file content) or 200 with error field set
    assert response.status_code in (200, 400)
    if response.status_code == 200:
        data = response.json()
        assert "error" in data
