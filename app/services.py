# app/services.py
from __future__ import annotations  # Python 3.8 compat for set[str] etc.
"""
Core inference pipeline.

Every resume goes through:
  parse → clean → extract features → predict (SBERT+TF-IDF hybrid)
       → explain (coefficient × TF-IDF weights)
       → JD semantic match (SBERT cosine)
       → skill gap (resume skills vs JD keywords)
       → log to screening history (for dashboard)
       → delete uploaded file

Artifacts loaded once at startup; inference is ~200ms on CPU.
"""

import os
import logging
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed, CancelledError
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import joblib
import torch
from sentence_transformers import SentenceTransformer

from scripts.parse_pdf  import extract_text_from_pdf
from scripts.parse_docx import extract_text_from_docx
from scripts.ocr_image  import extract_text_from_image
from models.preprocessing import clean_resume_text, PREPROCESSING_VERSION
from models.role_taxonomy import TAXONOMY_VERSION
from models.artifact_contract import (
    validate_artifact_bundle, validate_loaded_components, ArtifactContractError,
)
from models.legacy_artifact_contract import (
    validate_legacy_v1_bundle,
    validate_legacy_v1_loaded_components,
)
from nlp.extractor      import extract_all_features, extract_email, extract_phone
from nlp.enhanced_extractor import parse_and_extract, extract_all_features_enhanced
from nlp.nemotron_parse import parse_document
from nlp.skill_matcher  import find_skills
from nlp.explainer      import generate_explanation_text
from nlp.jd_requirements import extract_jd_requirements
from core.okf_builder    import resume_to_okf, jd_to_okf, okf_summary

logger = logging.getLogger(__name__)

# Tesseract configuration is now handled in scripts/ocr_image.py

SBERT_MODEL    = 'all-MiniLM-L6-v2'
SBERT_DIM      = 384          # must match model used in training
_PROJECT_ROOT  = Path(__file__).parent.parent
ARTIFACTS_DIR  = _PROJECT_ROOT / 'models' / 'artifacts'

# ---------------------------------------------------------------------------
# Artifact loading
# ---------------------------------------------------------------------------
_model = _tfidf = _scaler = _encoder = _sbert = None
_artifact_manifest = None
_confidence_threshold = 60.0
_device = 'cuda' if torch.cuda.is_available() else 'cpu'


def _check_health():
    """Return model readiness, not merely whether this module imported."""
    if not _ready:
        return False, "Model artifacts are not ready"
    if any(value is None for value in (_model, _tfidf, _scaler, _encoder, _sbert)) or _artifact_manifest is None:
        return False, "One or more model components or the verified artifact manifest are unavailable"
    try:
        # A small inference probe catches a loaded-but-unusable embedding model.
        _sbert.encode(["readiness check"], convert_to_numpy=True, show_progress_bar=False)
    except Exception as exc:
        logger.error("Model readiness probe failed (%s)", type(exc).__name__)
        return False, "Model inference probe failed"
    return True, "Model ready"



def _load_artifacts():
    global _model, _tfidf, _scaler, _encoder, _sbert, _artifact_manifest, _confidence_threshold

    try:
        # Select the contract by an explicit manifest discriminator. Legacy v1
        # is validated against its own 29-class contract; it is never treated as
        # taxonomy v2 and cannot pass the v2 promotion gate.
        manifest_path = ARTIFACTS_DIR / 'artifact_manifest.json'
        if not manifest_path.is_file():
            raise ArtifactContractError(
                "Missing required artifact_manifest.json; create an explicit v1 "
                "compatibility manifest or stage/promote a compatible v2 bundle."
            )
        try:
            manifest_header = __import__('json').loads(manifest_path.read_text(encoding='utf-8'))
        except Exception as exc:
            raise ArtifactContractError(
                f"Invalid artifact manifest JSON ({type(exc).__name__})."
            ) from None

        is_legacy_v1 = manifest_header.get('artifact_bundle_type') == 'legacy_production_v1'
        if is_legacy_v1:
            manifest = validate_legacy_v1_bundle(
                ARTIFACTS_DIR,
                expected_preprocessing_version=PREPROCESSING_VERSION,
            )
        else:
            manifest = validate_artifact_bundle(
                ARTIFACTS_DIR,
                expected_taxonomy_version=TAXONOMY_VERSION,
                expected_preprocessing_version=PREPROCESSING_VERSION,
                require_promoted=True,
            )

        # Hashes and metadata are checked before deserializing any joblib files.
        _model = joblib.load(ARTIFACTS_DIR / 'category_classifier.joblib')
        _tfidf = joblib.load(ARTIFACTS_DIR / 'tfidf_vectorizer.joblib')
        _scaler = joblib.load(ARTIFACTS_DIR / 'sbert_scaler.joblib')
        _encoder = joblib.load(ARTIFACTS_DIR / 'label_encoder.joblib')
        if is_legacy_v1:
            validate_legacy_v1_loaded_components(_model, _tfidf, _scaler, _encoder, manifest)
        else:
            validate_loaded_components(_model, _tfidf, _scaler, _encoder, manifest)

        sbert_device = _device
        if _device == 'cuda' and torch.cuda.is_available():
            try:
                cap = torch.cuda.get_device_capability(0)
                if cap[0] >= 12:
                    logger.warning("Unsupported/untested CUDA architecture; using CPU for SBERT")
                    sbert_device = 'cpu'
            except Exception:
                pass
        _sbert = SentenceTransformer(manifest['embedding_model'], device=sbert_device)
        if sbert_device == 'cuda':
            try:
                _sbert.half()
            except RuntimeError as exc:
                if "no kernel image is available" in str(exc):
                    logger.warning("FP16 unavailable on this GPU; retaining FP32")
                else:
                    raise
        _artifact_manifest = manifest
        _confidence_threshold = float(manifest.get('inference_policy', {}).get('confidence_threshold', 60.0))
        logger.info(
            "Loaded model=%s taxonomy=%s classes=%d bundle=%s device=%s",
            manifest['model_version'],
            manifest['taxonomy_version'],
            len(manifest['trained_classes']),
            manifest.get('artifact_bundle_type', 'taxonomy_v2'),
            sbert_device,
        )
        return True
    except Exception as exc:
        _model = _tfidf = _scaler = _encoder = _sbert = None
        _artifact_manifest = None
        logger.error("Model artifact contract/load failed (%s): %s", type(exc).__name__, str(exc))
        return False


_ready = _load_artifacts()


# ---------------------------------------------------------------------------
# Reload artifacts (for hot-reload after training)
# ---------------------------------------------------------------------------
def reload_artifacts():
    """Reload all model artifacts. Call after training completes."""
    global _ready
    _ready = _load_artifacts()
    return _ready


# ---------------------------------------------------------------------------
# Feature vector — must match train_model.py exactly
# ---------------------------------------------------------------------------
def _vectorize(text):
    emb = _sbert.encode([text], convert_to_numpy=True,
                        normalize_embeddings=True,
                        show_progress_bar=False).astype(np.float32)
    emb_sc   = _scaler.transform(emb)
    tfidf_v  = _tfidf.transform([text]).toarray().astype(np.float32)
    return np.hstack([emb_sc, tfidf_v])


def _model_identity() -> dict:
    if not _artifact_manifest:
        return {"model_version": None, "taxonomy_version": None}
    return {
        "model_version": _artifact_manifest.get("model_version"),
        "taxonomy_version": _artifact_manifest.get("taxonomy_version"),
    }

def _evaluation_status(category: str, confidence: float) -> str:
    if category == 'N/A':
        return "ABSTAINED_LOW_CONFIDENCE" if confidence > 0 else "NOT_AVAILABLE"
    manifest = _artifact_manifest or {}
    if manifest.get("artifact_bundle_type") == "legacy_production_v1":
        return "LEGACY_REPORTED_METRICS_NOT_INDEPENDENTLY_REVALIDATED"
    status = manifest.get("class_evaluation_status", {}).get(category, {}).get("evaluation_status")
    return status or "NOT_AVAILABLE"

# ---------------------------------------------------------------------------
# Prediction
# ---------------------------------------------------------------------------
def _predict(text):
    if not _ready:
        return 'N/A', 0.0, 0
    try:
        X         = _vectorize(text)
        pred_id   = _model.predict(X)[0]
        category  = _encoder.inverse_transform([pred_id])[0]
        proba     = _model.predict_proba(X)[0]
        confidence = round(float(proba.max()) * 100, 1)
        if confidence < _confidence_threshold:
            return 'N/A', confidence, int(pred_id)
        return category, confidence, int(pred_id)
    except Exception as exc:
        logger.error("Prediction failed (%s)", type(exc).__name__)
        return 'N/A', 0.0, 0


# ---------------------------------------------------------------------------
# Explanation — coefficient × TF-IDF weights (fast, no KernelExplainer needed)
# ---------------------------------------------------------------------------
def _explain(text, pred_id, top_n=12):
    """
    Returns top_n {feature, value} dicts for the predicted class.
    Strategy: multiply TF-IDF doc vector by the model's learned weights
    for the predicted class (works for LR, LinearSVC, RF).
    The SBERT slice (first SBERT_DIM dims) has no feature names so is excluded.
    """
    if not _ready:
        return []
    try:
        tfidf_vec     = _tfidf.transform([text]).toarray()[0].astype(np.float32)
        feature_names = _tfidf.get_feature_names_out()
        model_name    = type(_model).__name__
        scores        = None

        if model_name == 'LogisticRegression':
            # coef_ shape: (n_classes, SBERT_DIM + n_tfidf)
            scores = _model.coef_[pred_id][SBERT_DIM:] * tfidf_vec

        elif model_name == 'CalibratedClassifierCV':
            # Unwrap calibrated wrapper to get base estimator coef_
            base = getattr(_model, 'calibrated_classifiers_', [None])[0]
            if base is not None:
                base_est = getattr(base, 'base_estimator', getattr(base, 'estimator', None))
                if base_est is not None and hasattr(base_est, 'coef_'):
                    n_coef_rows = len(base_est.coef_)
                    if n_coef_rows == 1:
                        # Binary classifier: coef_ has 1 row for the positive class
                        coef_idx = 0
                    elif pred_id < n_coef_rows:
                        coef_idx = pred_id
                    else:
                        # pred_id out of range — fall back to raw TF-IDF
                        logger.warning(
                            "_explain: pred_id %d out of range for coef_ (%d rows), using TF-IDF fallback",
                            pred_id, n_coef_rows
                        )
                        coef_idx = None
                    if coef_idx is not None:
                        scores = base_est.coef_[coef_idx][SBERT_DIM:] * tfidf_vec

        elif model_name == 'RandomForestClassifier':
            # feature_importances_ is global (not per-class) but still useful
            scores = _model.feature_importances_[SBERT_DIM:] * tfidf_vec

        elif model_name == 'MLPClassifier':
            # Use first-layer weights for the TF-IDF slice
            # coefs_[0] shape: (n_features, n_hidden)
            if _model.coefs_ and len(_model.coefs_) > 0:
                W = _model.coefs_[0][SBERT_DIM:, :]
                if W.ndim == 2 and W.shape[0] == len(tfidf_vec):
                    # Average across hidden units to get per-feature importance
                    scores = W.mean(axis=1) * tfidf_vec
                else:
                    scores = tfidf_vec  # fallback

        if scores is None:
            scores = tfidf_vec  # fallback: raw TF-IDF weight

        top_idx = np.argsort(np.abs(scores))[-top_n:][::-1]
        return [
            {'feature': str(feature_names[i]), 'value': round(float(scores[i]), 4)}
            for i in top_idx
            if abs(scores[i]) > 1e-6
        ]
    except Exception as exc:
        logger.warning("Explanation failed (%s)", type(exc).__name__)
        return []


# ---------------------------------------------------------------------------
# Semantic JD match — SBERT cosine similarity
# ---------------------------------------------------------------------------
def _jd_match(resume_text, jd):
    if not _ready or not jd.strip():
        return 0
    try:
        vecs   = _sbert.encode([resume_text, jd], convert_to_numpy=True,
                               normalize_embeddings=True, show_progress_bar=False)
        cosine = float(np.dot(vecs[0], vecs[1]))
        # Map cosine [-1, 1] to score [0, 100] with better calibration:
        # Only scores > 0.5 (somewhat similar) get meaningful scores
        if cosine <= 0:
            return 0
        elif cosine <= 0.3:
            return round(cosine * 100)  # 0-30 for weak similarity
        elif cosine <= 0.7:
            return round(30 + (cosine - 0.3) * 125)  # 30-80 for moderate
        else:
            return min(100, round(80 + (cosine - 0.7) * 333))  # 80-100 for strong
    except Exception as exc:
        logger.error("Job-description matching failed (%s)", type(exc).__name__)
        return 0


# ---------------------------------------------------------------------------
# Skill gap
# ---------------------------------------------------------------------------
_STOP = {
    'and','or','the','a','an','in','of','to','for','with','on','at','by',
    'is','are','be','will','you','we','our','your','their','have','has',
    'can','must','should','would',
    'strong','good','excellent','proven','using','work','working','team',
    'role','position','candidate','looking','seeking','required','preferred',
    'minimum','years','year','plus','least','equivalent','degree','field',
    'experience',
}

# Common tech terms that indicate a valid skill n-gram
_TECH_INDICATORS = {
    'python','java','javascript','typescript','react','angular','vue','django','flask',
    'fastapi','spring','node','express','aws','azure','gcp','docker','kubernetes',
    'sql','postgresql','mysql','mongodb','redis','kafka','spark','airflow',
    'tensorflow','pytorch','scikit','pandas','numpy','machine','learning',
    'git','github','gitlab','ci','cd','jenkins','terraform','ansible',
    'rest','graphql','api','microservices','linux','bash','shell',
    'html','css','tailwind','bootstrap','sass','webpack','vite',
    'testing','jest','pytest','cypress','selenium','playwright'
}

# Non-tech words that invalidate an n-gram if they dominate
_NON_TECH_WORDS = {
    'a','an','the','and','or','for','with','in','on','at','to','of','we','are',
    'looking','experience','years','year','plus','required','preferred','strong',
    'good','excellent','proven','work','working','role','position','candidate',
    'seeking','developer','engineer','programmer','software','senior','junior',
    'lead','principal','staff','head','manager','director','architect'
}

def _is_tech_ngram(ngram):
    """Check if n-gram looks like a technical skill."""
    words = ngram.split()
    # Must contain at least one known tech term
    has_tech = any(w in _TECH_INDICATORS for w in words)
    # Non-tech words should not be the majority
    non_tech_count = sum(1 for w in words if w in _NON_TECH_WORDS)
    return has_tech and non_tech_count < len(words) / 2


def _skill_gap(resume_skills, jd):
    """Returns (matched, missing) skill lists against the JD.
    Uses skill ontology for phrase matching to handle multi-word skills.
    Includes deduplication for aliases and overlapping n-grams."""
    if not jd.strip() or not resume_skills:
        return [], []

    # Flatten resume skills to lowercase set
    resume_flat = {s.lower() for sl in resume_skills.values() for s in sl}

    # Extract skills from JD using the same ontology
    jd_skills = find_skills(jd)
    jd_flat = {s.lower() for sl in jd_skills.values() for s in sl}

    # Also extract any remaining technical terms from JD (n-grams up to 3 words)
    jd_lower = jd.lower()
    import re
    words = re.findall(r'\b\w+(?:\.\w+)?\b', jd_lower)
    jd_ngrams = set()
    for n in range(1, 4):
        for i in range(len(words) - n + 1):
            ngram = ' '.join(words[i:i+n])
            if len(ngram) > 2:
                # Check if n-gram is entirely composed of stop words
                ngram_words = ngram.split()
                if all(w in _STOP for w in ngram_words):
                    continue
                if _is_tech_ngram(ngram):
                    jd_ngrams.add(ngram)

    # Combine ontology skills with filtered n-grams
    jd_all = jd_flat | jd_ngrams

    # Deduplicate: remove n-grams that are subsumed by longer matches
    # e.g., if "machine learning" is present, remove "machine" and "learning" as separate skills
    jd_all = _deduplicate_skills(jd_all)
    resume_flat = _deduplicate_skills(resume_flat)

    matched = sorted(resume_flat & jd_all)
    missing = sorted(jd_all - resume_flat)[:20]
    return matched, missing




def _skill_gap_okf(resume_okf, jd_okf):
    """
    Structured skill-gap comparison using OKFProfile objects instead of
    regex n-gram reconstruction from raw text.

    Returns (matched, missing) skill name lists — same shape/contract as
    the legacy _skill_gap() (sorted lists of lowercase strings), so it is
    a drop-in replacement at call sites.

    matched = intersection of resume skills and JD skills (both from the
              same skill_matcher ontology, so comparison is clean — no
              n-gram guessing, no false 'development with python'-style
              multi-word artifacts).
    missing = JD skills not present in the resume, capped at 20 to match
              the legacy function's behavior.
    """
    if jd_okf is None:
        return [], []

    resume_skills = resume_okf.skill_names() if resume_okf else set()
    jd_skills = jd_okf.skill_names()

    matched = sorted(resume_skills & jd_skills)
    missing = sorted(jd_skills - resume_skills)[:20]
    return matched, missing

def _deduplicate_skills(skill_set: set[str]) -> set[str]:
    """
    Deduplicate skills by removing subsumed n-grams.
    If a longer skill contains a shorter one, keep only the longer.
    e.g., {"machine learning", "machine", "learning"} -> {"machine learning"}
    """
    skills = sorted(skill_set, key=len, reverse=True)  # Longest first
    result = set()
    
    for skill in skills:
        # Check if this skill is already covered by a longer skill in result
        is_subsumed = False
        for existing in result:
            if skill in existing and skill != existing:
                # Check word boundaries to avoid false positives
                # e.g., "java" in "javascript" should not subsume
                skill_words = set(skill.split())
                existing_words = set(existing.split())
                if skill_words.issubset(existing_words):
                    is_subsumed = True
                    break
        if not is_subsumed:
            result.add(skill)
    
    return result


# ---------------------------------------------------------------------------
# Screening history (feeds dashboard charts)
# ---------------------------------------------------------------------------
def _log_history(result):
    """Append a minimal, ID-addressable screening record."""
    entry = {
        'ts': datetime.now(timezone.utc).isoformat(),
        'candidate_id': result.get('candidate_id'),
        'screening_id': result.get('screening_id'),
        'filename': result.get('filename', ''),
        'category': result.get('predicted_category', 'N/A'),
        'confidence': result.get('confidence', 0.0),
        'jd_match': result.get('jd_match_score', 0),
        'skills': {k: v[:5] for k, v in result.get('skills', {}).items()},
        'name': result.get('name'),
    }
    from api.history import append_history_entry
    append_history_entry(entry, max_records=500)



# ---------------------------------------------------------------------------
# File cleanup
# ---------------------------------------------------------------------------
def _cleanup(fp):
    try:
        if fp and os.path.exists(fp):
            os.remove(fp)
    except OSError as exc:
        logger.warning("Temporary-file cleanup failed (%s)", type(exc).__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
class ParseError(Exception):
    """A normalized document parsing failure with a machine-readable code."""

    def __init__(self, code: str, message: str | None = None):
        # A single-argument form remains compatible with older callers.
        if message is None:
            message = str(code)
            code = "parse_failed"
        super().__init__(message)
        self.code = code
        self.message = message


class ProcessingCancelled(Exception):
    """Raised at safe pipeline boundaries after a cancellation request."""


def _check_cancelled(cancel_event) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise ProcessingCancelled("Processing cancelled")


def _parse_error_for_extension(ext: str) -> ParseError:
    labels = {
        '.pdf': ('parse_pdf_failed', 'Unable to extract readable text from the PDF.'),
        '.docx': ('parse_docx_failed', 'Unable to extract readable text from the DOCX document.'),
        '.txt': ('parse_txt_failed', 'Unable to read text from the TXT document.'),
        '.png': ('parse_image_failed', 'Unable to extract readable text from the image.'),
        '.jpg': ('parse_image_failed', 'Unable to extract readable text from the image.'),
        '.jpeg': ('parse_image_failed', 'Unable to extract readable text from the image.'),
    }
    code, message = labels.get(ext, ('unsupported_format', 'Unsupported document format.'))
    return ParseError(code, message)


def _identity(candidate_id: str | None, screening_id: str | None) -> tuple[str, str]:
    return candidate_id or str(uuid.uuid4()), screening_id or str(uuid.uuid4())


def process_resume_file(
    filepath,
    job_description='',
    *,
    candidate_id: str | None = None,
    screening_id: str | None = None,
    cancellation_event=None,
):
    """Run the canonical screening pipeline for one document.

    The IDs travel with the result irrespective of filename, upload order or
    subsequent ranking. Cancellation is cooperative: the active document is
    stopped at the next pipeline boundary and its temp file is still cleaned.
    """
    candidate_id, screening_id = _identity(candidate_id, screening_id)
    if not filepath or not os.path.exists(filepath):
        return {
            'error': 'The uploaded document is no longer available.',
            'error_code': 'file_unavailable',
            'candidate_id': candidate_id,
            'screening_id': screening_id,
        }

    ext = os.path.splitext(filepath)[1].lower()
    try:
        _check_cancelled(cancellation_event)
        try:
            if ext == '.pdf':
                raw = extract_text_from_pdf(filepath)
            elif ext == '.docx':
                raw = extract_text_from_docx(filepath)
            elif ext in ('.png', '.jpg', '.jpeg'):
                raw = extract_text_from_image(filepath)
            elif ext == '.txt':
                with open(filepath, 'r', encoding='utf-8', errors='replace') as handle:
                    raw = handle.read()
            else:
                raise _parse_error_for_extension(ext)
        except ParseError:
            raise
        except Exception as exc:
            logger.warning("Document parser failed for %s (%s)", ext or 'unknown', type(exc).__name__)
            raise _parse_error_for_extension(ext) from None

        if not isinstance(raw, str) or not raw.strip() or raw.lstrip().startswith('Error'):
            raise _parse_error_for_extension(ext)

        _check_cancelled(cancellation_event)
        cleaned = clean_resume_text(raw)
        if not cleaned or not cleaned.strip():
            raise _parse_error_for_extension(ext)

        _check_cancelled(cancellation_event)
        if ext == '.pdf':
            features = parse_and_extract(filepath, use_nemotron=True)
        else:
            from nlp.nemotron_parse import _parse_with_local_fallback
            local_result = _parse_with_local_fallback(filepath)
            features = extract_all_features_enhanced(cleaned, raw, local_result)

        _check_cancelled(cancellation_event)
        category, confidence, pred_id = _predict(cleaned)
        model_identity = _model_identity()
        evaluation_status = _evaluation_status(category, confidence)
        jd_score = _jd_match(cleaned, job_description)
        explanation = _explain(cleaned, pred_id)

        _check_cancelled(cancellation_event)
        resume_okf = resume_to_okf(features, category, cleaned)
        features['okf'] = resume_okf.to_dict()

        jd_okf = None
        if job_description.strip():
            jd_skills = find_skills(job_description)
            jd_reqs = extract_jd_requirements(job_description)
            jd_okf = jd_to_okf(job_description, jd_skills, jd_reqs)
            features['jd_okf'] = jd_okf.to_dict()

        matched, missing = _skill_gap_okf(resume_okf, jd_okf)
        explanation_text = generate_explanation_text(
            predicted_category=category,
            confidence=confidence,
            matched_skills=matched,
            missing_skills=missing,
            experience=features.get('experience', {}),
            skills=features.get('skills', {}),
            jd_match_score=jd_score,
            jd_provided=bool(job_description.strip()),
        )

        _check_cancelled(cancellation_event)
        features.update({
            'candidate_id': candidate_id,
            'screening_id': screening_id,
            'predicted_category': category,
            'confidence': confidence,
            'evaluation_status': evaluation_status,
            **model_identity,
            'jd_match_score': jd_score,
            'explanation': explanation,
            'explanation_text': explanation_text,
            'matched_skills': matched,
            'missing_skills': missing,
            'filename': os.path.basename(filepath),
        })
        _log_history(features)
        return features

    except ProcessingCancelled:
        return {
            'candidate_id': candidate_id,
            'screening_id': screening_id,
            'filename': os.path.basename(filepath),
            'error': 'Processing cancelled.',
            'error_code': 'cancelled',
        }
    except ParseError as exc:
        logger.info("Document parsing rejected (%s)", exc.code)
        return {
            'candidate_id': candidate_id,
            'screening_id': screening_id,
            'filename': os.path.basename(filepath),
            'error': exc.message,
            'error_code': exc.code,
        }
    except Exception as exc:
        logger.error("Resume processing failed (%s)", type(exc).__name__)
        return {
            'candidate_id': candidate_id,
            'screening_id': screening_id,
            'filename': os.path.basename(filepath),
            'error': 'Resume processing failed. Check server logs for diagnostics.',
            'error_code': 'processing_failed',
        }
    finally:
        _cleanup(filepath)


def _batch_identity(identities: dict | None, filepath: str) -> dict:
    if not identities:
        return {}
    return (
        identities.get(filepath)
        or identities.get(os.path.abspath(filepath))
        or identities.get(os.path.basename(filepath))
        or {}
    )


def _batch_error_result(filepath: str, identity: dict, message: str, code: str) -> dict:
    candidate_id, screening_id = _identity(
        identity.get('candidate_id'), identity.get('screening_id')
    )
    return {
        'candidate_id': candidate_id,
        'screening_id': screening_id,
        'filename': os.path.basename(filepath),
        'name': 'N/A',
        'predicted_category': 'Parse Error' if code.startswith('parse_') else 'N/A',
        'confidence': 0.0,
        'jd_match_score': 0.0,
        'skills': {},
        'matched_skills': [],
        'missing_skills': [],
        'explanation': [],
        'explanation_text': '',
        'experience': {},
        'education': [],
        'location': None,
        'top_skills': '',
        'error': message,
        'error_code': code,
    }


def process_resume_batch(
    filepaths,
    job_description='',
    *,
    max_workers: int | None = None,
    cancellation_event=None,
    identities: dict | None = None,
):
    """Screen a batch concurrently through the same single-file pipeline.

    Results are collected against their input index and only then ranked; IDs,
    never upload order or filenames, preserve candidate/result association.
    """
    paths = list(filepaths or [])
    if not paths:
        return []

    if max_workers is None:
        try:
            max_workers = int(os.getenv('SMARTSCREEN_MAX_WORKERS', '4'))
        except ValueError:
            max_workers = 4
    workers = max(1, min(int(max_workers), 8, len(paths)))
    results_by_index: dict[int, dict] = {}
    future_to_index = {}
    executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix='smartscreen-screen')

    try:
        for index, filepath in enumerate(paths):
            identity = _batch_identity(identities, filepath)
            if cancellation_event is not None and cancellation_event.is_set():
                results_by_index[index] = _batch_error_result(
                    filepath, identity, 'Processing cancelled.', 'cancelled'
                )
                continue
            future = executor.submit(
                process_resume_file,
                filepath,
                job_description,
                candidate_id=identity.get('candidate_id'),
                screening_id=identity.get('screening_id'),
                cancellation_event=cancellation_event,
            )
            future_to_index[future] = index

        cancellation_applied = False
        for future in as_completed(future_to_index):
            if cancellation_event is not None and cancellation_event.is_set() and not cancellation_applied:
                cancellation_applied = True
                for pending in future_to_index:
                    if pending is not future and not pending.done():
                        pending.cancel()

            index = future_to_index[future]
            filepath = paths[index]
            identity = _batch_identity(identities, filepath)
            if future.cancelled():
                results_by_index[index] = _batch_error_result(
                    filepath, identity, 'Processing cancelled.', 'cancelled'
                )
                continue
            try:
                result = future.result()
                if not isinstance(result, dict):
                    result = _batch_error_result(
                        filepath, identity, 'Resume processing returned an invalid result.', 'invalid_result'
                    )
                if not result.get('candidate_id') or not result.get('screening_id'):
                    candidate_id, screening_id = _identity(
                        identity.get('candidate_id'), identity.get('screening_id')
                    )
                    result.setdefault('candidate_id', candidate_id)
                    result.setdefault('screening_id', screening_id)
                results_by_index[index] = result
            except CancelledError:
                results_by_index[index] = _batch_error_result(
                    filepath, identity, 'Processing cancelled.', 'cancelled'
                )
            except Exception as exc:
                logger.error("Batch worker failed (%s)", type(exc).__name__)
                results_by_index[index] = _batch_error_result(
                    filepath, identity, 'Resume processing failed. Check server logs for diagnostics.', 'processing_failed'
                )
    finally:
        executor.shutdown(wait=True, cancel_futures=bool(cancellation_event and cancellation_event.is_set()))
        # A file whose future was cancelled never entered process_resume_file,
        # so its staging file still needs cleanup here.
        for filepath in paths:
            _cleanup(filepath)

    results = [
        results_by_index.get(index) or _batch_error_result(
            filepath,
            _batch_identity(identities, filepath),
            'Processing cancelled.' if cancellation_event and cancellation_event.is_set() else 'Resume processing failed.',
            'cancelled' if cancellation_event and cancellation_event.is_set() else 'processing_failed',
        )
        for index, filepath in enumerate(paths)
    ]

    sort_key = (
        (lambda item: (item.get('jd_match_score', 0), item.get('confidence', 0)))
        if job_description.strip()
        else (lambda item: item.get('confidence', 0))
    )
    results.sort(key=sort_key, reverse=True)
    for rank, result in enumerate(results, 1):
        result['rank'] = rank
    return results

