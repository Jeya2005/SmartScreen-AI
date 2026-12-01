"""
Structured candidate/job profile schema ("Open Knowledge Format" — internal
convention, not an external standard). Loosely inspired by JSON Resume
(jsonresume.org) but extended with the skill-category taxonomy this app's
skill_matcher ontology already produces, plus JD-specific requirement fields.

Both a parsed resume and a parsed job description get normalized into this
shape, so matching can eventually operate on structured fields instead of
raw text (deferred — see implementation plan, Phase "out of scope").

This module has no dependency on Streamlit, FastAPI, or the ML pipeline —
pure dataclasses, safe to import and unit-test in isolation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class OKFSkill:
    """A single skill, tagged with its ontology category and where it came from."""
    name: str
    category: str            # e.g. "PROGRAMMING", "CLOUD_DEVOPS" — from skill_matcher ontology
    years: Optional[float] = None
    source: str = "resume"   # "resume" | "jd" | "inferred"


@dataclass
class OKFExperienceEntry:
    """One work-history entry, mirroring nlp.extractor.extract_experience()'s per-entry shape."""
    title: Optional[str] = None
    company: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_years: Optional[float] = None
    description: Optional[str] = None
    skills_used: list[str] = field(default_factory=list)


@dataclass
class OKFEducationEntry:
    """One education entry, mirroring nlp.extractor.extract_education()'s per-entry shape."""
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[int] = None
    field_of_study: Optional[str] = None


@dataclass
class OKFProfile:
    """
    Canonical structured profile — one instance per resume OR per job description.

    For doc_type="resume": name/email/phone/location/experience/education are
    populated from extraction; min_years_required/degrees_required stay at
    their defaults (a resume doesn't "require" anything of itself).

    For doc_type="job_description": name/email/phone/location/experience/
    education stay empty (a JD has no personal history); skills come from
    the ontology matcher run against JD text; min_years_required/
    degrees_required come from nlp.jd_requirements.extract_jd_requirements().
    """
    doc_type: str                          # "resume" | "job_description"
    full_text: str = ""

    # Identity (resume only; empty for JD)
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None

    # Role signal
    predicted_category: Optional[str] = None    # resume: model prediction; JD: not set in Phase 1-4
    seniority_level: str = "unknown"             # fresher/junior/mid/senior — resume only

    # Structured content
    skills: list[OKFSkill] = field(default_factory=list)
    experience: list[OKFExperienceEntry] = field(default_factory=list)
    education: list[OKFEducationEntry] = field(default_factory=list)
    total_experience_years: Optional[float] = None

    # JD-only requirement fields (stay at defaults for doc_type="resume")
    min_years_required: Optional[int] = None
    degrees_required: list[str] = field(default_factory=list)

    # Embeddings (populated lazily by future phases — not serialized by default)
    embedding: Optional[list[float]] = field(default=None, repr=False)

    def to_dict(self, include_embedding: bool = False) -> dict:
        """Serialize to a plain dict (for API responses / JSON logging)."""
        d = asdict(self)
        if not include_embedding:
            d.pop("embedding", None)
        return d

    def skill_names(self) -> set[str]:
        """Lowercased, deduped set of skill names — for set-based comparison."""
        return {s.name.lower() for s in self.skills}

    def skills_by_category(self) -> dict[str, list[str]]:
        """Group skill names by their ontology category."""
        out: dict[str, list[str]] = {}
        for s in self.skills:
            out.setdefault(s.category, []).append(s.name)
        return out