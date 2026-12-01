export interface ExperienceDetail {
  company?: string;
  title?: string;
  duration?: string;
  start_date?: string;
  end_date?: string;
  duration_years?: number;
  description?: string;
}

export interface ExperienceInfo {
  total_years?: number;
  level: string;
  raw_matches: string[];
  details: ExperienceDetail[];
}

export interface EducationDetail {
  degree?: string;
  institution?: string;
  year?: number;
  raw_text?: string;
  field_of_study?: string;
}

export interface ExplanationItem {
  feature: string;
  value: number;
}

export interface OKFSkillItem {
  name: string;
  category: string;
  years?: number;
  source: string;
}

export interface OKFExperienceItem {
  title?: string;
  company?: string;
  start_date?: string;
  end_date?: string;
  duration_years?: number;
  description?: string;
  skills_used: string[];
}

export interface OKFEducationItem {
  degree?: string;
  institution?: string;
  year?: number;
  field_of_study?: string;
}

export interface OKFProfileResponse {
  doc_type: string;
  name?: string;
  email?: string;
  phone?: string;
  location?: string;
  predicted_category?: string;
  seniority_level: string;
  skills: OKFSkillItem[];
  experience: OKFExperienceItem[];
  education: OKFEducationItem[];
  total_experience_years?: number;
  min_years_required?: number;
  degrees_required: string[];
}

export interface ScreeningResponse {
  candidate_id?: string;
  screening_id?: string;
  /** Zero-based index in the original multi-file request (duplicate-safe). */
  source_index?: number;
  predicted_category: string;
  confidence: number;
  /** @deprecated Use jd_semantic_similarity. */
  jd_match_score: number;
  /** Top predicted-class probability output; not a calibrated fit probability. */
  classifier_confidence?: number;
  /** Rescaled SBERT similarity; not requirement coverage or hiring fit. */
  jd_semantic_similarity?: number | null;
  ranking_basis?: 'classifier_confidence' | 'jd_semantic_similarity' | null;
  batch_id?: string | null;
  job_description_provided?: boolean;
  requirement_comparison?: RequirementComparison;
  evidence?: RequirementEvidence[];
  skills: Record<string, string[]>;
  matched_skills: string[];
  missing_skills: string[];
  explanation: ExplanationItem[];
  experience: ExperienceInfo;
  name?: string;
  email?: string;
  phone?: string;
  education: EducationDetail[];
  filename?: string;
  error?: string;
  error_code?: string;
  explanation_text?: string;
  location?: string;
  rank?: number;
  okf?: OKFProfileResponse;
  jd_okf?: OKFProfileResponse;
  /** Experimental-model support warning (e.g. synthetic-only class, no real test coverage). */
  experimental_flag?: string;
  model_version?: string;
  taxonomy_version?: string;
  evaluation_status?: import("../constants/roleTaxonomy").EvaluationStatus | string;
}

export interface BatchScreeningResponse {
  results: ScreeningResponse[];
  total: number;
  successful: number;
  ranked_by: string;
  ranking_basis?: 'classifier_confidence' | 'jd_semantic_similarity';
  batch_id?: string;
}

export interface DashboardStats {
  total_screened: number;
  avg_confidence: number;
  top_category: string;
  successful_matches: number;
  category_distribution: Record<string, number>;
  top_skills: Record<string, number>;
  confidence_distribution: Record<string, number>;
  daily_volume: Record<string, number>;
}

export interface HistoryItem {
  ts: string;
  filename: string;
  candidate_id?: string;
  screening_id?: string;
  category: string;
  confidence: number;
  jd_match: number | null;
  classifier_confidence?: number | null;
  jd_semantic_similarity?: number | null;
  model_version?: string;
  taxonomy_version?: string;
  ranking_basis?: string;
  processing_status?: string;
  rank?: number;
  batch_id?: string;
  job_description_provided?: boolean;
  name?: string;
}

export interface HistoryResponse {
  items: HistoryItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface HealthResponse {
  healthy: boolean;
  message: string;
  model_loaded: boolean;
  module_loaded?: boolean;
  model_ready?: boolean;
  artifacts_exist: boolean;
  device: string;
}

export interface ReloadResponse {
  success: boolean;
  message: string;
}

export interface AppConfig {
  app: {
    max_file_size_mb: number;
    max_batch_files: number;
    allowed_extensions: string[];
    screening_history_max: number;
  };
  model: {
    sbert_model: string;
    confidence_threshold: number;
    artifacts_dir: string;
  };
}

export interface SettingsState {
  appearance: {
    darkMode: boolean;
    compactMode: boolean;
  };
}

export type InputFormat = 'multi-file' | 'zip';

export interface UploadedFile {
  id: string;
  file: File;
  preview?: string;
  status: 'pending' | 'uploading' | 'complete' | 'error';
  error?: string;
}

export interface RankingFactor {
  factor: string;
  candidate_a_value: string;
  candidate_b_value: string;
  impact: 'favors_a' | 'favors_b' | 'neutral';
  explanation: string;
}

export interface RequirementEvidence {
  evidence_id: string;
  requirement_id: string;
  source: 'resume' | 'job_description';
  field: string;
  value: string | number;
  status: 'matched' | 'not_found' | 'unavailable' | 'uncertain';
}

export interface RequirementItem {
  requirement_id: string;
  term?: string;
  minimum_years_required?: number;
  extracted_total_years?: number | null;
  degree_level_required?: string;
  extracted_degree?: string | null;
  status: 'matched' | 'not_found' | 'unavailable' | 'uncertain';
  evidence_ids: string[];
  interpretation: string;
}

export interface RequirementComparison {
  skills: RequirementItem[];
  experience: RequirementItem | null;
  education: RequirementItem[];
  unavailable_evidence: string[];
}

export interface UploadCapabilities {
  allowed_extensions: string[];
  zip_extension: string;
  max_file_size_bytes: number;
  max_batch_files: number;
  max_batch_total_bytes: number;
  max_zip_bytes: number;
}

export interface RankingFactor {
  factor: string;
  candidate_a_value: string;
  candidate_b_value: string;
  impact: 'favors_a' | 'favors_b' | 'neutral';
  explanation: string;
}

export interface RankingEvidence {
  claim: string;
  candidate: 'A' | 'B';
  source: 'resume' | 'job_description';
  text: string;
  evidence_id?: string;
  requirement_id?: string;
  status?: string;
}

export interface RankingExplanationRequest {
  screening_a_id: string;
  screening_b_id: string;
}

export interface RankingExplanationResponse {
  candidate_a: {
    name: string;
    rank: number | string;
    classifier_confidence?: number | null;
    jd_semantic_similarity?: number | null;
  };
  candidate_b: {
    name: string;
    rank: number | string;
    classifier_confidence?: number | null;
    jd_semantic_similarity?: number | null;
  };
  /** Deprecated: intentionally null; no aggregate score difference is inferred. */
  score_difference?: number | null;
  ranking_reason: string;
  key_factors: RankingFactor[];
  strengths_of_a: string[];
  strengths_of_b: string[];
  gaps_for_b: string[];
  evidence: RankingEvidence[];
  summary: string;
  confidence: 'high' | 'medium' | 'low';
  ranking_basis?: string | null;
  comparison_status?: 'evidence_only' | 'insufficient_evidence';
  generated_by?: string;
}

export interface RankingExplanationErrorResponse {
  error: string;
  detail?: string;
}
