"""SmartScreen AI technical-role resume classifier training pipeline.

This revision uses a canonical role taxonomy tailored to SmartScreen AI's
current plan. It loads local resume datasets only; job-posting datasets and
resume/JD-fit datasets are intentionally excluded from this classifier task.

Leakage controls in this revision:

- Records are flagged synthetic only by their source filename
  (``synthetic_tech_resumes.csv``). Non-synthetic-flagged status does NOT
  establish authenticity, upstream provenance, or licensing.
- The holdout/test set is built exclusively from non-synthetic-flagged
  source records. Synthetic rows are training-only.
- Model-selection cross-validation runs on the source-training partition
  only, never on a synthetic/source mixture.
- Classes whose only examples are synthetic require the explicit
  ``--allow-synthetic-only-classes`` opt-in and are marked
  TRAINING-ONLY — NO SOURCE TEST COVERAGE. They are never reported as
  independently evaluated.
- Exact normalized-text duplicates and conflicting-label duplicate groups
  are removed before splitting, and records sharing a template signature
  (project Deduplicator convention: shared 200-char normalized prefix) are
  kept in a single partition. Semantic near-duplicate leakage is NOT
  eliminated; this limitation is recorded in every audit and metadata file.

Run from the repository root:
    python -m models.train_model --audit-only
    python -m models.train_model --no-mlflow

Training outputs go to an experiment directory by default. They do NOT replace
production artifacts. Promote a model only after reviewing its data, metrics,
and compatibility with the application's inference taxonomy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import unicodedata
import warnings
from collections import Counter
from datetime import datetime, timezone
import uuid
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from tqdm import tqdm

from scipy import sparse
from sklearn.calibration import CalibratedClassifierCV
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import LinearSVC

warnings.filterwarnings("ignore", category=FutureWarning)

# ---------------------------------------------------------------------------
# Paths and run settings
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "external"
LABELED_DIR = ROOT / "data" / "labeled"
DEFAULT_SYNTHETIC_PATH = LABELED_DIR / "synthetic_tech_resumes.csv"
PSEUDO_PATH = LABELED_DIR / "pseudo_labeled_resumes.csv"
DEFAULT_OUTPUT_DIR = ROOT / "experiments" / "tech_role_classifier_v2"

SBERT_MODEL = "all-MiniLM-L6-v2"
SBERT_BATCH = 32
DEFAULT_MIN_SAMPLES_PER_CLASS = 20
DEFAULT_CV_FOLDS = 5
DEFAULT_TEST_SIZE = 0.20
RANDOM_STATE = 42

# A record is "synthetic-flagged" solely because it comes from this file.
# The complement ("non-synthetic-flagged") is a filename-based source
# attribution only; it is NOT evidence of authenticity or licensing.
SYNTHETIC_FILENAME = "synthetic_tech_resumes.csv"

# Template-signature length for the bounded near-duplicate diagnostic. This
# follows the project's Deduplicator convention (data/pipeline/filters.py:
# "template — shared 200-char normalized prefix").
TEMPLATE_SIGNATURE_LENGTH = 200

# Per-class readiness statuses.
STATUS_ZERO = "ZERO — NO EXAMPLES"
STATUS_LOW = "LOW — BELOW TOTAL SAMPLE MINIMUM"
STATUS_SYNTHETIC_ONLY = "SYNTHETIC-ONLY — TRAINING-ONLY, NOT INDEPENDENTLY EVALUATED"
STATUS_LIMITED = "LIMITED SOURCE SUPPORT — EVALUATION NOT RELIABLE"
STATUS_SOURCE_BACKED = "SOURCE-BACKED — HOLDOUT SUPPORT AVAILABLE"
STATUS_SOURCE_BACKED_NO_CV = "SOURCE-BACKED — INSUFFICIENT FOR REQUESTED CV"

PROVENANCE_NOTE = (
    "Non-synthetic-flagged status reflects filename-based source attribution only. "
    "Authenticity, upstream provenance, and licensing of non-synthetic-flagged records "
    "are NOT established by this pipeline and may remain unresolved."
)
NEAR_DUPLICATE_LIMITATION = (
    "Exact normalized-text duplicates and shared-prefix template groups are controlled, "
    "but semantic near-duplicates, paraphrases, and cross-dataset variations are NOT "
    "detected or eliminated. Near-duplicate/template leakage is therefore not ruled out."
)

log = logging.getLogger("smartscreen.training")

# ---------------------------------------------------------------------------
# Canonical taxonomy and preprocessing contract (shared with inference)
# ---------------------------------------------------------------------------
from models.role_taxonomy import (
    CANONICAL_ROLES, ROLE_ALIASES, canonicalize_role, get_category_mapping,
    TAXONOMY_VERSION,
)
from models.preprocessing import (
    clean_resume_text, PREPROCESSING_VERSION, PREPROCESSING_CONFIG,
)
from models.dataset_provenance import (
    fingerprint_frame, load_license_registry, license_record_for_path,
    license_summary, sha256_file,
)
from models.artifact_contract import build_artifact_manifest, write_artifact_manifest
from models.evaluation import calibration_metrics, abstention_metrics, fairness_metrics

# ---------------------------------------------------------------------------
# Logging and optional CV-fold configuration
# ---------------------------------------------------------------------------
def configure_logging(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    log.setLevel(logging.INFO)
    log.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)-8s %(message)s", "%H:%M:%S")
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    log.addHandler(stream_handler)
    file_handler = logging.FileHandler(output_dir / "training.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    log.addHandler(file_handler)


def configured_cv_folds() -> int:
    try:
        import yaml
        config_path = ROOT / "configs" / "model_config.yaml"
        if config_path.exists():
            cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            return max(2, int(cfg.get("training", {}).get("cv_folds", DEFAULT_CV_FOLDS)))
    except Exception as exc:
        log.warning("Could not read CV config; using %d folds (%s).", DEFAULT_CV_FOLDS, exc)
    return DEFAULT_CV_FOLDS


def configured_test_size() -> float:
    try:
        import yaml
        config_path = ROOT / "configs" / "model_config.yaml"
        if config_path.exists():
            cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            value = float(cfg.get("training", {}).get("test_size", DEFAULT_TEST_SIZE))
            if 0.0 < value < 1.0:
                return value
    except Exception as exc:
        log.warning("Could not read test-size config; using %.2f (%s).", DEFAULT_TEST_SIZE, exc)
    return DEFAULT_TEST_SIZE


# ---------------------------------------------------------------------------
# Resume-only dataset discovery and normalization
# ---------------------------------------------------------------------------
_TEXT_COLUMN_CANDIDATES = [
    "resume_str", "resume_text", "resume", "text", "cv_text", "cv",
    "summarized_resume", "resume_summary", "content",
]
_LABEL_COLUMN_CANDIDATES = ["category", "role", "job_title", "target_role"]

_NON_RESUME_PATH_TOKENS = (
    "job_post", "job-post", "job posting", "job_posting", "job-posting",
    "job_description", "job-description", "resume-job-description-fit",
    "resume_job_description_fit", "job_posts", "job-posts", "linkedin_jobs",
)
_EXCLUDED_FILE_STEMS = {
    "pseudo_labeled_resumes", "final_corpus_v2", "final_corpus_v3", "final_corpus_v4",
    "final_corpus_v5", "resume_classifier_corpus", "resume_classifier_corpus_v2",
}


def _is_non_resume_path(path: Path) -> bool:
    value = str(path).replace("\\", "/").lower()
    return any(token in value for token in _NON_RESUME_PATH_TOKENS)


def _find_column(columns, candidates) -> Optional[str]:
    by_lower = {str(c).strip().lower(): str(c) for c in columns}
    for candidate in candidates:
        if candidate in by_lower:
            return by_lower[candidate]
    return None


def _detect_resume_schema(path: Path) -> Optional[tuple[str, str]]:
    """Return (text column, role-label column) only for resume-shaped CSVs."""
    stem = path.stem.lower()
    if _is_non_resume_path(path) or stem in _EXCLUDED_FILE_STEMS:
        return None
    if stem.startswith(("test_", "debug_", "sample_", "output_", "classifier_output")):
        return None
    try:
        columns = pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns.tolist()
    except UnicodeDecodeError:
        try:
            columns = pd.read_csv(path, nrows=0, encoding="latin-1").columns.tolist()
        except Exception:
            return None
    except Exception:
        return None

    # A job-description column or fit/decision target indicates a different task,
    # not a resume role-label dataset. Job postings must never be merged here.
    lowered = {str(c).strip().lower() for c in columns}
    if any(c in lowered for c in ("jobpost", "job_posting", "job_description", "description")):
        if not ({"resume", "resume_str", "resume_text", "text"} & lowered):
            return None
    if {"resume", "job_description"}.issubset(lowered) or {"resume_text", "job_description"}.issubset(lowered):
        return None
    if "decision" in lowered and not ({"role", "category", "job_title"} & lowered):
        return None

    text_col = _find_column(columns, _TEXT_COLUMN_CANDIDATES)
    label_col = _find_column(columns, _LABEL_COLUMN_CANDIDATES)
    if not text_col or not label_col or text_col == label_col:
        return None
    return text_col, label_col


def clean_text(text: object) -> str:
    """Compatibility alias; training and inference now call one implementation."""
    return clean_resume_text(text)


def _source_identity(path: Path) -> str:
    """Return a dataset identity that distinguishes every input file.

    The identity is the POSIX-style path relative to the repository ``data/``
    root (falling back to the file stem when the file lives outside it). This
    prevents several distinct datasets that share a parent directory from
    being merged into a single source.
    """
    data_root = ROOT / "data"
    try:
        resolved = path.resolve()
        return resolved.relative_to(data_root).as_posix()
    except (ValueError, OSError):
        return path.stem


def _load_one_resume_csv(path: Path, min_text_length: int = 80) -> tuple[pd.DataFrame, dict]:
    schema = _detect_resume_schema(path)
    if schema is None:
        return pd.DataFrame(columns=["text", "category", "source", "is_synthetic", "raw_category"]), {
            "path": str(path), "status": "skipped_non_resume_or_unknown_schema", "rows_read": 0, "rows_kept": 0,
        }

    text_col, label_col = schema
    try:
        try:
            raw = pd.read_csv(path, usecols=[text_col, label_col], low_memory=False, on_bad_lines="skip", encoding="utf-8-sig")
        except UnicodeDecodeError:
            raw = pd.read_csv(path, usecols=[text_col, label_col], low_memory=False, on_bad_lines="skip", encoding="latin-1")
    except Exception as exc:
        return pd.DataFrame(columns=["text", "category", "source", "is_synthetic", "raw_category"]), {
            "path": str(path), "status": f"read_failed: {type(exc).__name__}", "rows_read": 0, "rows_kept": 0,
        }

    synthetic = path.name.lower() == SYNTHETIC_FILENAME
    source = _source_identity(path)
    accepted_rows = []
    rejection_counts = Counter()

    for text_value, label_value in raw[[text_col, label_col]].itertuples(index=False, name=None):
        if pd.isna(text_value) or pd.isna(label_value):
            rejection_counts["missing_text_or_label"] += 1
            continue
        text = clean_text(text_value)
        raw_label = str(label_value).strip()
        if len(text) < min_text_length:
            rejection_counts["text_too_short"] += 1
            continue
        canonical = canonicalize_role(raw_label, text)
        if canonical is None:
            rejection_counts[f"unmapped_or_out_of_scope:{raw_label[:80]}"] += 1
            continue
        accepted_rows.append({
            "text": text,
            "category": canonical,
            "raw_category": raw_label,
            "source": source,
            "source_path": str(path),
            "is_synthetic": synthetic,
        })

    frame = pd.DataFrame(accepted_rows, columns=["text", "category", "raw_category", "source", "source_path", "is_synthetic"])
    stats = {
        "path": str(path),
        "status": "loaded",
        "rows_read": int(len(raw)),
        "rows_kept": int(len(frame)),
        "is_synthetic": synthetic,
        "rejected": dict(rejection_counts.most_common(20)),
    }
    return frame, stats


def _discover_csvs(data_dir: Path, synthetic_path: Optional[Path]) -> list[Path]:
    paths: set[Path] = set()
    if data_dir.exists():
        for path in data_dir.rglob("*.csv"):
            try:
                paths.add(path.resolve())
            except OSError:
                continue
    if synthetic_path is not None and synthetic_path.exists():
        paths.add(synthetic_path.resolve())
    # The attached synthetic file may be copied to any reasonable location under
    # data/. Discover it by its unambiguous filename without ingesting all files
    # under data/labeled/ (which may contain derived corpora).
    data_root = ROOT / "data"
    if data_root.exists():
        for path in data_root.rglob("synthetic_tech_resumes.csv"):
            try:
                paths.add(path.resolve())
            except OSError:
                continue
    return sorted(paths, key=lambda p: str(p).lower())


def deduplicate_resumes(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if frame.empty:
        return frame, {"input_rows": 0, "exact_duplicates_removed": 0, "conflicting_duplicate_groups_removed": 0}
    work = frame.copy()
    work["text_hash"] = work["text"].map(lambda t: hashlib.sha256(re.sub(r"\s+", " ", str(t).lower()).strip().encode("utf-8")).hexdigest())
    # If the same normalized text has conflicting labels, exclude the entire group
    # rather than deciding its label based on source ordering.
    labels_per_hash = work.groupby("text_hash")["category"].nunique()
    conflicting_hashes = set(labels_per_hash[labels_per_hash > 1].index)
    conflict_rows = int(work["text_hash"].isin(conflicting_hashes).sum())
    work = work[~work["text_hash"].isin(conflicting_hashes)]
    before_unique = len(work)
    work = work.drop_duplicates(subset=["text_hash"], keep="first")
    duplicates_removed = before_unique - len(work)
    summary = {
        "input_rows": int(len(frame)),
        "exact_duplicates_removed": int(duplicates_removed),
        "conflicting_duplicate_groups_removed": int(len(conflicting_hashes)),
        "rows_in_conflicting_groups_removed": conflict_rows,
        "unique_rows": int(len(work)),
    }
    return work.drop(columns=["text_hash"]).reset_index(drop=True), summary


def template_signature(text: object) -> str:
    """Template signature used by the project's Deduplicator convention.

    Signature = SHA-256 prefix of the first TEMPLATE_SIGNATURE_LENGTH
    characters of the normalized (lowercased, whitespace-collapsed) text.
    Texts sharing this signature are treated as potentially templated and
    are kept in a single train/holdout partition. This is a bounded,
    prefix-based heuristic, not a semantic similarity measure.
    """
    normalized = " ".join(str(text).lower().split())
    return hashlib.sha256(normalized[:TEMPLATE_SIGNATURE_LENGTH].encode("utf-8")).hexdigest()[:16]


def near_duplicate_diagnostic(frame: pd.DataFrame) -> dict:
    """Bounded near-duplicate/template diagnostic over the deduplicated corpus.

    This reuses the existing project convention (shared 200-char normalized
    prefix, as in data/pipeline/filters.py ``Deduplicator``) rather than
    introducing a second, competing deduplication algorithm. It is a
    *diagnostic*: it does not establish the absence of semantic
    near-duplicates or paraphrased templates.
    """
    if frame.empty:
        return {
            "method": f"shared {TEMPLATE_SIGNATURE_LENGTH}-char normalized-prefix template signature",
            "multi_record_template_groups": 0,
            "records_in_multi_record_template_groups": 0,
            "source_records_in_multi_record_template_groups": 0,
            "synthetic_records_in_multi_record_template_groups": 0,
            "largest_template_group": 0,
            "limitation": NEAR_DUPLICATE_LIMITATION,
        }
    work = frame.copy()
    work["template_sig"] = work["text"].map(template_signature)
    sizes = work.groupby("template_sig").size()
    multi = sizes[sizes > 1]
    synthetic_in_multi = int(
        work[work["template_sig"].isin(multi.index) & work["is_synthetic"]].shape[0]
    )
    return {
        "method": f"shared {TEMPLATE_SIGNATURE_LENGTH}-char normalized-prefix template signature (project Deduplicator convention)",
        "multi_record_template_groups": int(len(multi)),
        "records_in_multi_record_template_groups": int(multi.sum()),
        "source_records_in_multi_record_template_groups": int(multi.sum()) - synthetic_in_multi,
        "synthetic_records_in_multi_record_template_groups": synthetic_in_multi,
        "largest_template_group": int(multi.max()) if len(multi) else 0,
        "limitation": NEAR_DUPLICATE_LIMITATION,
    }


def load_all_data(
    data_dir: Path = DATA_DIR,
    synthetic_path: Optional[Path] = None,
    include_pseudo_labeled: bool = False,
    min_text_length: int = 80,
    allow_unknown_licenses_experiment: bool = False,
    audit_only: bool = False,
) -> tuple[pd.DataFrame, list[dict], dict]:
    """Load only local resume-role CSVs; exclude job posts and resume/JD-fit data."""
    frames: list[pd.DataFrame] = []
    source_stats: list[dict] = []
    paths = _discover_csvs(data_dir, synthetic_path)
    if not paths:
        raise FileNotFoundError(
            f"No local CSV files found under {data_dir}. Download/copy resume datasets into data/external/ first."
        )

    for path in paths:
        # Avoid reloading pseudo labels or derived/final corpora as if they were raw sources.
        stem = path.stem.lower()
        if stem.startswith("pseudo_labeled") and not include_pseudo_labeled:
            source_stats.append({"path": str(path), "status": "skipped_pseudo_labels_disabled", "rows_read": 0, "rows_kept": 0})
            continue
        if "final_corpus" in stem or stem.startswith("resume_classifier_corpus"):
            source_stats.append({"path": str(path), "status": "skipped_derived_corpus", "rows_read": 0, "rows_kept": 0})
            continue
        license_info = license_record_for_path(path, ROOT / "data")
        if license_info.get("license_status") == "RESTRICTED":
            raise ValueError(f"Dataset license is marked RESTRICTED and cannot be used: {path}")
        if license_info.get("license_status") == "UNKNOWN" and not (allow_unknown_licenses_experiment or audit_only):
            raise ValueError(
                f"Dataset license is UNKNOWN for {path}. Add an evidence-backed entry to "
                "configs/dataset_license_registry.json or explicitly opt into an experiment with "
                "--allow-unknown-licenses-experiment. Promotion to production remains blocked."
            )
        frame, stats = _load_one_resume_csv(path, min_text_length=min_text_length)
        stats.update(license_info)
        source_stats.append(stats)
        if not frame.empty:
            log.info("Loaded %d eligible rows from %s", len(frame), path)
            frames.append(frame)
        elif stats.get("status") == "loaded":
            log.info("No eligible rows from %s; rejected counts: %s", path.name, stats.get("rejected", {}))

    if include_pseudo_labeled and PSEUDO_PATH.exists() and PSEUDO_PATH.resolve() not in paths:
        pseudo, pseudo_stats = _load_one_resume_csv(PSEUDO_PATH, min_text_length=min_text_length)
        pseudo_license = license_record_for_path(PSEUDO_PATH, ROOT / "data")
        if pseudo_license.get("license_status") == "RESTRICTED":
            raise ValueError("Pseudo-labelled data source is marked RESTRICTED and cannot be used.")
        if pseudo_license.get("license_status") == "UNKNOWN" and not allow_unknown_licenses_experiment:
            raise ValueError(
                "Pseudo-labelled data has UNKNOWN licensing. Add an evidence-backed registry entry "
                "or explicitly opt into an experiment with --allow-unknown-licenses-experiment."
            )
        pseudo_stats.update(pseudo_license)
        source_stats.append(pseudo_stats)
        if not pseudo.empty:
            pseudo["source"] = "pseudo_labeled"
            frames.append(pseudo)

    if not frames:
        raise ValueError(
            "No eligible resume rows were found. Verify that local source CSVs contain a resume-text column "
            "and a role/category column, and that the role labels map to the configured technical taxonomy."
        )

    combined = pd.concat(frames, ignore_index=True)
    combined, dedup_stats = deduplicate_resumes(combined)
    if combined.empty:
        raise ValueError("No records remain after duplicate/conflicting-label filtering.")

    log.info("Unique eligible resume rows: %d", len(combined))
    log.info("Source counts:\n%s", combined["source"].value_counts().to_string())
    log.info("Canonical class distribution:\n%s", combined["category"].value_counts().to_string())
    log.info("Synthetic-flagged rows: %d", int(combined["is_synthetic"].sum()))
    return combined.reset_index(drop=True), source_stats, dedup_stats


# ---------------------------------------------------------------------------
# Training/evaluation readiness plan and leakage-controlled split
# ---------------------------------------------------------------------------
def plan_class_partitions(
    frame: pd.DataFrame,
    min_samples_per_class: int,
    allow_synthetic_only_classes: bool = False,
    cv_folds_requested: int = DEFAULT_CV_FOLDS,
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = RANDOM_STATE,
) -> dict:
    """Compute per-class readiness and a deterministic leakage-controlled split.

    Policy (highest-priority controls first):

    - Only non-synthetic-flagged source records may enter the holdout.
    - A class needs at least ``min_samples_per_class`` source-flagged records
      to support an independent holdout. Classes with fewer keep all their
      source rows for training and are marked as insufficiently evaluated.
    - Synthetic rows are added to the training partition only, after the
      source train/holdout separation has been fixed.
    - Classes whose only examples are synthetic are included in a
      model-fitting run only when ``allow_synthetic_only_classes`` is true.
      They never acquire holdout coverage and never enter CV.
    - Records sharing a template signature are kept in a single partition.
    - Model-selection CV uses source-training rows of classes with enough
      rows and distinct template groups for the requested folds; the fold
      count is reduced (never below 2) only when needed to keep at least two
      classes, and any reduction is reported.

    Returns positional index arrays (for use with ``frame.iloc``).
    """
    work = frame.reset_index(drop=True).copy()
    work["template_sig"] = work["text"].map(template_signature)

    total_counts = work["category"].value_counts()
    source_counts = work.loc[~work["is_synthetic"], "category"].value_counts()
    synthetic_counts = work.loc[work["is_synthetic"], "category"].value_counts()

    included_roles: list[str] = []
    holdout_eligible_roles: list[str] = []
    for role in CANONICAL_ROLES:
        total = int(total_counts.get(role, 0))
        if total < min_samples_per_class:
            continue  # below total sample minimum: never trainable
        src = int(source_counts.get(role, 0))
        if src == 0:
            # Synthetic-only class: requires the explicit opt-in and is
            # training-only regardless.
            if allow_synthetic_only_classes:
                included_roles.append(role)
            continue
        included_roles.append(role)
        if src >= min_samples_per_class:
            holdout_eligible_roles.append(role)

    eligible_positions = set(
        work.index[work["category"].isin(holdout_eligible_roles) & ~work["is_synthetic"]]
    )
    sig_groups = {sig: set(int(i) for i in indices) for sig, indices in work.groupby("template_sig").groups.items()}

    # Per-class holdout targets, capped so every eligible class keeps the
    # majority of its source rows available for training.
    targets: dict[str, int] = {}
    for role in holdout_eligible_roles:
        n = int(source_counts[role])
        targets[role] = min(max(1, int(round(n * test_size))), max(1, n - 2))

    # Deterministic group order; template groups are assigned atomically.
    def _group_order(sig: str) -> str:
        return hashlib.sha256(f"{random_state}:{sig}".encode("utf-8")).hexdigest()

    holdout_positions: set[int] = set()
    holdout_counts: Counter = Counter()
    groups_forced_to_train = 0
    for sig in sorted(sig_groups, key=_group_order):
        members = sig_groups[sig]
        eligible_members = members & eligible_positions
        if not eligible_members:
            continue  # every member is train-by-policy already
        if members - eligible_members:
            # The template group also contains rows that can only be in
            # training (synthetic rows, or source rows of classes without
            # holdout eligibility). Keep the whole group in training so no
            # template crosses the train/holdout boundary.
            groups_forced_to_train += 1
            continue
        rows_per_class = Counter(work["category"].iloc[sorted(eligible_members)])
        if all(
            holdout_counts[role] + count <= targets[role]
            for role, count in rows_per_class.items()
        ):
            holdout_positions |= eligible_members
            holdout_counts.update(rows_per_class)

    holdout_indices = np.array(sorted(holdout_positions), dtype=int)
    source_train_positions = set(
        work.index[work["category"].isin(included_roles) & ~work["is_synthetic"]]
    ) - holdout_positions
    source_train_indices = np.array(sorted(source_train_positions), dtype=int)
    synthetic_train_indices = np.array(
        sorted(set(work.index[work["category"].isin(included_roles) & work["is_synthetic"]])),
        dtype=int,
    )
    train_indices = np.sort(np.concatenate([source_train_indices, synthetic_train_indices])).astype(int)

    # Model-selection CV population: source-training rows only.
    cv_source = work.loc[source_train_indices]
    requested_folds = max(2, int(cv_folds_requested))
    effective_folds: Optional[int] = None
    cv_roles: list[str] = []
    fold_reduction = {"requested": requested_folds, "effective": None, "reduced": False, "reason": ""}
    for folds in range(requested_folds, 1, -1):
        candidate_roles = []
        for role in included_roles:
            role_rows = cv_source[cv_source["category"] == role]
            if len(role_rows) >= folds and role_rows["template_sig"].nunique() >= folds:
                candidate_roles.append(role)
        if len(candidate_roles) >= 2:
            effective_folds = folds
            cv_roles = candidate_roles
            break
    if effective_folds is None:
        fold_reduction["reason"] = (
            "No pair of classes has enough source-training rows and distinct template groups "
            "for even 2-fold cross-validation on source data."
        )
    elif effective_folds < requested_folds:
        fold_reduction["reduced"] = True
        fold_reduction["reason"] = (
            f"Reduced from {requested_folds} to {effective_folds} folds so that at least two "
            "classes have sufficient source-training support."
        )
    fold_reduction["effective"] = effective_folds
    cv_indices = np.array([], dtype=int)
    if cv_roles:
        cv_indices = np.array(sorted(cv_source.index[cv_source["category"].isin(cv_roles)]), dtype=int)

    per_role: dict[str, dict] = {}
    for role in CANONICAL_ROLES:
        total = int(total_counts.get(role, 0))
        src = int(source_counts.get(role, 0))
        syn = int(synthetic_counts.get(role, 0))
        holdout_n = int(holdout_counts.get(role, 0))
        source_train_n = int((cv_source["category"] == role).sum())
        synthetic_train_n = int(syn) if role in included_roles else 0
        included = role in included_roles
        synthetic_only = src == 0 and syn > 0

        if total == 0:
            status = STATUS_ZERO
        elif total < min_samples_per_class:
            status = STATUS_LOW
        elif src == 0:
            status = STATUS_SYNTHETIC_ONLY
        elif src < min_samples_per_class:
            status = STATUS_LIMITED
        elif holdout_n == 0:
            # Count-eligible, but template grouping kept all of this class's
            # source rows in training; no independent holdout rows exist.
            status = STATUS_LIMITED
        elif role not in cv_roles:
            status = STATUS_SOURCE_BACKED_NO_CV
        else:
            status = STATUS_SOURCE_BACKED

        per_role[role] = {
            "total": total,
            "source_flagged": src,
            "synthetic": syn,
            "train_records": source_train_n + synthetic_train_n,
            "holdout_records": holdout_n,
            "status": status,
            "included_in_training": included,
            "independent_evaluation_possible": holdout_n > 0,
            "in_cv_population": role in cv_roles,
            "synthetic_only": synthetic_only,
            "holdout_blocked_by_template_grouping": bool(
                src >= min_samples_per_class and holdout_n == 0
            ),
        }

    return {
        "per_role": per_role,
        "included_roles": included_roles,
        "holdout_eligible_roles": holdout_eligible_roles,
        "holdout_roles": sorted(holdout_counts.keys()),
        "train_indices": train_indices,
        "source_train_indices": source_train_indices,
        "synthetic_train_indices": synthetic_train_indices,
        "holdout_indices": holdout_indices,
        "cv_indices": cv_indices,
        "cv_roles": cv_roles,
        "effective_cv_folds": effective_folds,
        "cv_fold_reduction": fold_reduction,
        "template_groups_forced_to_train": groups_forced_to_train,
        "near_duplicate": near_duplicate_diagnostic(frame),
        "split_strategy": (
            "Deterministic group-aware stratified split of non-synthetic-flagged source records; "
            "synthetic rows are added to training only after the source train/holdout separation; "
            "records sharing a template signature never cross partitions."
        ),
        "random_state": int(random_state),
        "test_size": float(test_size),
        "min_samples_per_class": int(min_samples_per_class),
        "allow_synthetic_only_classes": bool(allow_synthetic_only_classes),
    }


# ---------------------------------------------------------------------------
# Text embeddings and sparse hybrid features
# ---------------------------------------------------------------------------
def _hash_texts(texts) -> str:
    hasher = hashlib.sha256()
    for text in texts:
        encoded = str(text).encode("utf-8", errors="replace")
        hasher.update(len(encoded).to_bytes(8, "big"))
        hasher.update(encoded)
    return hasher.hexdigest()


def get_sbert_embeddings(texts, device: str, embedding_dir: Path, fp16: bool = True) -> np.ndarray:
    try:
        import torch
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Training requires torch and sentence-transformers. Install the project training dependencies before fitting a model.") from exc

    embedding_dir.mkdir(parents=True, exist_ok=True)
    embedding_path = embedding_dir / "sbert_embeddings.npy"
    hash_path = embedding_dir / "text_hash.json"
    expected_hash = _hash_texts(texts)

    if embedding_path.exists() and hash_path.exists():
        try:
            metadata = json.loads(hash_path.read_text(encoding="utf-8"))
            if metadata.get("hash") == expected_hash:
                cached = np.load(embedding_path, allow_pickle=False)
                if cached.ndim == 2 and cached.shape[0] == len(texts):
                    log.info("SBERT embedding cache hit: %s", embedding_path)
                    return cached.astype(np.float32, copy=False)
        except Exception as exc:
            log.warning("Ignoring invalid embedding cache (%s).", exc)

    sbert_device = device
    if device == "cuda" and torch.cuda.is_available():
        try:
            capability = torch.cuda.get_device_capability(0)
            if capability[0] >= 12:
                log.warning("Unsupported/untested CUDA capability %s for SBERT; falling back to CPU.", capability)
                sbert_device = "cpu"
        except Exception:
            pass

    log.info("Encoding %d resumes with %s on %s", len(texts), SBERT_MODEL, sbert_device)
    model = SentenceTransformer(SBERT_MODEL, device=sbert_device)
    if sbert_device == "cuda" and fp16:
        try:
            model.half()
        except RuntimeError as exc:
            log.warning("FP16 unavailable; using FP32 (%s)", exc)
    embeddings = model.encode(
        list(texts),
        batch_size=SBERT_BATCH,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    ).astype(np.float32)
    np.save(embedding_path, embeddings, allow_pickle=False)
    hash_path.write_text(json.dumps({"hash": expected_hash, "shape": list(embeddings.shape)}, indent=2), encoding="utf-8")
    return embeddings


def fit_hybrid(tr_texts, emb_train):
    """Fit data-dependent feature transformations on the training partition only."""
    log.info("Building TF-IDF features (word n-grams 1–2, max_features=6000)")
    vectorizer = TfidfVectorizer(
        analyzer="word",
        ngram_range=(1, 2),
        max_features=6000,
        sublinear_tf=True,
        stop_words="english",
        min_df=2,
        max_df=0.95,
        dtype=np.float32,
    )
    tfidf_train = vectorizer.fit_transform(tr_texts)
    scaler = StandardScaler()
    emb_train_scaled = scaler.fit_transform(emb_train).astype(np.float32)
    x_train = sparse.hstack([sparse.csr_matrix(emb_train_scaled), tfidf_train], format="csr", dtype=np.float32)
    log.info("Hybrid feature shapes: train=%s", x_train.shape)
    return x_train, vectorizer, scaler


def transform_hybrid(te_texts, emb_test, vectorizer, scaler):
    """Transform held-out texts with training-fitted feature transformations."""
    tfidf_test = vectorizer.transform(te_texts)
    emb_test_scaled = scaler.transform(emb_test).astype(np.float32)
    x_test = sparse.hstack([sparse.csr_matrix(emb_test_scaled), tfidf_test], format="csr", dtype=np.float32)
    return x_test


def get_device() -> tuple[str, bool]:
    try:
        import torch
    except ImportError:
        log.warning("PyTorch is not installed; CPU embedding/training cannot proceed.")
        return "cpu", False
    if torch.cuda.is_available():
        try:
            name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
            log.info("GPU: %s (%.1f GB VRAM)", name, vram)
            return "cuda", True
        except Exception as exc:
            log.warning("CUDA reported available but device inspection failed; using CPU (%s)", exc)
    log.warning("No GPU available; using CPU.")
    return "cpu", False


def candidates():
    return {
        "LinearSVC": CalibratedClassifierCV(
            LinearSVC(C=1.0, class_weight="balanced", max_iter=5000, dual=False), cv=3
        ),
        "LogisticRegression": LogisticRegression(
            C=1.0, max_iter=700, class_weight="balanced", solver="lbfgs", n_jobs=1
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=100,
            max_depth=20,
            class_weight="balanced_subsample",
            n_jobs=1,
            random_state=RANDOM_STATE,
        ),
    }


def compare_models(cv_texts, cv_embeddings, y_cv, groups, cv_folds: int) -> tuple[pd.DataFrame, str]:
    """Group-aware CV with *all fitted preprocessing inside each fold*.

    SBERT embeddings come from the fixed pretrained encoder. TF-IDF vocabulary
    and embedding scaler are fitted only on each fold's training partition.
    """
    cv_texts = list(cv_texts)
    cv_embeddings = np.asarray(cv_embeddings)
    y_cv = np.asarray(y_cv)
    groups = np.asarray(groups)
    if len(np.unique(y_cv)) < 2:
        raise ValueError("Model-selection CV requires at least two classes in the source-training population.")
    splitter = StratifiedGroupKFold(n_splits=cv_folds, shuffle=True, random_state=RANDOM_STATE)
    splits = list(splitter.split(np.zeros(len(y_cv)), y_cv, groups))
    results = []
    for name, base_estimator in tqdm(candidates().items(), desc="Model comparison", unit="model"):
        fold_scores = []
        try:
            for fold_number, (train_idx, valid_idx) in enumerate(splits, start=1):
                # Critical leakage guard: fit TF-IDF and scaler on fold train only.
                x_train, fold_vectorizer, fold_scaler = fit_hybrid(
                    [cv_texts[i] for i in train_idx], cv_embeddings[train_idx]
                )
                x_valid = transform_hybrid(
                    [cv_texts[i] for i in valid_idx], cv_embeddings[valid_idx],
                    fold_vectorizer, fold_scaler,
                )
                estimator = clone(base_estimator)
                estimator.fit(x_train, y_cv[train_idx])
                predictions = estimator.predict(x_valid)
                evaluated_labels = np.unique(y_cv[valid_idx])
                score = f1_score(
                    y_cv[valid_idx], predictions, labels=evaluated_labels,
                    average="macro", zero_division=0,
                )
                fold_scores.append(float(score))
                log.info("%s fold %d/%d macro-F1=%.4f", name, fold_number, len(splits), score)
            results.append({
                "model": name,
                "mean_macro_f1": float(np.mean(fold_scores)),
                "std_macro_f1": float(np.std(fold_scores)),
                "cv_status": "ok",
                "fold_scores": fold_scores,
                "preprocessing_fit_scope": "each fold training partition only",
            })
        except Exception as exc:
            results.append({
                "model": name, "mean_macro_f1": float("nan"),
                "std_macro_f1": float("nan"),
                "cv_status": f"failed: {type(exc).__name__}",
                "fold_scores": fold_scores,
                "preprocessing_fit_scope": "each fold training partition only",
            })
            log.warning("%s failed source-only CV and is excluded (%s).", name, type(exc).__name__)
    cv_df = pd.DataFrame(results).sort_values(
        "mean_macro_f1", ascending=False, na_position="last"
    ).reset_index(drop=True)
    ok = cv_df[cv_df["cv_status"] == "ok"]
    if ok.empty:
        raise ValueError("Every candidate failed fold-local source-only CV; refusing model selection.")
    best_name = str(ok.iloc[0]["model"])
    log.info("Best CV model: %s (macro-F1 %.4f)", best_name, ok.iloc[0]["mean_macro_f1"])
    return cv_df, best_name


def save_reports(model, x_holdout, y_holdout, encoder, cv_df, reports_dir: Path, evaluation_meta: dict) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    reports_dir.mkdir(parents=True, exist_ok=True)
    y_pred = model.predict(x_holdout)

    # Identify evaluated classes (those with ground-truth support in holdout)
    evaluated_labels = np.unique(y_holdout)
    evaluated_names = [str(encoder.classes_[int(i)]) for i in evaluated_labels]
    all_class_names = [str(c) for c in encoder.classes_]
    without_coverage = list(evaluation_meta["classes_without_independent_test_coverage"])

    # Track predictions into classes without holdout support
    uncovered_labels = [i for i, c in enumerate(encoder.classes_) if c in without_coverage]
    preds_into_uncovered = int(np.isin(y_pred, uncovered_labels).sum())
    total_holdout = len(y_holdout)
    uncovered_pred_rate = preds_into_uncovered / total_holdout if total_holdout > 0 else 0.0

    # Accuracy is computed over ALL predictions (including those into uncovered classes)
    # This correctly penalizes predictions into classes with no ground-truth support
    acc = float(accuracy_score(y_holdout, y_pred))

    # Macro-F1 and weighted-F1 are computed ONLY over evaluated classes
    # Predictions into uncovered classes are excluded from these F1 calculations
    macro_f1 = float(f1_score(y_holdout, y_pred, labels=evaluated_labels, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_holdout, y_pred, labels=evaluated_labels, average="weighted", zero_division=0))

    report_text = classification_report(
        y_holdout, y_pred, labels=evaluated_labels, target_names=evaluated_names, zero_division=0
    )
    report_dict = classification_report(
        y_holdout, y_pred, labels=evaluated_labels, target_names=evaluated_names,
        output_dict=True, zero_division=0,
    )

    try:
        holdout_probabilities = model.predict_proba(x_holdout)
        calibration_report = calibration_metrics(y_holdout, holdout_probabilities)
        abstention_report = abstention_metrics(y_holdout, y_pred, holdout_probabilities)
    except Exception as exc:
        holdout_probabilities = None
        calibration_report = {"status": "NOT_ASSESSED", "reason": f"Probability output unavailable ({type(exc).__name__})."}
        abstention_report = {"status": "NOT_ASSESSED", "reason": f"Probability output unavailable ({type(exc).__name__}).", "ood_status": "NOT_ASSESSED"}
    fairness_report = fairness_metrics(y_holdout, y_pred, group_labels=None)
    (reports_dir / "calibration_report.json").write_text(
        json.dumps(calibration_report, indent=2, cls=_StrictJSONEncoder), encoding="utf-8"
    )
    (reports_dir / "abstention_report.json").write_text(
        json.dumps(abstention_report, indent=2, cls=_StrictJSONEncoder), encoding="utf-8"
    )
    (reports_dir / "fairness_audit.json").write_text(
        json.dumps(fairness_report, indent=2, cls=_StrictJSONEncoder), encoding="utf-8"
    )

    log.info(
        "Source-only holdout metrics: accuracy=%.4f macro-F1=%.4f weighted-F1=%.4f "
        "(evaluated classes: %d/%d, predictions into uncovered classes: %d/%.2f%%)",
        acc, macro_f1, weighted_f1, len(evaluated_names), evaluation_meta["classes_in_trained_model"],
        preds_into_uncovered, uncovered_pred_rate * 100,
    )
    log.info(
        "Classes WITHOUT independent test coverage (NOT EVALUATED): %s",
        ", ".join(without_coverage) if without_coverage else "none",
    )

    coverage_text = (
        "EVALUATION POPULATION — SOURCE-ONLY HOLDOUT (non-synthetic-flagged records)\n"
        f"Classes in trained experimental model: {evaluation_meta['classes_in_trained_model']}\n"
        f"Classes with source-backed holdout support (evaluated): {len(evaluated_names)}\n"
        f"Classes WITHOUT independent test coverage (NOT EVALUATED — no per-class metric is reported for them): "
        f"{len(without_coverage)} -> {', '.join(without_coverage) if without_coverage else 'none'}\n"
        f"Holdout rows: {len(y_holdout)} (synthetic rows in holdout: 0)\n"
        f"Train rows: source-flagged={evaluation_meta['train_rows_source']}, synthetic-flagged={evaluation_meta['train_rows_synthetic']}\n"
        f"Predictions into uncovered classes: {preds_into_uncovered} ({uncovered_pred_rate:.2%})\n"
        f"Accuracy is computed over ALL {total_holdout} holdout rows (including {preds_into_uncovered} predictions into uncovered classes).\n"
        f"Macro-F1 is computed over the {len(evaluated_names)} evaluated classes only.\n"
        f"Weighted-F1 is computed over the {len(evaluated_names)} evaluated classes only.\n"
        f"Model-selection CV population: {evaluation_meta['cv_rows']} source-training rows across "
        f"{len(evaluation_meta['cv_roles'])} roles at {evaluation_meta['cv_folds']} folds "
        "(synthetic rows excluded from CV).\n"
        f"LIMITATION: {NEAR_DUPLICATE_LIMITATION}\n"
    )
    (reports_dir / "classification_report.txt").write_text(
        f"{coverage_text}\nAccuracy: {acc:.4f}\nMacro-F1 (evaluated classes only): {macro_f1:.4f}\n"
        f"Weighted-F1 (evaluated classes only): {weighted_f1:.4f}\n\n{report_text}", encoding="utf-8"
    )
    (reports_dir / "classification_report.json").write_text(
        json.dumps(
            {
                "coverage": {
                    "evaluation_population": "source-only holdout (non-synthetic-flagged records)",
                    "classes_in_trained_model": evaluation_meta["classes_in_trained_model"],
                    "evaluated_classes": evaluated_names,
                    "classes_without_independent_test_coverage": without_coverage,
                    "holdout_rows": int(len(y_holdout)),
                    "synthetic_rows_in_holdout": 0,
                    "predictions_into_uncovered_classes": preds_into_uncovered,
                    "uncovered_prediction_rate": round(uncovered_pred_rate, 4),
                    "cv_population_roles": evaluation_meta["cv_roles"],
                    "cv_population_rows": evaluation_meta["cv_rows"],
                    "cv_folds": evaluation_meta["cv_folds"],
                    "limitation": NEAR_DUPLICATE_LIMITATION,
                },
                "metrics": report_dict,
                "accuracy": acc,
                "macro_f1": macro_f1,
                "weighted_f1": weighted_f1,
                "accuracy_population": f"all {total_holdout} holdout rows (including predictions into uncovered classes)",
                "macro_f1_population": f"evaluated classes only ({len(evaluated_names)} classes with holdout support)",
                "weighted_f1_population": f"evaluated classes only ({len(evaluated_names)} classes with holdout support)",
            },
            indent=2,
            cls=_StrictJSONEncoder,
        ),
        encoding="utf-8",
    )
    (reports_dir / "model_comparison.csv").write_text(cv_df.to_csv(index=False), encoding="utf-8")

    cm = confusion_matrix(y_holdout, y_pred, labels=evaluated_labels)
    size = max(8, min(24, len(evaluated_names) * 0.6))
    tick_positions = np.arange(len(evaluated_names))
    fig, ax = plt.subplots(figsize=(size, size))
    image = ax.imshow(cm, interpolation="nearest", aspect="auto")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    ax.set_xticks(tick_positions, evaluated_names, rotation=90, fontsize=7)
    ax.set_yticks(tick_positions, evaluated_names, fontsize=7)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(f"Source-only holdout (accuracy={acc:.3f}, macro-F1={macro_f1:.3f}, {len(evaluated_names)} evaluated classes)")
    fig.tight_layout()
    fig.savefig(reports_dir / "confusion_matrix.png", dpi=140)
    plt.close(fig)

    class_f1 = {name: float(report_dict[name]["f1-score"]) for name in evaluated_names}
    sorted_items = sorted(class_f1.items(), key=lambda item: item[1])
    fig, ax = plt.subplots(figsize=(10, max(5, len(sorted_items) * 0.28)))
    ax.barh([item[0] for item in sorted_items], [item[1] for item in sorted_items])
    ax.set_xlim(0, 1)
    ax.set_xlabel("F1 score")
    ax.set_title("Per-class F1 (source-only holdout, evaluated classes only)")
    fig.tight_layout()
    fig.savefig(reports_dir / "per_class_f1.png", dpi=140)
    plt.close(fig)

    ok_cv = cv_df[cv_df["cv_status"] == "ok"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(ok_cv["model"], ok_cv["mean_macro_f1"], xerr=ok_cv["std_macro_f1"], capsize=4)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Macro-F1")
    ax.set_title(f"Cross-validation (source-training only, {evaluation_meta['cv_folds']} folds)")
    fig.tight_layout()
    fig.savefig(reports_dir / "model_comparison.png", dpi=140)
    plt.close(fig)

    return {
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "calibration": calibration_report,
        "abstention": abstention_report,
        "fairness": fairness_report,
        "ood_assessment": "NOT_ASSESSED: confidence-threshold abstention is not an OOD detector",
        "holdout_rows": int(len(y_holdout)),
        "synthetic_rows_in_holdout": 0,
        "classes_in_trained_model": int(evaluation_meta["classes_in_trained_model"]),
        "classes_with_source_backed_holdout_support": int(len(evaluated_names)),
        "evaluated_classes": evaluated_names,
        "classes_without_independent_test_coverage": without_coverage,
        "per_class_holdout_support": {
            name: int(report_dict[name]["support"]) for name in evaluated_names
        },
        "predictions_into_uncovered_classes": preds_into_uncovered,
        "uncovered_prediction_rate": round(uncovered_pred_rate, 4),
        "evaluation_population": "source-only holdout (non-synthetic-flagged records); macro-F1 computed over evaluated classes only",
        "evaluation_limitation": (
            f"Evaluation covers {len(evaluated_names)} of {evaluation_meta['classes_in_trained_model']} "
            "trained classes on non-synthetic-flagged source records; "
            + NEAR_DUPLICATE_LIMITATION
        ),
        "accuracy_population": f"all {total_holdout} holdout rows (including predictions into uncovered classes)",
        "macro_f1_population": f"evaluated classes only ({len(evaluated_names)} classes with holdout support)",
        "weighted_f1_population": f"evaluated classes only ({len(evaluated_names)} classes with holdout support)",
        "cv_population": {
            "rows": int(evaluation_meta["cv_rows"]),
            "roles": list(evaluation_meta["cv_roles"]),
            "folds": int(evaluation_meta["cv_folds"]),
            "synthetic_rows": 0,
        },
    }


def print_class_audit(
    frame: pd.DataFrame,
    plan: dict,
    min_samples_per_class: int,
    source_stats: list,
    dedup_stats: dict,
) -> None:
    per_role = plan["per_role"]
    roles_represented = [r for r in CANONICAL_ROLES if per_role[r]["total"] > 0]
    meeting_minimum = [r for r in CANONICAL_ROLES if per_role[r]["total"] >= min_samples_per_class]
    source_backed = [r for r in CANONICAL_ROLES if per_role[r]["independent_evaluation_possible"]]
    synthetic_only = [
        r for r in CANONICAL_ROLES
        if per_role[r]["synthetic_only"] and per_role[r]["total"] >= min_samples_per_class
    ]
    zero_roles = [r for r in CANONICAL_ROLES if per_role[r]["total"] == 0]
    below_minimum = [r for r in CANONICAL_ROLES if 0 < per_role[r]["total"] < min_samples_per_class]

    print("\nCANONICAL ROLE COVERAGE AUDIT")
    print(f"Unique eligible resume rows: {len(frame)}")
    print(f"Non-synthetic-flagged source rows: {int((~frame['is_synthetic']).sum())}")
    print(f"Synthetic-flagged rows: {int(frame['is_synthetic'].sum())}")
    print(f"Canonical roles configured: {len(CANONICAL_ROLES)}")
    print(f"Canonical roles represented: {len(roles_represented)}")
    print(f"Roles meeting total sample minimum ({min_samples_per_class}): {len(meeting_minimum)}")
    print(f"Roles with independent source-test support: {len(source_backed)}")
    print(f"Roles with zero examples: {len(zero_roles)}")
    print(f"Nonzero roles below total sample minimum: {len(below_minimum)}")
    print(f"Synthetic-only roles meeting total minimum: {len(synthetic_only)}")
    print(
        "Synthetic-only classes included in this run: "
        + ("yes (--allow-synthetic-only-classes supplied)" if plan["allow_synthetic_only_classes"] else "no (requires --allow-synthetic-only-classes)")
    )
    print(f"Provenance note: {PROVENANCE_NOTE}")

    print("\nSOURCE ATTRIBUTION (acceptance counts per input file, pre-deduplication)")
    for stat in source_stats:
        rejected = stat.get("rejected", {}) or {}
        rows_read = int(stat.get("rows_read", 0))
        rows_kept = int(stat.get("rows_kept", 0))
        is_syn = bool(stat.get("is_synthetic", False))
        print(f"- {stat['path']}")
        print(
            f"    status={stat['status']}, rows_read={rows_read}, accepted={rows_kept}, "
            f"rejected={rows_read - rows_kept}, synthetic_flagged={rows_kept if is_syn else 0}"
        )
        for label, count in rejected.items():
            print(f"    rejected_label: {label} = {count}")

    print("\nPER-CLASS TRAINING AND EVALUATION READINESS")
    print("Role | Total | Source-flagged | Synthetic | Train | Holdout | Trainable | Status")
    print("---|---:|---:|---:|---:|---:|---|---")
    for role in CANONICAL_ROLES:
        info = per_role[role]
        if not info["included_in_training"]:
            trainable = "no"
        elif info["synthetic_only"]:
            trainable = "yes (training-only)"
        else:
            trainable = "yes"
        print(
            f"{role} | {info['total']} | {info['source_flagged']} | {info['synthetic']} | "
            f"{info['train_records']} | {info['holdout_records']} | {trainable} | {info['status']}"
        )

    print("\nSPLIT AND LEAKAGE CONTROLS")
    print(f"Source-only holdout rows: {len(plan['holdout_indices'])}; synthetic rows in holdout: 0 (by construction)")
    print(
        f"Training rows: {len(plan['train_indices'])} "
        f"({len(plan['source_train_indices'])} source-flagged + {len(plan['synthetic_train_indices'])} synthetic-flagged, training-only)"
    )
    print(
        f"Exact duplicate control: {dedup_stats.get('exact_duplicates_removed', 0)} exact duplicates removed; "
        f"{dedup_stats.get('conflicting_duplicate_groups_removed', 0)} conflicting-label duplicate groups "
        f"({dedup_stats.get('rows_in_conflicting_groups_removed', 0)} rows) excluded before splitting."
    )
    print(
        f"Template-group control: {plan['template_groups_forced_to_train']} template groups kept wholly in training "
        "so shared-prefix records cannot cross the train/holdout boundary."
    )
    near = plan["near_duplicate"]
    print(
        f"Near-duplicate diagnostic: {near['multi_record_template_groups']} multi-record template groups covering "
        f"{near['records_in_multi_record_template_groups']} records "
        f"(source-flagged: {near['source_records_in_multi_record_template_groups']}, "
        f"synthetic-flagged: {near['synthetic_records_in_multi_record_template_groups']})."
    )
    print(f"Near-duplicate limitation: {near['limitation']}")
    if plan["effective_cv_folds"] is None:
        print(f"Model-selection CV: NOT POSSIBLE — {plan['cv_fold_reduction']['reason']}")
    else:
        red = plan["cv_fold_reduction"]
        note = f" ({red['reason']})" if red["reduced"] else ""
        print(
            f"Model-selection CV: {plan['effective_cv_folds']} folds over {len(plan['cv_roles'])} roles and "
            f"{len(plan['cv_indices'])} source-training rows{note}."
        )
        print(f"CV roles: {', '.join(plan['cv_roles'])}")
    print(
        f"Deterministic split: random_state={plan['random_state']}, test_size={plan['test_size']}. "
        "Synthetic-only classes never receive independent test coverage."
    )


def build_data_audit(
    frame: pd.DataFrame,
    source_stats: list,
    dedup_stats: dict,
    dedup_after_clean: dict,
    plan: dict,
    min_samples_per_class: int,
    data_dir: Path,
) -> dict:
    """Assemble the non-content data-audit metadata (never resume text)."""
    source_file_entries = []
    for stat in source_stats:
        rows_read = int(stat.get("rows_read", 0))
        rows_kept = int(stat.get("rows_kept", 0))
        is_syn = bool(stat.get("is_synthetic", False))
        license_info = license_record_for_path(Path(stat["path"]), ROOT / "data")
        source_path = Path(stat["path"])
        file_hash = sha256_file(source_path) if source_path.is_file() else None
        source_file_entries.append({
            "path": stat["path"],
            "file_size_bytes": source_path.stat().st_size if source_path.is_file() else None,
            "file_sha256": file_hash,
            **license_info,
            "identity": _source_identity(Path(stat["path"])),
            "status": stat["status"],
            "rows_read": rows_read,
            "accepted_rows": rows_kept,
            "rejected_rows": rows_read - rows_kept,
            "accepted_synthetic_flagged_rows": rows_kept if is_syn else 0,
            "accepted_non_synthetic_flagged_rows": 0 if is_syn else rows_kept,
            "rejected_by_label": stat.get("rejected", {}) or {},
        })

    per_source: dict[str, dict] = {}
    for (source, is_syn), count in frame.groupby(["source", "is_synthetic"]).size().items():
        bucket = per_source.setdefault(
            str(source), {"total": 0, "synthetic_flagged": 0, "non_synthetic_flagged": 0}
        )
        bucket["total"] += int(count)
        if bool(is_syn):
            bucket["synthetic_flagged"] += int(count)
        else:
            bucket["non_synthetic_flagged"] += int(count)

    per_role = plan["per_role"]
    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset_fingerprint_sha256": fingerprint_frame(frame),
        "data_dir": str(data_dir),
        "provenance_note": PROVENANCE_NOTE,
        "authenticity": (
            "unverified — the synthetic flag is filename-based; non-synthetic-flagged records are "
            "NOT established as authentic, original human-written, or licensed"
        ),
        "min_samples_per_class": int(min_samples_per_class),
        "source_files": source_file_entries,
        "licensing_summary": license_summary(source_file_entries),
        "dedup_before_cleaning": dedup_stats,
        "dedup_after_cleaning": dedup_after_clean,
        "rows_after_cleaning_and_dedup": int(len(frame)),
        "source_counts_post_dedup": per_source,
        "synthetic_rows": int(frame["is_synthetic"].sum()),
        "non_synthetic_flagged_rows": int((~frame["is_synthetic"]).sum()),
        "class_readiness": per_role,
        "roles_represented": [r for r in CANONICAL_ROLES if per_role[r]["total"] > 0],
        "classes_with_no_samples": [r for r in CANONICAL_ROLES if per_role[r]["total"] == 0],
        "roles_with_independent_source_test_support": [
            r for r in CANONICAL_ROLES if per_role[r]["independent_evaluation_possible"]
        ],
        "synthetic_only_roles": [
            r for r in CANONICAL_ROLES
            if per_role[r]["synthetic_only"] and per_role[r]["total"] >= min_samples_per_class
        ],
        "split_plan": {
            "strategy": plan["split_strategy"],
            "random_state": plan["random_state"],
            "test_size": plan["test_size"],
            "source_train_rows": int(len(plan["source_train_indices"])),
            "synthetic_train_rows": int(len(plan["synthetic_train_indices"])),
            "total_train_rows": int(len(plan["train_indices"])),
            "holdout_rows_source_only": int(len(plan["holdout_indices"])),
            "synthetic_rows_in_holdout": 0,
            "holdout_roles": plan["holdout_roles"],
            "template_groups_forced_to_train": plan["template_groups_forced_to_train"],
        },
        "model_selection_cv": {
            "population": "source-training partition only (synthetic rows excluded)",
            "roles": plan["cv_roles"],
            "rows": int(len(plan["cv_indices"])),
            "folds_requested": plan["cv_fold_reduction"]["requested"],
            "folds_effective": plan["effective_cv_folds"],
            "fold_reduction": plan["cv_fold_reduction"],
        },
        "near_duplicate_template_diagnostic": plan["near_duplicate"],
        "excluded_training_tasks": ["job postings", "resume/job-description fit classification"],
        "synthetic_alias_policy": {
            "AI Engineer absorbs": ["ML Engineer", "Machine Learning Engineer", "NLP Engineer", "Computer Vision Engineer"],
            "MLOps Engineer remains separate": True,
        },
    }


class _StrictJSONEncoder(json.JSONEncoder):
    """JSON encoder that serializes NaN/Inf as null for strict JSON compliance."""

    def iterencode(self, o, _one_shot=False):
        # Replace NaN and Infinity with null before encoding
        def _sanitize(obj):
            if isinstance(obj, float):
                if obj != obj or obj in (float("inf"), float("-inf")):  # NaN or Inf
                    return None
            elif isinstance(obj, dict):
                return {k: _sanitize(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [_sanitize(v) for v in obj]
            return obj
        return super().iterencode(_sanitize(o), _one_shot)


def _write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, cls=_StrictJSONEncoder),
        encoding="utf-8",
    )


def load_independent_holdout(
    holdout_dir: Path,
    training_dir: Path,
    training_frame: pd.DataFrame,
    *,
    allow_unknown_licenses_experiment: bool = False,
    min_text_length: int = 80,
) -> tuple[pd.DataFrame, dict]:
    """Load a separate, explicitly supplied evaluation source set.

    This directory must be separate from the training directory. Synthetic
    filename-flagged rows, identical source files, exact-text overlaps, and
    shared project template signatures across train/holdout are rejected.
    Distinct files/path hashes do not independently prove upstream provenance;
    the report records source hashes for human verification.
    """
    holdout_dir = Path(holdout_dir).expanduser().resolve()
    training_dir = Path(training_dir).expanduser().resolve()
    if not holdout_dir.is_dir():
        raise FileNotFoundError(
            f"Independent holdout directory not found: {holdout_dir}. "
            "Create a separate directory containing independently sourced, labelled resume CSVs."
        )
    if holdout_dir == training_dir or holdout_dir in training_dir.parents or training_dir in holdout_dir.parents:
        raise ValueError("Independent holdout and training directories must be separate, non-nested directories.")
    paths = sorted((p.resolve() for p in holdout_dir.rglob("*.csv") if p.is_file()), key=lambda p: str(p).lower())
    if not paths:
        raise FileNotFoundError(f"No CSV files found under independent holdout directory: {holdout_dir}")

    training_source_paths = {
        Path(value).resolve()
        for value in training_frame.get("source_path", pd.Series(dtype=str)).dropna().astype(str).unique()
    }
    training_file_hashes = set()
    for source_path in training_source_paths:
        if source_path.is_file():
            training_file_hashes.add(sha256_file(source_path))

    frames: list[pd.DataFrame] = []
    source_records: list[dict] = []
    for path in paths:
        if path.name.lower() == SYNTHETIC_FILENAME:
            raise ValueError(f"Synthetic-flagged file is not allowed in independent holdout: {path.name}")
        if path in training_source_paths:
            raise ValueError(f"Independent holdout reuses a training source file: {path}")
        file_hash = sha256_file(path)
        if file_hash in training_file_hashes:
            raise ValueError(f"Independent holdout file has the same SHA-256 as a training source: {path.name}")
        license_info = license_record_for_path(path, ROOT / "data")
        if license_info.get("license_status") == "RESTRICTED":
            raise ValueError(f"Independent holdout source is marked RESTRICTED and cannot be evaluated: {path}")
        if license_info.get("license_status") == "UNKNOWN" and not allow_unknown_licenses_experiment:
            raise ValueError(
                f"Independent holdout license is UNKNOWN for {path}. Add evidence to "
                "configs/dataset_license_registry.json or use the explicit experiment-only opt-in."
            )
        if _is_non_resume_path(path):
            raise ValueError(f"Non-resume data is not allowed in the independent holdout: {path.name}")
        frame_part, stats = _load_one_resume_csv(path, min_text_length=min_text_length)
        stats.update(license_info)
        stats["file_sha256"] = file_hash
        source_records.append(stats)
        if not frame_part.empty:
            frames.append(frame_part)

    if not frames:
        raise ValueError("No eligible, labelled resume records found in the independent holdout directory.")
    holdout = pd.concat(frames, ignore_index=True)
    holdout["text"] = holdout["text"].map(clean_text)
    holdout = holdout[holdout["text"].str.len() >= min_text_length].reset_index(drop=True)
    holdout, dedup_stats = deduplicate_resumes(holdout)
    if holdout.empty:
        raise ValueError("Independent holdout is empty after text cleaning and duplicate checks.")
    if bool(holdout["is_synthetic"].any()):
        raise ValueError("Synthetic-flagged rows were detected in the independent holdout.")

    train_hashes = {
        hashlib.sha256(str(value).encode("utf-8", errors="replace")).hexdigest()
        for value in training_frame["text"].astype(str)
    }
    holdout_hashes = {
        hashlib.sha256(str(value).encode("utf-8", errors="replace")).hexdigest()
        for value in holdout["text"].astype(str)
    }
    exact_overlap = train_hashes & holdout_hashes
    train_templates = set(training_frame["text"].map(template_signature))
    holdout_templates = set(holdout["text"].map(template_signature))
    template_overlap = train_templates & holdout_templates
    if exact_overlap or template_overlap:
        raise ValueError(
            "Independent holdout overlaps training data: "
            f"exact_text_hashes={len(exact_overlap)}, shared_template_signatures={len(template_overlap)}. "
            "Resolve source leakage before evaluation."
        )

    holdout_report = {
        "status": "LOADED_PENDING_EVALUATION",
        "directory": str(holdout_dir),
        "rows": int(len(holdout)),
        "synthetic_rows": 0,
        "source_count": int(holdout["source_path"].nunique()),
        "source_files": [
            {"path": item["path"], "file_sha256": item.get("file_sha256"),
             "rows_read": item.get("rows_read", 0), "rows_kept": item.get("rows_kept", 0),
             "license": item.get("license"), "license_status": item.get("license_status"),
             "production_use_allowed": item.get("production_use_allowed", False),
             "evidence_url": item.get("evidence_url")}
            for item in source_records
        ],
        "dataset_fingerprint_sha256": fingerprint_frame(holdout),
        "deduplication": dedup_stats,
        "cross_split_exact_text_overlap": 0,
        "cross_split_template_signature_overlap": 0,
        "licensing_summary": license_summary([
            {**item, "accepted_rows": int(item.get("rows_kept", 0))} for item in source_records
        ]),
        "independence_limit": (
            "The script verifies separate paths, distinct source-file hashes, no exact normalized text overlap, "
            "and no shared 200-character template signatures. Human review must still verify that these datasets "
            "are genuinely independently obtained and not derivative copies or related benchmark splits."
        ),
    }
    return holdout.reset_index(drop=True), holdout_report


def evaluate_independent_holdout(
    model, vectorizer, scaler, encoder, holdout_frame: pd.DataFrame,
    *, device: str, embeddings_dir: Path, reports_dir: Path,
    production_artifacts_dir: Path,
) -> tuple[dict, dict]:
    """Evaluate candidate and legacy production on a distinct source dataset."""
    texts = holdout_frame["text"].astype(str).tolist()
    embeddings = get_sbert_embeddings(texts, device, embeddings_dir, fp16=(device == "cuda"))
    features = transform_hybrid(texts, embeddings, vectorizer, scaler)
    pred_ids = np.asarray(model.predict(features), dtype=int)
    predicted_roles = [str(encoder.classes_[index]) for index in pred_ids]
    true_roles = holdout_frame["category"].astype(str).tolist()
    observed_labels = sorted(set(true_roles) | set(predicted_roles))
    candidate_accuracy = float(accuracy_score(true_roles, predicted_roles))
    candidate_macro_f1 = float(f1_score(true_roles, predicted_roles, labels=sorted(set(true_roles)), average="macro", zero_division=0))
    candidate_weighted_f1 = float(f1_score(true_roles, predicted_roles, labels=sorted(set(true_roles)), average="weighted", zero_division=0))
    report = classification_report(
        true_roles, predicted_roles, labels=observed_labels,
        output_dict=True, zero_division=0,
    )
    support = {role: int(sum(1 for label in true_roles if label == role)) for role in sorted(set(true_roles))}
    trained_classes = {str(x) for x in encoder.classes_}
    trained_classes_under_supported = {
        role: support.get(role, 0) for role in sorted(trained_classes)
        if support.get(role, 0) < 20
    }

    try:
        probabilities = np.asarray(model.predict_proba(features), dtype=float)
        known_mask = np.asarray([label in trained_classes for label in true_roles], dtype=bool)
        known_ids = encoder.transform(np.asarray(true_roles, dtype=object)[known_mask]) if known_mask.any() else np.asarray([], dtype=int)
        calibration = calibration_metrics(known_ids, probabilities[known_mask]) if known_mask.any() else {
            "status": "NOT_ASSESSED", "reason": "No independent-holdout rows belong to trained classes."
        }
        abstention = abstention_metrics(known_ids, pred_ids[known_mask], probabilities[known_mask]) if known_mask.any() else {
            "status": "NOT_ASSESSED", "reason": "No independent-holdout rows belong to trained classes.", "ood_status": "NOT_ASSESSED"
        }
    except Exception as exc:
        probabilities = None
        calibration = {"status": "NOT_ASSESSED", "reason": f"Probability output unavailable ({type(exc).__name__})."}
        abstention = {"status": "NOT_ASSESSED", "reason": f"Probability output unavailable ({type(exc).__name__}).", "ood_status": "NOT_ASSESSED"}
    fairness = fairness_metrics(true_roles, predicted_roles, group_labels=None)
    cm_labels = observed_labels
    cm = confusion_matrix(true_roles, predicted_roles, labels=cm_labels).tolist()

    internal = {
        "status": "ASSESSED",
        "evaluation_population": "external source dataset not used for training or CV",
        "rows": int(len(true_roles)),
        "source_count": int(holdout_frame["source_path"].nunique()),
        "accuracy": candidate_accuracy,
        "macro_f1": candidate_macro_f1,
        "weighted_f1": candidate_weighted_f1,
        "per_class": report,
        "class_support": support,
        "trained_classes_below_20_external_examples": trained_classes_under_supported,
        "canonical_holdout_classes_not_trained": sorted(set(true_roles) - trained_classes),
        "confusion_matrix_labels": cm_labels,
        "confusion_matrix": cm,
        "calibration": calibration,
        "abstention": abstention,
        "fairness": fairness,
        "ood_status": "NOT_ASSESSED",
        "note": "Non-synthetic-flagged is not proof of authenticity. Review the source manifest and external provenance independently.",
    }
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "independent_holdout_evaluation.json").write_text(
        json.dumps(internal, indent=2, cls=_StrictJSONEncoder), encoding="utf-8"
    )

    # The string-label comparison evaluates every external row, including roles
    # that are canonical but not yet present in the candidate encoder.
    y_metric = np.zeros(len(true_roles), dtype=int)
    production_comparison = compare_production_on_same_holdout(
        texts, embeddings, y_metric, model, encoder, production_artifacts_dir,
        true_roles=true_roles, holdout_scope="external_independent",
    )
    return internal, production_comparison


def compare_production_on_same_holdout(
    holdout_texts, holdout_embeddings, y_holdout, candidate_model, candidate_encoder,
    production_artifacts_dir: Path, *, true_roles=None, holdout_scope: str = "internal_source_split",
) -> dict:
    """Compare legacy production on the exact same rows as the candidate.

    When true_roles is provided, comparisons use canonical role strings so rows
    whose true class is not in the candidate encoder remain visible and count
    as errors rather than being collapsed into an artificial shared -1 class.
    Legacy predictions use explicit aliases only; unsupported labels never get
    nearest-class guesses.
    """
    required = ["category_classifier.joblib", "tfidf_vectorizer.joblib", "sbert_scaler.joblib", "label_encoder.joblib"]
    directory = Path(production_artifacts_dir)
    missing = [name for name in required if not (directory / name).is_file()]
    if missing:
        return {"status": "NOT_AVAILABLE", "reason": f"Production artifacts missing: {missing}"}
    try:
        old_model = joblib.load(directory / required[0])
        old_vectorizer = joblib.load(directory / required[1])
        old_scaler = joblib.load(directory / required[2])
        old_encoder = joblib.load(directory / required[3])
        old_x = transform_hybrid(holdout_texts, holdout_embeddings, old_vectorizer, old_scaler)
        old_ids = old_model.predict(old_x)
        old_labels = old_encoder.inverse_transform(np.asarray(old_ids, dtype=int))
        mapped = [canonicalize_role(label, text) for label, text in zip(old_labels, holdout_texts)]
        unmapped = int(sum(label is None for label in mapped))
        if true_roles is not None:
            from sklearn.metrics import accuracy_score
            y_true_roles = [str(x) for x in true_roles]
            y_pred_roles = [str(x) if x is not None else "__UNMAPPED_LEGACY__" for x in mapped]
            evaluated_roles = sorted(set(y_true_roles))
            production_accuracy = float(accuracy_score(y_true_roles, y_pred_roles))
            production_macro_f1 = float(f1_score(
                y_true_roles, y_pred_roles, labels=evaluated_roles, average="macro", zero_division=0
            ))
        else:
            class_to_id = {str(label): int(index) for index, label in enumerate(candidate_encoder.classes_)}
            old_canonical_ids = np.asarray([class_to_id.get(label, -1) if label else -1 for label in mapped], dtype=int)
            evaluated_labels = np.unique(y_holdout)
            production_accuracy = float(np.mean(old_canonical_ids == np.asarray(y_holdout, dtype=int)))
            production_macro_f1 = float(f1_score(
                y_holdout, old_canonical_ids, labels=evaluated_labels, average="macro", zero_division=0
            ))
        status = (
            "COMPARED_ON_SAME_EXTERNAL_HOLDOUT"
            if holdout_scope == "external_independent"
            else "COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"
        )
        return {
            "status": status,
            "holdout_scope": holdout_scope,
            "production_model": type(old_model).__name__,
            "production_legacy_classes": [str(x) for x in old_encoder.classes_],
            "holdout_rows": int(len(true_roles) if true_roles is not None else len(y_holdout)),
            "production_accuracy_after_explicit_v2_mapping": round(production_accuracy, 4),
            "production_macro_f1_after_explicit_v2_mapping": round(production_macro_f1, 4),
            "legacy_predictions_unmapped": unmapped,
            "legacy_prediction_mapping_coverage": round(float(1 - unmapped / max(1, len(mapped))), 4),
            "mapping_policy": "explicit aliases only; unsupported classes count incorrect",
            "note": "Production and candidate must be evaluated on exactly the same held-out rows. Unsupported legacy labels are not guessed.",
        }
    except Exception as exc:
        return {"status": "FAILED", "reason": f"{type(exc).__name__}: production comparison failed"}


def train(args) -> dict:
    run_dir = Path(args.output_dir).expanduser()
    if not run_dir.is_absolute():
        run_dir = (ROOT / run_dir).resolve()
    reports_dir = run_dir / "reports"
    configure_logging(run_dir)  # creates run_dir
    reports_dir.mkdir(parents=True, exist_ok=True)

    log.info("SmartScreen AI canonical-role training")
    log.info("Output directory: %s", run_dir)
    log.warning("Training output is experimental/staged and will NOT overwrite models/artifacts.")
    log.warning("Job-posting datasets and resume/JD-fit datasets are excluded from resume-role classification.")
    log.warning("NLP Engineer, Computer Vision Engineer and ML Engineer map to AI Engineer; MLOps stays separate.")
    log.warning("Holdout and model-selection CV use non-synthetic-flagged source records only; synthetic rows are training-only.")
    log.warning("Non-synthetic-flagged status does not establish authenticity, upstream provenance, or licensing.")

    data_dir = Path(args.data_dir).expanduser()
    if not data_dir.is_absolute():
        data_dir = (ROOT / data_dir).resolve()
    independent_holdout_dir = Path(args.independent_holdout_dir).expanduser() if args.independent_holdout_dir else None
    if independent_holdout_dir is not None and not independent_holdout_dir.is_absolute():
        independent_holdout_dir = (ROOT / independent_holdout_dir).resolve()
    synthetic_path = Path(args.synthetic_path).expanduser() if args.synthetic_path else None
    if synthetic_path is not None and not synthetic_path.is_absolute():
        synthetic_path = (ROOT / synthetic_path).resolve()

    frame, source_stats, dedup_stats = load_all_data(
        data_dir=data_dir,
        synthetic_path=synthetic_path,
        include_pseudo_labeled=args.include_pseudo_labeled,
        allow_unknown_licenses_experiment=args.allow_unknown_licenses_experiment,
        audit_only=args.audit_only,
    )
    training_run_id = str(uuid.uuid4())
    frame["text"] = frame["text"].map(clean_text)
    frame = frame[frame["text"].str.len() >= 80].reset_index(drop=True)
    frame, dedup_after_clean = deduplicate_resumes(frame)

    plan = plan_class_partitions(
        frame,
        min_samples_per_class=args.min_samples_per_class,
        allow_synthetic_only_classes=args.allow_synthetic_only_classes,
        cv_folds_requested=args.cv_folds,
        test_size=configured_test_size(),
    )
    print_class_audit(frame, plan, args.min_samples_per_class, source_stats, dedup_stats)

    # Save non-content audit metadata only; never serialize resume text.
    data_audit = build_data_audit(
        frame, source_stats, dedup_stats, dedup_after_clean, plan,
        args.min_samples_per_class, data_dir,
    )
    _write_json(reports_dir / "data_audit.json", data_audit)

    external_holdout_frame = None
    external_holdout_report = {
        "status": "NOT_PROVIDED",
        "reason": "No --independent-holdout-dir was supplied. Internal source-split holdout is development evidence only, not a genuinely independent external evaluation set.",
    }
    if independent_holdout_dir is not None:
        external_holdout_frame, external_holdout_report = load_independent_holdout(
            independent_holdout_dir, data_dir, frame,
            allow_unknown_licenses_experiment=args.allow_unknown_licenses_experiment,
        )
        _write_json(reports_dir / "independent_holdout_source_manifest.json", external_holdout_report)

    if args.audit_only:
        log.info(
            "Audit-only requested: readiness, split plan and leakage diagnostics computed; "
            "no embeddings, fitting, or model artifacts created."
        )
        return {
            "audit_only": True,
            "rows": int(len(frame)),
            "classes": int(frame["category"].nunique()),
            "roles_with_independent_source_test_support": len(plan["holdout_roles"]),
            "synthetic_rows_in_holdout": 0,
        }

    # Training mode: create artifact directories only now, so audit-only runs
    # never leave model-artifact directories behind.
    artifacts_dir = run_dir / "artifacts"
    embeddings_dir = run_dir / "embeddings"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    embeddings_dir.mkdir(parents=True, exist_ok=True)

    included_roles = plan["included_roles"]
    if len(included_roles) < 2:
        raise ValueError(
            f"Training requires at least two canonical classes meeting the total minimum of "
            f"{args.min_samples_per_class} samples; only {len(included_roles)} qualify."
        )
    if len(plan["holdout_indices"]) == 0:
        raise ValueError(
            "No canonical role has enough non-synthetic-flagged source examples to build an "
            "internal source-split holdout. Refusing to fit a model that could not be evaluated on "
            "source-only data. Review the audit (run with --audit-only) for per-role support."
        )
    if plan["effective_cv_folds"] is None or len(plan["cv_roles"]) < 2:
        raise ValueError(
            "Insufficient source-training data for model-selection cross-validation: "
            + plan["cv_fold_reduction"]["reason"]
        )

    train_idx = plan["train_indices"]
    holdout_idx = plan["holdout_indices"]
    source_train_idx = plan["source_train_indices"]
    cv_idx = plan["cv_indices"]

    train_frame = frame.iloc[train_idx]
    holdout_frame = frame.iloc[holdout_idx]
    source_train_frame = frame.iloc[source_train_idx]
    cv_frame = frame.iloc[cv_idx].copy()
    cv_frame["template_sig"] = cv_frame["text"].map(template_signature)

    encoder = LabelEncoder()
    encoder.fit(sorted(included_roles))
    y_train = encoder.transform(train_frame["category"].to_numpy())
    y_holdout = encoder.transform(holdout_frame["category"].to_numpy())
    y_cv = encoder.transform(cv_frame["category"].to_numpy())

    log.info(
        "Training rows: %d (%d source-flagged + %d synthetic-flagged, training-only)",
        len(train_frame), len(source_train_idx), len(plan["synthetic_train_indices"]),
    )
    log.info(
        "Source-only holdout rows: %d across %d classes",
        len(holdout_frame), holdout_frame["category"].nunique(),
    )
    log.info("Classes in trained experimental model: %d", len(encoder.classes_))

    device, has_gpu = get_device()
    needed_idx = np.sort(np.union1d(train_idx, holdout_idx))
    position_in_needed = {int(row): i for i, row in enumerate(needed_idx)}
    all_embeddings = get_sbert_embeddings(
        frame["text"].to_numpy()[needed_idx], device, embeddings_dir, fp16=has_gpu
    )

    emb_train = all_embeddings[[position_in_needed[int(i)] for i in train_idx]]
    emb_holdout = all_embeddings[[position_in_needed[int(i)] for i in holdout_idx]]
    emb_cv = all_embeddings[[position_in_needed[int(i)] for i in cv_idx]]

    train_texts = train_frame["text"].to_numpy()
    holdout_texts = holdout_frame["text"].to_numpy()
    cv_texts = cv_frame["text"].to_numpy()

    # CV owns its own fold-local fitted transforms. Never fit TF-IDF/scaler on
    # all CV rows before splitting: that leaks each validation fold's vocabulary
    # and embedding distribution into preprocessing.
    cv_df, best_name = compare_models(
        cv_texts, emb_cv, y_cv, cv_frame["template_sig"].to_numpy(), plan["effective_cv_folds"]
    )

    # Final features: data-dependent transformations fit on the combined
    # training partition (source-training rows plus permitted synthetic
    # training rows); the source-only holdout is transformed separately.
    x_train, vectorizer, scaler = fit_hybrid(train_texts, emb_train)
    x_holdout = transform_hybrid(holdout_texts, emb_holdout, vectorizer, scaler)

    # Fit the selected model family on the combined training set.
    best_model = candidates()[best_name]
    best_model.fit(x_train, y_train)

    holdout_categories = set(holdout_frame["category"])
    evaluation_meta = {
        "trained_classes": encoder.classes_.tolist(),
        "classes_in_trained_model": int(len(encoder.classes_)),
        "classes_without_independent_test_coverage": [
            role for role in encoder.classes_ if role not in holdout_categories
        ],
        "cv_roles": plan["cv_roles"],
        "cv_rows": int(len(cv_idx)),
        "cv_folds": int(plan["effective_cv_folds"]),
        "train_rows_source": int(len(source_train_idx)),
        "train_rows_synthetic": int(len(plan["synthetic_train_indices"])),
        "holdout_rows": int(len(holdout_idx)),
        "synthetic_rows_in_holdout": 0,
        "synthetic_only_roles_included": [
            role for role in included_roles if plan["per_role"][role]["synthetic_only"]
        ],
    }
    metrics = save_reports(
        best_model, x_holdout, y_holdout, encoder, cv_df, reports_dir, evaluation_meta
    )
    internal_production_comparison = compare_production_on_same_holdout(
        holdout_texts, emb_holdout, y_holdout, best_model, encoder,
        Path(args.production_artifacts_dir).expanduser(),
        true_roles=holdout_frame["category"].astype(str).tolist(),
        holdout_scope="internal_source_split",
    )
    external_metrics = {"status": "NOT_PROVIDED", "reason": external_holdout_report.get("reason")}
    external_production_comparison = {"status": "NOT_COMPARED_ON_EXTERNAL_HOLDOUT"}
    if external_holdout_frame is not None:
        external_embeddings_dir = embeddings_dir / "independent_holdout"
        external_metrics, external_production_comparison = evaluate_independent_holdout(
            best_model, vectorizer, scaler, encoder, external_holdout_frame,
            device=device, embeddings_dir=external_embeddings_dir, reports_dir=reports_dir,
            production_artifacts_dir=Path(args.production_artifacts_dir).expanduser(),
        )
        external_holdout_report = {
            **external_holdout_report,
            "status": "ASSESSED",
            "evaluation": external_metrics,
            "production_comparison": external_production_comparison,
        }
        _write_json(reports_dir / "independent_holdout_source_manifest.json", external_holdout_report)
    _write_json(reports_dir / "production_vs_candidate.json", {
        "internal_source_split": {
            "candidate": {"accuracy": metrics.get("accuracy"), "macro_f1": metrics.get("macro_f1")},
            "production": internal_production_comparison,
        },
        "external_independent_holdout": {
            "candidate": external_metrics,
            "production": external_production_comparison,
        },
    })

    # Save to staged experiment artifacts only. This does not replace production.
    joblib.dump(best_model, artifacts_dir / "category_classifier.joblib")
    joblib.dump(vectorizer, artifacts_dir / "tfidf_vectorizer.joblib")
    joblib.dump(scaler, artifacts_dir / "sbert_scaler.joblib")
    joblib.dump(encoder, artifacts_dir / "label_encoder.joblib")
    joblib.dump(get_category_mapping(), artifacts_dir / "category_mapping.joblib")

    dataset_fingerprint = fingerprint_frame(frame)
    licensing = data_audit.get("licensing_summary", {})
    promotion_blockers = []
    if not licensing.get("production_use_allowed", False):
        promotion_blockers.append("one_or_more_training_sources_not_cleared_for_production_use")
    if evaluation_meta["synthetic_only_roles_included"]:
        promotion_blockers.append("synthetic_only_classes_require_explicit_review_and_are_not_independently_evaluated")
    if not metrics.get("holdout_rows"):
        promotion_blockers.append("no_internal_source_split_holdout")
    if external_holdout_frame is None or external_metrics.get("status") != "ASSESSED":
        promotion_blockers.append("no_genuinely_independent_external_holdout_evaluation")
    else:
        if not external_holdout_report.get("licensing_summary", {}).get("production_use_allowed", False):
            promotion_blockers.append("external_holdout_sources_not_cleared_for_production_use")
        if external_metrics.get("trained_classes_below_20_external_examples"):
            promotion_blockers.append("one_or_more_trained_classes_have_insufficient_external_holdout_support")
        if external_production_comparison.get("status") != "COMPARED_ON_SAME_EXTERNAL_HOLDOUT":
            promotion_blockers.append("production_model_not_compared_on_external_independent_holdout")
        elif float(external_metrics.get("macro_f1", 0.0)) < float(external_production_comparison.get("production_macro_f1_after_explicit_v2_mapping", 0.0)):
            promotion_blockers.append("candidate_macro_f1_below_production_on_external_holdout")
    meta = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "model_version": f"smartscreen-v2-{training_run_id[:8]}",
        "training_run_id": training_run_id,
        "dataset_fingerprint_sha256": dataset_fingerprint,
        "taxonomy_version": TAXONOMY_VERSION,
        "preprocessing_version": PREPROCESSING_VERSION,
        "embedding_model": SBERT_MODEL,
        "embedding_dim": 384,
        "internal_source_split_production_comparison": internal_production_comparison,
        "external_production_comparison": external_production_comparison,
        "production_comparison": external_production_comparison,
        "external_independent_holdout": external_holdout_report,
        "promotion_blockers": promotion_blockers,
        "production_use_allowed_by_source_licenses": bool(licensing.get("production_use_allowed", False)),
        "role_alias_policy": {
            "ML Engineer": "AI Engineer",
            "Machine Learning Engineer": "AI Engineer",
            "NLP Engineer": "AI Engineer",
            "Computer Vision Engineer": "AI Engineer",
            "MLOps Engineer": "MLOps Engineer (separate class)",
        },
        "best_model": best_name,
        "sbert_model": SBERT_MODEL,
        **metrics,
        "train_samples": int(len(y_train)),
        "train_rows_source_flagged": int(len(source_train_idx)),
        "train_rows_synthetic_flagged": int(len(plan["synthetic_train_indices"])),
        "test_samples": int(len(y_holdout)),
        "holdout_population": "internal group-aware source split; non-synthetic-flagged source records only",
        "holdout_scope": "INTERNAL_SOURCE_SPLIT_DEVELOPMENT_EVIDENCE_ONLY",
        "synthetic_rows_in_holdout": 0,
        "num_classes": int(len(encoder.classes_)),
        "classes": encoder.classes_.tolist(),
        "classes_without_independent_test_coverage": evaluation_meta["classes_without_independent_test_coverage"],
        "synthetic_only_roles_included": evaluation_meta["synthetic_only_roles_included"],
        "allow_synthetic_only_classes": bool(args.allow_synthetic_only_classes),
        "class_counts": {
            str(k): int(v) for k, v in train_frame["category"].value_counts().items()
        },
        "source_counts": {
            str(k): int(v) for k, v in train_frame["source"].value_counts().items()
        },
        "test_split_strategy": plan["split_strategy"],
        "model_selection_cv": {
            "population": "source-training partition only (synthetic rows excluded)",
            "roles": plan["cv_roles"],
            "rows": int(len(cv_idx)),
            "folds": plan["effective_cv_folds"],
            "fold_reduction": plan["cv_fold_reduction"],
            "results": cv_df.to_dict(orient="records"),
        },
        "known_risks": [
            NEAR_DUPLICATE_LIMITATION,
            PROVENANCE_NOTE,
            "Synthetic-only and limited-source classes are not independently evaluated; "
            "their absence from holdout metrics is not evidence of performance.",
        ],
        "artifact_dir": str(artifacts_dir),
        "production_artifacts_overwritten": False,
    }
    _write_json(artifacts_dir / "training_meta.json", meta)
    _write_json(reports_dir / "source_manifest.json", data_audit)
    manifest = build_artifact_manifest(
        artifacts_dir,
        model_version=meta["model_version"],
        training_run_id=training_run_id,
        dataset_fingerprint=dataset_fingerprint,
        embedding_model=SBERT_MODEL,
        embedding_dim=384,
        trained_classes=[str(x) for x in encoder.classes_],
        classes_without_independent_test_coverage=evaluation_meta["classes_without_independent_test_coverage"],
        synthetic_only_classes=evaluation_meta["synthetic_only_roles_included"],
        class_readiness=plan["per_role"],
        metrics=metrics,
        holdout_rows=len(y_holdout),
        synthetic_rows_in_holdout=0,
        production_use_allowed=bool(licensing.get("production_use_allowed", False)),
        production_comparison=external_production_comparison,
        preprocessing_config=PREPROCESSING_CONFIG,
        external_independent_holdout=external_holdout_report,
        inference_policy={"confidence_threshold": 60.0, "low_confidence_action": "abstain"},
    )
    manifest["promotion_blockers"] = promotion_blockers
    write_artifact_manifest(artifacts_dir, manifest)
    _write_json(reports_dir / "artifact_manifest.json", manifest)

    if args.mlflow:
        try:
            import mlflow
            mlflow.set_experiment("smartscreen_tech_role_classifier_experimental")
            with mlflow.start_run(run_name=f"{best_name}_{datetime.now():%H%M%S}"):
                mlflow.log_params({
                    "best_model": best_name,
                    "sbert_model": SBERT_MODEL,
                    "train_samples": int(len(y_train)),
                    "train_rows_source_flagged": int(len(source_train_idx)),
                    "train_rows_synthetic_flagged": int(len(plan["synthetic_train_indices"])),
                    "test_samples": int(len(y_holdout)),
                    "num_classes": int(len(encoder.classes_)),
                    "cv_population_rows": int(len(cv_idx)),
                    "cv_folds": int(plan["effective_cv_folds"]),
                    "allow_synthetic_only_classes": bool(args.allow_synthetic_only_classes),
                    "taxonomy_version": TAXONOMY_VERSION,
                })
                mlflow.log_metrics({k: v for k, v in metrics.items() if isinstance(v, (int, float))})
                mlflow.log_artifacts(str(reports_dir))
        except ImportError:
            log.warning("MLflow requested but not installed; continuing without MLflow.")
        except Exception as exc:
            log.warning("MLflow logging failed; artifacts are still saved locally (%s).", exc)

    log.info("Training finished; staged artifacts saved to %s", artifacts_dir)
    log.warning("Do not deploy this model until inference taxonomy and application outputs are aligned with these canonical classes.")
    log.warning(
        "Evaluation covers only classes with source-backed holdout support; synthetic-only and "
        "limited-source classes are NOT validated."
    )
    return meta


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train SmartScreen AI's canonical technical-role resume classifier.")
    parser.add_argument("--data-dir", default=str(DATA_DIR), help="Directory containing locally downloaded resume CSV files.")
    parser.add_argument("--synthetic-path", default=None, help="Optional path to synthetic_tech_resumes.csv.")
    parser.add_argument("--include-pseudo-labeled", action="store_true", help="Explicitly include pseudo-labeled data (not recommended for baseline training).")
    parser.add_argument("--min-samples-per-class", type=int, default=DEFAULT_MIN_SAMPLES_PER_CLASS)
    parser.add_argument("--cv-folds", type=int, default=configured_cv_folds())
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Staged output directory; never models/artifacts by default.")
    parser.add_argument("--audit-only", action="store_true", help="Load, normalize, deduplicate and report readiness and the split plan without training.")
    parser.add_argument(
        "--allow-synthetic-only-classes",
        action="store_true",
        help=(
            "Explicit opt-in to include classes whose only examples are synthetic in the "
            "experimental training set. Those classes remain TRAINING-ONLY with NO SOURCE "
            "TEST COVERAGE and are never reported as independently evaluated. This flag does "
            "not bypass taxonomy normalization, deduplication, minimum total samples, or "
            "split/leakage controls."
        ),
    )
    parser.add_argument("--mlflow", action="store_true", help="Log metrics to MLflow (optional).")
    parser.add_argument("--production-artifacts-dir", default=str(ROOT / "models" / "artifacts"), help="Existing production artifacts used for same-holdout comparison.")
    parser.add_argument("--independent-holdout-dir", default=None, help="Separate directory containing independently sourced, labelled resume CSVs. Required for promotion; never used for fitting or CV.")
    parser.add_argument("--allow-unknown-licenses-experiment", action="store_true", help="Explicitly allow UNKNOWN-license sources for a staged non-production experiment only. Such runs cannot be promoted.")
    parser.add_argument("--no-mlflow", action="store_true", help="Accepted for compatibility; MLflow is disabled by default.")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.min_samples_per_class < 2:
        raise SystemExit("--min-samples-per-class must be at least 2.")
    if args.cv_folds < 2:
        raise SystemExit("--cv-folds must be at least 2.")
    try:
        train(args)
        return 0
    except Exception as exc:
        log.exception("Training pipeline failed: %s", exc)
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
