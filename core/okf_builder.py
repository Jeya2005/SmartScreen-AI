"""
Builders that map existing extraction output (from nlp.extractor and
nlp.skill_matcher) into the canonical OKFProfile shape.

resume_to_okf() consumes the dict shape produced by
nlp.extractor.extract_all_features(), plus the model prediction.

jd_to_okf() consumes raw JD text, the skill_matcher.find_skills() output run
against that JD text, and nlp.jd_requirements.extract_jd_requirements()
output.

okf_summary() produces the compact form written to screening_history.json —
skips full_text, descriptions, and embeddings to keep history entries small.
"""
from __future__ import annotations

from core.okf_schema import OKFProfile, OKFSkill, OKFExperienceEntry, OKFEducationEntry


def resume_to_okf(features: dict, predicted_category: str, cleaned_text: str) -> OKFProfile:
    """
    Build an OKFProfile from extract_all_features() output + model prediction.

    `features` is expected to have the shape produced by
    nlp.extractor.extract_all_features(): keys 'name', 'email', 'phone',
    'skills' (dict[category, list[str]]), 'education' (list[dict]),
    'experience' (dict with 'details', 'level', 'total_years'), 'location'.

    All lookups use .get() with safe defaults — a resume with no education
    section, no experience details, or missing contact fields should not
    raise here.
    """
    skills = [
        OKFSkill(name=s, category=cat, source="resume")
        for cat, skill_list in (features.get("skills") or {}).items()
        for s in skill_list
    ]

    experience_raw = features.get("experience") or {}
    experience = [
        OKFExperienceEntry(
            title=d.get("title"),
            company=d.get("company"),
            start_date=d.get("start_date"),
            end_date=d.get("end_date"),
            duration_years=d.get("duration_years"),
            description=d.get("description"),
        )
        for d in (experience_raw.get("details") or [])
    ]

    education = [
        OKFEducationEntry(
            degree=e.get("degree"),
            institution=e.get("institution"),
            year=e.get("year"),
        )
        for e in (features.get("education") or [])
        if isinstance(e, dict)
    ]

    return OKFProfile(
        doc_type="resume",
        full_text=cleaned_text or "",
        name=features.get("name"),
        email=features.get("email"),
        phone=features.get("phone"),
        location=features.get("location"),
        predicted_category=predicted_category,
        seniority_level=experience_raw.get("level", "unknown"),
        skills=skills,
        experience=experience,
        education=education,
        total_experience_years=experience_raw.get("total_years"),
    )


def jd_to_okf(jd_text: str, jd_skills: dict, requirements: dict | None = None) -> OKFProfile:
    """
    Build an OKFProfile from a raw job description.

    `jd_skills` is expected to be the output shape of
    nlp.skill_matcher.find_skills(): dict[category, list[str]].

    `requirements` is expected to be the output shape of
    nlp.jd_requirements.extract_jd_requirements(): {'min_years_required',
    'degrees_required'}. If omitted, defaults are used (None / []).
    """
    skills = [
        OKFSkill(name=s, category=cat, source="jd")
        for cat, skill_list in (jd_skills or {}).items()
        for s in skill_list
    ]

    requirements = requirements or {}

    return OKFProfile(
        doc_type="job_description",
        full_text=jd_text or "",
        skills=skills,
        min_years_required=requirements.get("min_years_required"),
        degrees_required=requirements.get("degrees_required") or [],
    )


def okf_summary(okf: OKFProfile) -> dict:
    """
    Compact form for screening_history.json persistence.

    Deliberately excludes full_text, experience descriptions, and embeddings
    to keep history entries small — _log_history() already truncates to the
    last 500 entries and writes synchronously under a lock, so entry size
    matters for write latency over time.
    """
    return {
        "skills": sorted(okf.skill_names()),
        "seniority_level": okf.seniority_level,
        "total_experience_years": okf.total_experience_years,
        "predicted_category": okf.predicted_category,
    }
