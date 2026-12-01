"""
Lightweight JD-specific requirement extraction.

Deliberately NOT reusing extract_experience()/extract_education() from
nlp.extractor — those are tuned for resume prose (chronological job entries
with section headers, date ranges, company/title parsing) and do not fit
JD prose (a flat requirements list, usually a single block of text).

This module only pulls out the two "hard requirement" signals that are both
cheap to extract reliably and directly useful for gating/scoring a match:
minimum years of experience required, and degree level required.
"""
from __future__ import annotations

import re

# Reuses the same phrasing patterns nlp.extractor.extract_experience() looks
# for in resume text — these phrasings genuinely overlap between resumes
# ("5 years of experience") and JDs ("5+ years of experience required").
_YEARS_PATTERNS = [
    r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
    r'minimum\s+(?:of\s+)?(\d+)\s*(?:years?|yrs?)',
    r'at least\s+(\d+)\s*(?:years?|yrs?)',
]

_DEGREE_PATTERNS = {
    "bachelor": r"\bbachelor'?s?\b|\bb\.?tech\b|\bb\.?e\.?\b|\bb\.?sc\b",
    "master": r"\bmaster'?s?\b|\bm\.?tech\b|\bm\.?sc\b|\bmba\b",
    "phd": r"\bph\.?d\b|\bdoctorate\b",
}


def extract_jd_requirements(jd_text: str) -> dict:
    """
    Extract minimum years required and degree levels required from JD text.

    Returns:
        {
            "min_years_required": int | None,
            "degrees_required": list[str],  # subset of ["bachelor", "master", "phd"]
        }
    """
    if not jd_text or not jd_text.strip():
        return {"min_years_required": None, "degrees_required": []}

    jd_lower = jd_text.lower()

    years_found = []
    for pat in _YEARS_PATTERNS:
        for m in re.finditer(pat, jd_lower):
            try:
                years_found.append(int(m.group(1)))
            except (IndexError, ValueError):
                pass

    degrees_required = [
        deg for deg, pat in _DEGREE_PATTERNS.items()
        if re.search(pat, jd_lower)
    ]

    return {
        "min_years_required": max(years_found) if years_found else None,
        "degrees_required": degrees_required,
    }


if __name__ == '__main__':
    samples = [
        "We require 5+ years of experience in backend development. Bachelor's degree in Computer Science required.",
        "Minimum of 3 years experience. Master's preferred.",
        "Looking for a passionate engineer to join our team.",
        "PhD in Machine Learning or related field, at least 2 years of research experience.",
    ]
    for s in samples:
        print(f"IN : {s!r}")
        print(f"OUT: {extract_jd_requirements(s)}\n")
