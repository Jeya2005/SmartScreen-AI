# api/schemas.py
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ScreeningRequest(BaseModel):
    jd: Optional[str] = None


class ExperienceDetail(BaseModel):
    company: Optional[str] = None
    title: Optional[str] = None
    duration: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_years: Optional[float] = None
    description: Optional[str] = None


class ExperienceInfo(BaseModel):
    total_years: Optional[float] = None
    level: str = "unknown"
    raw_matches: List[str] = Field(default_factory=list)
    details: List[ExperienceDetail] = Field(default_factory=list)


class EducationDetail(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[int] = None
    raw_text: Optional[str] = None


class ExplanationItem(BaseModel):
    feature: str
    value: float


# ─── OKF (Open Knowledge Format) structured profile models ──────────────────
# Mirror core.okf_schema dataclasses field-for-field, so OKFProfile.to_dict()
# output validates cleanly against these.

class OKFSkillItem(BaseModel):
    name: str
    category: str
    years: Optional[float] = None
    source: str = "resume"


class OKFExperienceItem(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_years: Optional[float] = None
    description: Optional[str] = None
    skills_used: List[str] = Field(default_factory=list)


class OKFEducationItem(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[int] = None
    field_of_study: Optional[str] = None


class OKFProfileResponse(BaseModel):
    doc_type: str
    full_text: str = Field(default="", exclude=True)
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    predicted_category: Optional[str] = None
    seniority_level: str = "unknown"
    skills: List[OKFSkillItem] = Field(default_factory=list)
    experience: List[OKFExperienceItem] = Field(default_factory=list)
    education: List[OKFEducationItem] = Field(default_factory=list)
    total_experience_years: Optional[float] = None
    min_years_required: Optional[int] = None
    degrees_required: List[str] = Field(default_factory=list)


class ScreeningResponse(BaseModel):
    candidate_id: Optional[str] = None
    screening_id: Optional[str] = None
    # Zero-based index in the original multi-file request; supports duplicate filenames.
    source_index: Optional[int] = None
    predicted_category: str
    # Canonical, independent model outputs. Legacy fields remain for old clients.
    classifier_confidence: Optional[float] = None
    jd_semantic_similarity: Optional[float] = None
    confidence: float
    jd_match_score: float = 0.0
    ranking_basis: Optional[str] = None
    batch_id: Optional[str] = None
    job_description_provided: bool = False
    requirement_comparison: Dict[str, Any] = Field(default_factory=dict)
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    skills: Dict[str, List[str]] = Field(default_factory=dict)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    explanation: List[ExplanationItem] = Field(default_factory=list)
    experience: ExperienceInfo = Field(default_factory=ExperienceInfo)
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    education: List[EducationDetail] = Field(default_factory=list)
    full_text: str = Field(default="", exclude=True)
    filename: Optional[str] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    explanation_text: Optional[str] = None
    location: Optional[str] = None
    rank: Optional[int] = None
    okf: Optional[OKFProfileResponse] = None
    jd_okf: Optional[OKFProfileResponse] = None
    experimental_flag: Optional[str] = None
    model_version: Optional[str] = None
    taxonomy_version: Optional[str] = None
    evaluation_status: Optional[str] = None


class BatchScreeningRequest(BaseModel):
    jd: Optional[str] = None


class BatchScreeningResponse(BaseModel):
    results: List[ScreeningResponse]
    total: int
    successful: int
    ranked_by: str
    ranking_basis: Optional[str] = None
    batch_id: Optional[str] = None


class DashboardStats(BaseModel):
    total_screened: int
    avg_confidence: float
    top_category: str
    successful_matches: int
    category_distribution: Dict[str, int]
    top_skills: Dict[str, int]
    confidence_distribution: Dict[str, int]
    daily_volume: Dict[str, int]


class HistoryItem(BaseModel):
    ts: str
    filename: str
    candidate_id: Optional[str] = None
    screening_id: Optional[str] = None
    category: str
    confidence: float
    # Null means no JD semantic-similarity evidence was recorded for this history row.
    jd_match: Optional[float] = None
    classifier_confidence: Optional[float] = None
    jd_semantic_similarity: Optional[float] = None
    model_version: Optional[str] = None
    taxonomy_version: Optional[str] = None
    ranking_basis: Optional[str] = None
    processing_status: Optional[str] = None
    rank: Optional[int] = None
    batch_id: Optional[str] = None
    job_description_provided: Optional[bool] = None
    name: Optional[str] = None


class HistoryResponse(BaseModel):
    items: List[HistoryItem]
    total: int
    page: int
    page_size: int


class HealthResponse(BaseModel):
    healthy: bool
    message: str
    # Backward-compatible field: true only when the model is actually ready.
    model_loaded: bool
    module_loaded: bool = False
    model_ready: bool = False
    artifacts_exist: bool
    device: str


class ReloadResponse(BaseModel):
    success: bool
    message: str


class AppConfig(BaseModel):
    app: dict
    model: dict


class UploadCapabilities(BaseModel):
    allowed_extensions: List[str]
    zip_extension: str = ".zip"
    max_file_size_bytes: int
    max_batch_files: int
    max_batch_total_bytes: int
    max_zip_bytes: int


class RankingExplanationRequest(BaseModel):
    # Stable screening IDs are authoritative. Candidate IDs are accepted as a
    # migration fallback; filenames remain temporarily supported only when unique.
    screening_a_id: Optional[str] = None
    screening_b_id: Optional[str] = None
    candidate_a_id: Optional[str] = None
    candidate_b_id: Optional[str] = None
    candidate_a_filename: Optional[str] = None
    candidate_b_filename: Optional[str] = None
    jd: Optional[str] = None  # deprecated; original stored JD is authoritative


class RankingFactor(BaseModel):
    factor: str
    candidate_a_value: str
    candidate_b_value: str
    impact: str  # "favors_a", "favors_b", "neutral"
    explanation: str


class RankingEvidence(BaseModel):
    claim: str
    candidate: str  # "A" or "B"
    source: str  # "resume" or "job_description"
    text: str
    evidence_id: Optional[str] = None
    requirement_id: Optional[str] = None
    status: Optional[str] = None


class RankingExplanationResponse(BaseModel):
    candidate_a: Dict[str, Any]
    candidate_b: Dict[str, Any]
    ranking_basis: Optional[str] = None
    comparison_status: str = "evidence_only"
    score_difference: Optional[float] = None
    ranking_reason: str
    key_factors: List[RankingFactor]
    strengths_of_a: List[str]
    strengths_of_b: List[str]
    gaps_for_b: List[str]
    evidence: List[RankingEvidence]
    summary: str
    confidence: str  # "high", "medium", "low"


class RankingExplanationErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
