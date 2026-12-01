"""Deterministic, evidence-constrained JD requirement comparison.

This module deliberately stores extracted facts and requirement statuses only.
It never reads or persists raw resume text and never produces a hiring-fit score.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

EXTRACTION_VERSION = "requirement-evidence-v1"
VALID_STATUSES = {"matched", "not_found", "unavailable", "uncertain"}


def _normalise(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def _stable_id(*parts: Any) -> str:
    payload = "\x1f".join(_normalise(part) for part in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def _skill_names(result: dict[str, Any], *, jd: bool = False) -> list[str]:
    names: list[str] = []
    okf_key = "jd_okf" if jd else "okf"
    profile = result.get(okf_key)
    if isinstance(profile, dict):
        skills = profile.get("skills")
        if isinstance(skills, list):
            for item in skills:
                if isinstance(item, dict) and item.get("name"):
                    names.append(str(item["name"]))
        elif isinstance(skills, dict):
            for values in skills.values():
                if isinstance(values, list):
                    names.extend(str(value) for value in values if value)

    if jd:
        matched = result.get("matched_skills")
        missing = result.get("missing_skills")
        if isinstance(matched, list):
            names.extend(matched)
        if isinstance(missing, list):
            names.extend(missing)
    else:
        skills = result.get("skills")
        if isinstance(skills, dict):
            for values in skills.values():
                if isinstance(values, list):
                    names.extend(str(value) for value in values if value)
        matched = result.get("matched_skills")
        if isinstance(matched, list):
            names.extend(matched)

    unique: dict[str, str] = {}
    for name in names:
        cleaned = str(name).strip()
        if cleaned:
            unique.setdefault(_normalise(cleaned), cleaned)
    return list(unique.values())


def _degree_level(value: Any) -> str | None:
    text = _normalise(value)
    if not text:
        return None
    if re.search(r"\b(ph\.?d|doctorate|doctoral)\b", text):
        return "phd"
    if re.search(r"\b(master|m\.?tech|m\.?sc|mba)\b", text):
        return "master"
    if re.search(r"\b(bachelor|b\.?tech|b\.?e\.?|b\.?sc|undergraduate)\b", text):
        return "bachelor"
    return None


def _evidence(evidence_id: str, requirement_id: str, source: str, field: str,
              value: Any, status: str = "matched") -> dict[str, Any]:
    return {
        "evidence_id": evidence_id,
        "requirement_id": requirement_id,
        "source": source,
        "field": field,
        "value": value,
        "status": status if status in VALID_STATUSES else "uncertain",
    }


def build_requirement_context(job_description: str | None, result: dict[str, Any]) -> dict[str, Any]:
    """Return a compact comparison contract safe to persist beside history.

    The raw resume text, contact details and full extracted document are never
    copied. `not_found` means the extractor did not find matching evidence; it
    does not assert that a candidate lacks a qualification.
    """
    jd = (job_description or "").strip()
    if not jd:
        return {
            "job_description_provided": False,
            "requirement_comparison": {
                "skills": [], "experience": None, "education": [],
                "unavailable_evidence": ["No job description was supplied."],
            },
            "evidence": [],
            "extraction_version": EXTRACTION_VERSION,
        }

    from nlp.jd_requirements import extract_jd_requirements

    jd_requirements = extract_jd_requirements(jd)
    jd_skills = _skill_names(result, jd=True)
    resume_skills = _skill_names(result, jd=False)
    resume_index = {_normalise(skill): skill for skill in resume_skills}
    evidence: list[dict[str, Any]] = []
    skill_items: list[dict[str, Any]] = []

    # Skill terms are obtained from the same extracted JD profile and existing
    # match/missing outputs used by the screening pipeline; no LLM expansion.
    okf_profile = result.get("okf") if isinstance(result.get("okf"), dict) else {}
    resume_extraction_available = bool(resume_skills)
    for skill in jd_skills:
        key = _normalise(skill)
        requirement_id = _stable_id("skill", key)
        matched_value = resume_index.get(key)
        status = "matched" if matched_value else ("not_found" if resume_extraction_available else "unavailable")
        jd_evidence_id = _stable_id(requirement_id, "job_description", skill)
        evidence.append(_evidence(jd_evidence_id, requirement_id, "job_description", "required_skill_term", skill))
        evidence_ids = [jd_evidence_id]
        if matched_value:
            resume_evidence_id = _stable_id(requirement_id, "resume", matched_value)
            evidence.append(_evidence(resume_evidence_id, requirement_id, "resume", "extracted_skill_term", matched_value))
            evidence_ids.append(resume_evidence_id)
        skill_items.append({
            "requirement_id": requirement_id,
            "term": skill,
            "status": status,
            "evidence_ids": evidence_ids,
            "interpretation": "Extracted term comparison only; not a proficiency assessment.",
        })

    experience_item = None
    min_years = jd_requirements.get("min_years_required")
    if min_years is not None:
        requirement_id = _stable_id("experience_years", min_years)
        experience = result.get("experience") if isinstance(result.get("experience"), dict) else {}
        years = experience.get("total_years")
        has_experience_detail = bool(experience.get("details"))
        has_numeric_years = isinstance(years, (int, float)) and not isinstance(years, bool)
        if has_numeric_years and not (float(years) == 0.0 and not has_experience_detail):
            status = "matched" if float(years) >= float(min_years) else "not_found"
            resume_evidence_id = _stable_id(requirement_id, "resume", years)
            evidence.append(_evidence(resume_evidence_id, requirement_id, "resume", "extracted_total_experience_years", float(years)))
            evidence_ids = [resume_evidence_id]
        else:
            status = "unavailable"
            evidence_ids = []
        jd_evidence_id = _stable_id(requirement_id, "job_description", min_years)
        evidence.append(_evidence(jd_evidence_id, requirement_id, "job_description", "minimum_years_required", int(min_years)))
        evidence_ids.append(jd_evidence_id)
        experience_item = {
            "requirement_id": requirement_id,
            "minimum_years_required": int(min_years),
            "extracted_total_years": (
                float(years) if has_numeric_years and not (float(years) == 0.0 and not has_experience_detail) else None
            ),
            "status": status,
            "evidence_ids": evidence_ids,
            "interpretation": "Based on extracted experience totals; employment history is not independently verified.",
        }

    education_items: list[dict[str, Any]] = []
    required_degrees = jd_requirements.get("degrees_required") or []
    education = result.get("education")
    if not isinstance(education, list) or not education:
        okf = result.get("okf") if isinstance(result.get("okf"), dict) else {}
        profile_education = okf.get("education")
        if isinstance(profile_education, list) and profile_education:
            education = profile_education
        elif not isinstance(education, list):
            education = []
    education_levels: list[tuple[str, str]] = []
    for item in education:
        if not isinstance(item, dict):
            continue
        degree_text = item.get("degree") or item.get("raw_text") or item.get("field_of_study")
        level = _degree_level(degree_text)
        if level and degree_text:
            education_levels.append((level, str(degree_text)))

    education_extraction_available = bool(education)
    for degree in required_degrees:
        requirement_id = _stable_id("education_degree", degree)
        match = next(((level, text) for level, text in education_levels if level == degree), None)
        status = (
            "matched" if match else
            "not_found" if education_levels else
            "uncertain" if education_extraction_available else
            "unavailable"
        )
        jd_evidence_id = _stable_id(requirement_id, "job_description", degree)
        evidence.append(_evidence(jd_evidence_id, requirement_id, "job_description", "required_degree_level", degree))
        evidence_ids = [jd_evidence_id]
        if match:
            resume_evidence_id = _stable_id(requirement_id, "resume", match[1])
            evidence.append(_evidence(resume_evidence_id, requirement_id, "resume", "extracted_degree", match[1]))
            evidence_ids.append(resume_evidence_id)
        education_items.append({
            "requirement_id": requirement_id,
            "degree_level_required": degree,
            "extracted_degree": match[1] if match else None,
            "status": status,
            "evidence_ids": evidence_ids,
            "interpretation": "Exact degree-level extraction only; equivalence and accreditation are not inferred.",
        })

    unavailable: list[str] = []
    if not resume_extraction_available and jd_skills:
        unavailable.append("No resume skill evidence was available for comparison.")
    if experience_item and experience_item["status"] == "unavailable":
        unavailable.append("Resume experience extraction was unavailable.")
    if any(item["status"] == "unavailable" for item in education_items):
        unavailable.append("Resume education extraction was unavailable.")

    return {
        "job_description_provided": True,
        "requirement_comparison": {
            "skills": skill_items,
            "experience": experience_item,
            "education": education_items,
            "unavailable_evidence": unavailable,
        },
        "evidence": evidence,
        "extraction_version": EXTRACTION_VERSION,
    }


def build_history_context(job_description: str | None, result: dict[str, Any], *,
                          batch_id: str | None = None, rank: int | None = None,
                          ranking_basis: str | None = None) -> dict[str, Any]:
    """Build only the additional, privacy-minimised history fields."""
    original_jd = job_description if isinstance(job_description, str) else ""
    jd = original_jd.strip()
    context = build_requirement_context(original_jd, result)
    confidence = result.get("classifier_confidence", result.get("confidence", 0.0))
    semantic = result.get("jd_semantic_similarity", result.get("jd_match_score", 0.0))
    return {
        "candidate_id": result.get("candidate_id"),
        "screening_id": result.get("screening_id"),
        "filename": result.get("filename", ""),
        "category": result.get("predicted_category", "N/A"),
        "confidence": confidence,
        "classifier_confidence": confidence,
        "jd_match": semantic,
        "jd_semantic_similarity": semantic,
        "original_jd": original_jd if jd else None,
        "original_jd_sha256": hashlib.sha256(original_jd.encode("utf-8")).hexdigest() if jd else None,
        "batch_id": batch_id,
        "rank": rank,
        "ranking_basis": ranking_basis,
        "model_version": result.get("model_version"),
        "taxonomy_version": result.get("taxonomy_version"),
        "processing_status": "failed" if result.get("error") else "processed",
        "error_code": result.get("error_code") if result.get("error") else None,
        "requirement_comparison": context["requirement_comparison"],
        "evidence": context["evidence"],
        "extraction_version": context["extraction_version"],
        "job_description_provided": context["job_description_provided"],
    }
