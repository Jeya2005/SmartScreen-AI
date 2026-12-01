"""Deterministic evidence-only comparison of two stored screening records.

No LLM is called. The module reports extracted facts and requirement statuses,
not causal explanations for a rank or hiring recommendations.
"""
from __future__ import annotations

from typing import Any


def _score(record: dict[str, Any], canonical: str, legacy: str) -> float | None:
    value = record.get(canonical, record.get(legacy))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return round(float(value), 2)
    return None


def _candidate_summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": record.get("name") or "Unknown candidate",
        "rank": record.get("rank") if record.get("rank") is not None else "Unavailable",
        "classifier_confidence": _score(record, "classifier_confidence", "confidence"),
        "jd_semantic_similarity": _score(record, "jd_semantic_similarity", "jd_match"),
    }


def _as_list(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _requirements(record: dict[str, Any]) -> dict[str, Any]:
    value = record.get("requirement_comparison")
    return value if isinstance(value, dict) else {}


def _by_term(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    structured = {
        str(item.get("term", "")).casefold(): item
        for item in _as_list(_requirements(record).get("skills"))
        if item.get("term")
    }
    if structured:
        return structured

    # Read-only compatibility for older history rows that stored only the
    # deterministic matched/missing skill arrays. They are not promoted into
    # evidence records and never produce causal ranking factors.
    legacy: dict[str, dict[str, Any]] = {}
    for term in record.get("matched_skills") or []:
        if str(term).strip():
            legacy[str(term).casefold()] = {
                "term": str(term), "status": "matched", "requirement_id": None,
            }
    for term in record.get("missing_skills") or []:
        if str(term).strip():
            legacy.setdefault(str(term).casefold(), {
                "term": str(term), "status": "not_found", "requirement_id": None,
            })
    return legacy


def _find_evidence(record: dict[str, Any], requirement_id: str, source: str) -> dict[str, Any] | None:
    for item in _as_list(record.get("evidence")):
        if item.get("requirement_id") == requirement_id and item.get("source") == source:
            return item
    return None


def generate_ranking_explanation(
    candidate_a: dict[str, Any],
    candidate_b: dict[str, Any],
    job_description: str = "",
) -> dict[str, Any]:
    """Compare only persisted requirement evidence from the original screening JD."""
    del job_description  # stored, digest-matched history is authoritative

    requirements_a = _requirements(candidate_a)
    requirements_b = _requirements(candidate_b)
    skills_a = _by_term(candidate_a)
    skills_b = _by_term(candidate_b)
    comparison_terms = sorted(set(skills_a) | set(skills_b))

    evidence: list[dict[str, Any]] = []
    factors: list[dict[str, Any]] = []
    matched_a: list[str] = []
    matched_b: list[str] = []
    gaps_a: list[str] = []
    gaps_b: list[str] = []

    for term in comparison_terms:
        item_a = skills_a.get(term)
        item_b = skills_b.get(term)
        status_a = item_a.get("status", "uncertain") if item_a else "unavailable"
        status_b = item_b.get("status", "uncertain") if item_b else "unavailable"
        if status_a == "matched":
            matched_a.append(str(item_a.get("term")))
        elif status_a == "not_found":
            gaps_a.append(str(item_a.get("term")))
        if status_b == "matched":
            matched_b.append(str(item_b.get("term")))
        elif status_b == "not_found":
            gaps_b.append(str(item_b.get("term")))

        if status_a == status_b:
            continue
        requirement_id = (item_a or {}).get("requirement_id") or (item_b or {}).get("requirement_id")
        jd_fact = _find_evidence(candidate_a, str(requirement_id), "job_description")
        if jd_fact:
            evidence.append({
                "claim": "This term was extracted as a job-description skill requirement.",
                "candidate": "A",
                "source": "job_description",
                "text": str(jd_fact.get("value", term)),
                "evidence_id": jd_fact.get("evidence_id"),
                "requirement_id": requirement_id,
                "status": "matched",
            })
        for label, record, status in (("A", candidate_a, status_a), ("B", candidate_b, status_b)):
            fact = _find_evidence(record, str(requirement_id), "resume")
            if fact:
                evidence.append({
                    "claim": "The term was present in extracted resume evidence.",
                    "candidate": label,
                    "source": "resume",
                    "text": str(fact.get("value", term)),
                    "evidence_id": fact.get("evidence_id"),
                    "requirement_id": requirement_id,
                    "status": fact.get("status", status),
                })
        factors.append({
            "factor": f"Extracted skill term: {(item_a or item_b or {}).get('term', term)}",
            "candidate_a_value": status_a,
            "candidate_b_value": status_b,
            "impact": "neutral",
            "explanation": (
                "The stored extraction statuses differ. This is an evidence comparison only; "
                "it does not establish proficiency or explain causally why either candidate was ranked higher."
            ),
        })

    experience_a = requirements_a.get("experience") if isinstance(requirements_a.get("experience"), dict) else None
    experience_b = requirements_b.get("experience") if isinstance(requirements_b.get("experience"), dict) else None
    if experience_a and experience_b:
        if experience_a.get("status") != experience_b.get("status"):
            factors.append({
                "factor": "Minimum experience requirement evidence",
                "candidate_a_value": str(experience_a.get("status", "unavailable")),
                "candidate_b_value": str(experience_b.get("status", "unavailable")),
                "impact": "neutral",
                "explanation": "Compares extracted experience evidence only; stated years are not independently verified.",
            })

    education_a = {str(x.get("degree_level_required")): x for x in _as_list(requirements_a.get("education"))}
    education_b = {str(x.get("degree_level_required")): x for x in _as_list(requirements_b.get("education"))}
    for level in sorted(set(education_a) & set(education_b)):
        a, b = education_a[level], education_b[level]
        if a.get("status") != b.get("status"):
            factors.append({
                "factor": f"Extracted education evidence: {level}",
                "candidate_a_value": str(a.get("status", "unavailable")),
                "candidate_b_value": str(b.get("status", "unavailable")),
                "impact": "neutral",
                "explanation": "Compares extracted degree text only; equivalence and accreditation are not inferred.",
            })

    basis = candidate_a.get("ranking_basis") or candidate_b.get("ranking_basis")
    has_requirement_evidence = bool(
        skills_a or skills_b
        or experience_a or experience_b
        or education_a or education_b
    )
    same_jd_digest = bool(candidate_a.get("original_jd_sha256")) and (
        candidate_a.get("original_jd_sha256") == candidate_b.get("original_jd_sha256")
    )
    insufficient = not same_jd_digest or not has_requirement_evidence
    summary = (
        "Insufficient stored requirement evidence for a meaningful comparison. No ranking rationale was inferred."
        if insufficient
        else "This is a deterministic comparison of stored extraction evidence against the original job description. "
             "It does not establish candidate suitability, skill proficiency, or the cause of the system's ranking."
    )
    if insufficient:
        factors = []
        evidence = []
        summary = "Insufficient evidence for a requirement comparison. No causal explanation is inferred."
        generated_by = "evidence_only_fallback"
        score_difference = None
    else:
        generated_by = "deterministic_stored_evidence"
        # There is no aggregate score difference: the ranking basis may be
        # semantic similarity or classifier confidence, neither a fit probability.
        score_difference = None

    ranking_reason = (
        "No causal ranking explanation is available. The records support only a comparison of extracted evidence "
        "and independent score outputs."
    )

    return {
        "candidate_a": _candidate_summary(candidate_a),
        "candidate_b": _candidate_summary(candidate_b),
        "ranking_basis": basis,
        "comparison_status": "insufficient_evidence" if insufficient else "evidence_only",
        "score_difference": score_difference,
        "ranking_reason": ranking_reason,
        "key_factors": factors,
        "strengths_of_a": matched_a,
        "strengths_of_b": matched_b,
        "gaps_for_b": gaps_b,
        "evidence": evidence,
        "summary": summary,
        "confidence": "low",
        "generated_by": generated_by,
    }
