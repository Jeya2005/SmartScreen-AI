"""
Unit tests for app.services._skill_gap_okf — the OKF-based structured
skill-gap comparison, tested in isolation against fixture OKFProfile
objects (no ML pipeline, no live model calls).
"""
import sys
sys.path.insert(0, ".")

from core.okf_schema import OKFProfile, OKFSkill
from app.services import _skill_gap_okf


def _resume_okf(skill_names):
    return OKFProfile(
        doc_type="resume",
        skills=[OKFSkill(name=s, category="TEST", source="resume") for s in skill_names],
    )


def _jd_okf(skill_names):
    return OKFProfile(
        doc_type="job_description",
        skills=[OKFSkill(name=s, category="TEST", source="jd") for s in skill_names],
    )


def test_clean_intersection_no_ngram_garbage():
    """The core bug fix: 'python' should match cleanly, no 'development with python' garbage."""
    resume = _resume_okf(["python", "fastapi", "docker"])
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == ["python"]
    assert missing == ["aws"]


def test_no_jd_returns_empty():
    resume = _resume_okf(["python"])
    matched, missing = _skill_gap_okf(resume, None)
    assert matched == []
    assert missing == []


def test_no_resume_returns_all_jd_skills_missing():
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(None, jd)
    assert matched == []
    assert missing == ["aws", "python"]


def test_full_match_no_missing():
    resume = _resume_okf(["python", "aws"])
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == ["aws", "python"]
    assert missing == []


def test_no_overlap_all_missing():
    resume = _resume_okf(["java"])
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == []
    assert missing == ["aws", "python"]


def test_case_insensitive_matching():
    """skill_names() lowercases — confirm that carries through here."""
    resume = _resume_okf(["Python", "AWS"])
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == ["aws", "python"]
    assert missing == []


def test_missing_capped_at_20():
    resume = _resume_okf([])
    jd_skills = [f"skill{i}" for i in range(30)]
    jd = _jd_okf(jd_skills)
    matched, missing = _skill_gap_okf(resume, jd)
    assert len(missing) == 20


def test_empty_resume_skills_all_jd_missing():
    resume = _resume_okf([])
    jd = _jd_okf(["python", "aws"])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == []
    assert missing == ["aws", "python"]


def test_empty_jd_skills_no_missing():
    resume = _resume_okf(["python"])
    jd = _jd_okf([])
    matched, missing = _skill_gap_okf(resume, jd)
    assert matched == []
    assert missing == []
