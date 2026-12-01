# nlp/explainer.py
"""Evidence-limited screening summaries for SmartScreen AI.

The text in this module describes model outputs and fields extracted from the
candidate-provided resume. It does not infer proficiency, validate employment,
or convert semantic similarity into a hiring recommendation.
"""
from typing import Any, Dict, List


def generate_explanation_text(
    predicted_category: str,
    confidence: float,
    matched_skills: List[str],
    missing_skills: List[str],
    experience: Dict[str, Any],
    skills: Dict[str, List[str]],
    jd_match_score: float = 0.0,
    jd_provided: bool = False,
) -> str:
    """Describe the classifier output and extracted evidence without fit claims."""
    parts: list[str] = []

    if predicted_category and predicted_category != "N/A":
        parts.append(f"The classifier returned the role label **{predicted_category}**.")
    else:
        parts.append("A role prediction was not available from the classifier.")

    if confidence is not None:
        parts.append(
            f"The maximum predicted-class probability output was **{confidence:.1f}%**. "
            "This value is not established as a calibrated hiring or interview-success probability."
        )

    experience = experience or {}
    experience_details = experience.get("details") or []
    total_years = experience.get("total_years")
    if experience_details:
        parts.append(
            f"Resume extraction identified **{len(experience_details)} work-history entr"
            f"{'y' if len(experience_details) == 1 else 'ies'}**. These entries have not been independently verified."
        )
    if total_years not in (None, 0):
        parts.append(
            f"The parser returned an approximate experience total of **{float(total_years):.1f} years**; "
            "the dates and calculation have not been independently confirmed."
        )

    detected_skills = sorted({
        str(skill)
        for category_skills in (skills or {}).values()
        for skill in (category_skills or [])
        if str(skill).strip()
    })
    if detected_skills:
        parts.append(
            f"Resume extraction detected **{len(detected_skills)} skill terms**. "
            f"Examples: {', '.join(detected_skills[:8])}{'…' if len(detected_skills) > 8 else ''}. "
            "Detection does not establish proficiency."
        )
    else:
        parts.append("No skill terms were extracted from the resume text.")

    if jd_provided:
        parts.append(
            f"The rescaled SBERT semantic-similarity output for the resume and job description was **{jd_match_score:.0f}/100**. "
            "This is whole-text similarity, not requirement coverage or a candidate-fit score."
        )
        if matched_skills:
            parts.append(
                f"Skill terms returned as matched by the current extraction comparison: {', '.join(matched_skills[:8])}"
                f"{'…' if len(matched_skills) > 8 else ''}."
            )
        else:
            parts.append("The current extraction comparison returned no matched JD skill terms.")
        if missing_skills:
            parts.append(
                f"JD skill terms not found in the extracted resume skills: {', '.join(missing_skills[:8])}"
                f"{'…' if len(missing_skills) > 8 else ''}. "
                "An unmatched term may reflect parsing or wording differences; it does not prove the candidate lacks that skill."
            )
        else:
            parts.append(
                "The current comparison returned no unmatched JD skill terms. "
                "This does not establish that every job requirement is met."
            )
    else:
        parts.append("No job description was supplied, so JD semantic similarity and skill-term comparison were not performed.")

    return " ".join(parts)


def generate_skill_gap_explanation(
    matched_skills: List[str],
    missing_skills: List[str],
    resume_skills: Dict[str, List[str]],
) -> str:
    """Describe matched/unmatched extracted terms without treating them as ability."""
    if not matched_skills and not missing_skills:
        return "No matched or unmatched terms were returned. Confirm that a job description was supplied and parsed."

    parts = []
    if matched_skills:
        parts.append(
            f"The current extraction comparison returned {len(matched_skills)} matching skill terms: "
            f"{', '.join(matched_skills[:10])}. This is term matching, not proficiency verification."
        )
    if missing_skills:
        parts.append(
            f"These JD skill terms were not found in the extracted resume skill list: "
            f"{', '.join(missing_skills[:10])}. This does not prove the candidate lacks them."
        )
    return " ".join(parts)


def generate_experience_summary(experience: Dict[str, Any]) -> str:
    """Summarize parser output while explicitly stating its source and limits."""
    experience = experience or {}
    details = experience.get("details") or []
    total_years = experience.get("total_years")
    if not details and total_years in (None, 0):
        return "No work-history details were extracted from the supplied resume."

    parts = []
    if details:
        parts.append(
            f"Resume extraction identified {len(details)} work-history entr"
            f"{'y' if len(details) == 1 else 'ies'}."
        )
        recent = details[0]
        if recent.get("title"):
            parts.append(f"First listed role: {recent['title']}.")
        if recent.get("company"):
            parts.append(f"Listed employer: {recent['company']}.")
    if total_years not in (None, 0):
        parts.append(f"Parser-reported approximate total: {float(total_years):.1f} years.")
    parts.append("These resume claims and dates have not been independently verified.")
    return " ".join(parts)


def generate_education_summary(education: List[Dict[str, Any]]) -> str:
    """Summarize education fields extracted from the resume, not verified records."""
    if not education:
        return "No education information was extracted from the supplied resume."

    parts = [f"Resume extraction returned {len(education)} education entr{'y' if len(education) == 1 else 'ies'}."]
    degrees = [entry.get("degree") for entry in education if entry.get("degree")]
    institutions = [entry.get("institution") for entry in education if entry.get("institution")]
    years = [entry.get("year") for entry in education if entry.get("year")]

    if degrees:
        parts.append(f"Extracted degree fields: {', '.join(str(value) for value in degrees[:5])}.")
    if institutions:
        parts.append(f"Extracted institution fields: {', '.join(str(value) for value in institutions[:5])}.")
    if years:
        parts.append(f"Extracted year fields: {', '.join(str(value) for value in years[:5])}.")
    parts.append("These entries have not been independently verified.")
    return " ".join(parts)
