"""Unit tests for core.okf_schema — no ML pipeline, no Streamlit, no FastAPI dependency."""
import pytest
from core.okf_schema import OKFProfile, OKFSkill, OKFExperienceEntry, OKFEducationEntry


def test_resume_profile_defaults():
    """A minimal resume profile should have sensible empty defaults, no crashes."""
    p = OKFProfile(doc_type="resume")
    assert p.doc_type == "resume"
    assert p.skills == []
    assert p.experience == []
    assert p.education == []
    assert p.min_years_required is None
    assert p.degrees_required == []
    assert p.seniority_level == "unknown"


def test_jd_profile_defaults():
    """A minimal JD profile should have empty identity fields (JDs have no name/email/etc)."""
    p = OKFProfile(doc_type="job_description")
    assert p.name is None
    assert p.email is None
    assert p.experience == []
    assert p.education == []


def test_skill_names_lowercases_and_dedupes():
    p = OKFProfile(
        doc_type="resume",
        skills=[
            OKFSkill(name="Python", category="PROGRAMMING"),
            OKFSkill(name="python", category="PROGRAMMING"),  # duplicate, different case
            OKFSkill(name="AWS", category="CLOUD_DEVOPS"),
        ],
    )
    names = p.skill_names()
    assert names == {"python", "aws"}
    assert len(names) == 2  # dedupe confirmed


def test_skills_by_category_groups_correctly():
    p = OKFProfile(
        doc_type="resume",
        skills=[
            OKFSkill(name="python", category="PROGRAMMING"),
            OKFSkill(name="java", category="PROGRAMMING"),
            OKFSkill(name="aws", category="CLOUD_DEVOPS"),
        ],
    )
    grouped = p.skills_by_category()
    assert set(grouped["PROGRAMMING"]) == {"python", "java"}
    assert grouped["CLOUD_DEVOPS"] == ["aws"]


def test_to_dict_excludes_embedding_by_default():
    p = OKFProfile(doc_type="resume", embedding=[0.1, 0.2, 0.3])
    d = p.to_dict()
    assert "embedding" not in d
    assert d["doc_type"] == "resume"


def test_to_dict_includes_embedding_when_requested():
    p = OKFProfile(doc_type="resume", embedding=[0.1, 0.2, 0.3])
    d = p.to_dict(include_embedding=True)
    assert d["embedding"] == [0.1, 0.2, 0.3]


def test_to_dict_is_json_serializable():
    """Catches any accidental non-serializable field (e.g. a set, a custom object)."""
    import json
    p = OKFProfile(
        doc_type="resume",
        skills=[OKFSkill(name="python", category="PROGRAMMING")],
        experience=[OKFExperienceEntry(title="Engineer", company="Acme", duration_years=2.5)],
        education=[OKFEducationEntry(degree="B.Tech", institution="XYZ University", year=2020)],
    )
    d = p.to_dict()
    json.dumps(d)  # raises if anything isn't serializable


def test_full_profile_construction_no_errors():
    """Sanity check: build a fully-populated profile, nothing should raise."""
    p = OKFProfile(
        doc_type="resume",
        full_text="Some resume text...",
        name="Jane Doe",
        email="jane@example.com",
        phone="+1 555 0100",
        location="Pune, India",
        predicted_category="Software Engineer - Backend",
        seniority_level="mid",
        skills=[OKFSkill(name="python", category="PROGRAMMING", years=3.0)],
        experience=[
            OKFExperienceEntry(
                title="Software Engineer", company="Acme Corp",
                start_date="Jan 2021", end_date="Present",
                duration_years=3.5, description="Built backend services.",
                skills_used=["python", "fastapi"],
            )
        ],
        education=[
            OKFEducationEntry(degree="B.Tech", institution="XYZ University", year=2020, field_of_study="CS")
        ],
        total_experience_years=3.5,
    )
    assert p.total_experience_years == 3.5
    assert len(p.experience) == 1
    assert p.experience[0].skills_used == ["python", "fastapi"]