"""
Unit tests for core.okf_builder.

Uses fixture dicts shaped like real extract_all_features() / find_skills()
output rather than live model calls — this phase must not depend on the ML
pipeline being loaded.
"""
from core.okf_builder import resume_to_okf, jd_to_okf, okf_summary


# ─── Fixtures mirroring real extract_all_features() output shape ────────────

def _full_resume_features():
    return {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "+1 555 0100",
        "skills": {
            "PROGRAMMING": ["python", "java"],
            "CLOUD_DEVOPS": ["aws", "docker"],
        },
        "education": [
            {"degree": "B.Tech", "institution": "XYZ University", "year": 2020, "raw_text": "..."},
        ],
        "experience": {
            "total_years": 3.5,
            "level": "mid",
            "raw_matches": ["3.5 years of experience"],
            "details": [
                {
                    "company": "Acme Corp", "title": "Software Engineer",
                    "duration": "Jan 2021 - Present", "start_date": "Jan 2021",
                    "end_date": "Present", "duration_years": 3.5,
                    "description": "Built backend services.",
                }
            ],
        },
        "location": "Pune, India",
        "full_text": "irrelevant here, cleaned_text passed separately",
    }


def _empty_resume_features():
    """A resume where extraction found almost nothing — the common failure case."""
    return {
        "name": "N/A",
        "email": "N/A",
        "phone": "N/A",
        "skills": {},
        "education": [],
        "experience": {"total_years": None, "level": "unknown", "raw_matches": [], "details": []},
        "location": None,
    }


# ─── resume_to_okf ────────────────────────────────────────────────────────

def test_resume_to_okf_full_features():
    okf = resume_to_okf(_full_resume_features(), "Software Engineer - Backend", "cleaned text here")
    assert okf.doc_type == "resume"
    assert okf.name == "Jane Doe"
    assert okf.email == "jane@example.com"
    assert okf.predicted_category == "Software Engineer - Backend"
    assert okf.seniority_level == "mid"
    assert okf.total_experience_years == 3.5
    assert okf.skill_names() == {"python", "java", "aws", "docker"}
    assert len(okf.experience) == 1
    assert okf.experience[0].company == "Acme Corp"
    assert okf.experience[0].title == "Software Engineer"
    assert len(okf.education) == 1
    assert okf.education[0].degree == "B.Tech"


def test_resume_to_okf_empty_features_no_crash():
    """The critical case: sparse/failed extraction must not raise."""
    okf = resume_to_okf(_empty_resume_features(), "N/A", "")
    assert okf.doc_type == "resume"
    assert okf.name == "N/A"
    assert okf.skills == []
    assert okf.experience == []
    assert okf.education == []
    assert okf.total_experience_years is None
    assert okf.seniority_level == "unknown"


def test_resume_to_okf_missing_keys_entirely_no_crash():
    """Even more sparse: some top-level keys missing entirely, not just empty."""
    minimal = {"skills": {}}
    okf = resume_to_okf(minimal, "N/A", "")
    assert okf.name is None
    assert okf.experience == []
    assert okf.education == []
    assert okf.seniority_level == "unknown"


def test_resume_to_okf_education_skips_non_dict_entries():
    """extract_education() can fall back to raw string-shaped entries in some paths —
    builder should skip anything that isn't a dict rather than crash."""
    features = _empty_resume_features()
    features["education"] = ["some raw string fallback entry", {"degree": "MBA", "institution": None, "year": None}]
    okf = resume_to_okf(features, "N/A", "")
    assert len(okf.education) == 1
    assert okf.education[0].degree == "MBA"


# ─── jd_to_okf ────────────────────────────────────────────────────────────

def test_jd_to_okf_with_skills_and_requirements():
    jd_skills = {"PROGRAMMING": ["python"], "CLOUD_DEVOPS": ["kubernetes"]}
    requirements = {"min_years_required": 5, "degrees_required": ["bachelor"]}
    okf = jd_to_okf("some JD text", jd_skills, requirements)
    assert okf.doc_type == "job_description"
    assert okf.skill_names() == {"python", "kubernetes"}
    assert okf.min_years_required == 5
    assert okf.degrees_required == ["bachelor"]
    assert okf.name is None  # JDs have no identity fields


def test_jd_to_okf_without_requirements_uses_defaults():
    okf = jd_to_okf("some JD text", {"PROGRAMMING": ["python"]})
    assert okf.min_years_required is None
    assert okf.degrees_required == []


def test_jd_to_okf_empty_skills_no_crash():
    okf = jd_to_okf("some JD text", {})
    assert okf.skills == []


def test_jd_to_okf_none_skills_no_crash():
    okf = jd_to_okf("some JD text", None)
    assert okf.skills == []


# ─── okf_summary ──────────────────────────────────────────────────────────

def test_okf_summary_shape():
    okf = resume_to_okf(_full_resume_features(), "Software Engineer - Backend", "cleaned text")
    summary = okf_summary(okf)
    assert set(summary.keys()) == {"skills", "seniority_level", "total_experience_years", "predicted_category"}
    assert summary["skills"] == sorted(["python", "java", "aws", "docker"])
    assert summary["seniority_level"] == "mid"
    assert summary["total_experience_years"] == 3.5
    assert summary["predicted_category"] == "Software Engineer - Backend"


def test_okf_summary_excludes_full_text_and_descriptions():
    """Confirms the compact form doesn't leak full_text or experience descriptions."""
    okf = resume_to_okf(_full_resume_features(), "Software Engineer - Backend", "cleaned text")
    summary = okf_summary(okf)
    assert "full_text" not in summary
    assert "experience" not in summary
    assert "education" not in summary


def test_okf_summary_json_serializable():
    import json
    okf = resume_to_okf(_full_resume_features(), "Software Engineer - Backend", "cleaned text")
    json.dumps(okf_summary(okf))  # raises if anything isn't serializable
