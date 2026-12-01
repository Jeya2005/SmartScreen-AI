"""Strict model artifact manifest and compatibility validation."""
from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from models.role_taxonomy import CANONICAL_ROLES, TAXONOMY_VERSION
from models.preprocessing import PREPROCESSING_VERSION, PREPROCESSING_CONFIG

MANIFEST_NAME = "artifact_manifest.json"
REQUIRED_ARTIFACTS = (
    "category_classifier.joblib", "tfidf_vectorizer.joblib", "sbert_scaler.joblib",
    "label_encoder.joblib", "category_mapping.joblib", "training_meta.json",
)
class ArtifactContractError(RuntimeError):
    pass

def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()

def build_artifact_manifest(
    artifact_dir: Path, *, model_version: str, training_run_id: str,
    dataset_fingerprint: str, embedding_model: str, embedding_dim: int,
    trained_classes: list[str], classes_without_independent_test_coverage: list[str],
    synthetic_only_classes: list[str], class_readiness: dict, metrics: dict,
    holdout_rows: int, synthetic_rows_in_holdout: int, production_use_allowed: bool,
    production_comparison: dict, preprocessing_config: dict | None = None,
    external_independent_holdout: dict | None = None,
    inference_policy: dict | None = None,
) -> dict:
    artifact_dir = Path(artifact_dir)
    missing = [name for name in REQUIRED_ARTIFACTS if not (artifact_dir / name).is_file()]
    if missing:
        raise ArtifactContractError(f"Cannot write manifest; required artifacts missing: {missing}")
    unknown_classes = sorted(set(trained_classes) - set(CANONICAL_ROLES))
    if unknown_classes:
        raise ArtifactContractError(f"Trained encoder contains classes outside the canonical taxonomy: {unknown_classes}")
    hashes = {name: sha256_file(artifact_dir / name) for name in REQUIRED_ARTIFACTS}
    class_status = {}
    external_eval = (external_independent_holdout or {}).get("evaluation", {})
    external_support = external_eval.get("class_support", {}) if external_eval.get("status") == "ASSESSED" else {}
    for role in trained_classes:
        readiness = class_readiness.get(role, {})
        if role in synthetic_only_classes:
            status = "SYNTHETIC_ONLY_NOT_INDEPENDENTLY_EVALUATED"
        elif role in external_support and int(external_support.get(role, 0)) >= 20:
            status = "EXTERNAL_INDEPENDENT_HOLDOUT_EVALUATED"
        elif external_eval.get("status") == "ASSESSED" and int(external_support.get(role, 0)) > 0:
            status = "EXTERNAL_INDEPENDENT_HOLDOUT_LIMITED_SUPPORT"
        elif external_eval.get("status") == "ASSESSED":
            status = "NO_EXTERNAL_HOLDOUT_COVERAGE"
        elif role in classes_without_independent_test_coverage:
            status = "NO_INTERNAL_SOURCE_SPLIT_HOLDOUT_COVERAGE"
        else:
            status = "INTERNAL_SOURCE_SPLIT_EVALUATED_NOT_EXTERNALLY_VALIDATED"
        class_status[role] = {"evaluation_status": status, "readiness": readiness}
    return {
        "manifest_schema_version": 1,
        "model_version": model_version,
        "taxonomy_version": TAXONOMY_VERSION,
        "training_run_id": training_run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset_fingerprint": dataset_fingerprint,
        "embedding_model": embedding_model,
        "embedding_dim": int(embedding_dim),
        "preprocessing_version": PREPROCESSING_VERSION,
        "preprocessing_config": preprocessing_config or PREPROCESSING_CONFIG,
        "trained_classes": list(trained_classes),
        "class_evaluation_status": class_status,
        "classes_without_independent_test_coverage": list(classes_without_independent_test_coverage),
        "synthetic_only_classes": list(synthetic_only_classes),
        "holdout_population": "internal group-aware source split; non-synthetic-flagged rows only; not proof of authenticity or external independence",
        "holdout_scope": "INTERNAL_SOURCE_SPLIT_DEVELOPMENT_EVIDENCE_ONLY",
        "holdout_rows": int(holdout_rows),
        "synthetic_rows_in_holdout": int(synthetic_rows_in_holdout),
        "production_use_allowed_by_source_licenses": bool(production_use_allowed),
        "production_comparison": production_comparison,
        "external_independent_holdout": external_independent_holdout or {"status": "NOT_PROVIDED", "rows": 0},
        "inference_policy": inference_policy or {"confidence_threshold": 60.0, "low_confidence_action": "abstain"},
        "metrics": metrics,
        "artifact_hashes_sha256": hashes,
        "promotion_status": "STAGED_NOT_PROMOTED",
    }

def write_artifact_manifest(artifact_dir: Path, manifest: dict) -> Path:
    artifact_dir = Path(artifact_dir)
    path = artifact_dir / MANIFEST_NAME
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    tmp.replace(path)
    return path

def validate_artifact_bundle(
    artifact_dir: Path, *, expected_taxonomy_version: str = TAXONOMY_VERSION,
    expected_preprocessing_version: str = PREPROCESSING_VERSION,
    require_promoted: bool = False,
) -> dict:
    artifact_dir = Path(artifact_dir)
    manifest_path = artifact_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise ArtifactContractError(f"Missing required {MANIFEST_NAME}; legacy/unmanifested artifacts are not loadable.")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ArtifactContractError(f"Invalid artifact manifest JSON ({type(exc).__name__}).") from None
    if manifest.get("manifest_schema_version") != 1:
        raise ArtifactContractError("Unsupported artifact manifest schema version.")
    if require_promoted and manifest.get("promotion_status") != "PROMOTED":
        raise ArtifactContractError("Artifact is staged or has no explicit promotion approval.")
    if manifest.get("taxonomy_version") != expected_taxonomy_version:
        raise ArtifactContractError(
            f"Taxonomy mismatch: artifact={manifest.get('taxonomy_version')!r}, runtime={expected_taxonomy_version!r}."
        )
    if manifest.get("preprocessing_version") != expected_preprocessing_version:
        raise ArtifactContractError(
            f"Preprocessing mismatch: artifact={manifest.get('preprocessing_version')!r}, runtime={expected_preprocessing_version!r}."
        )
    for field in ("model_version", "training_run_id", "dataset_fingerprint", "embedding_model"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            raise ArtifactContractError(f"Artifact manifest is missing required field: {field}")
    trained_classes = manifest.get("trained_classes")
    if not isinstance(trained_classes, list) or not trained_classes:
        raise ArtifactContractError("Manifest trained_classes must be a non-empty list.")
    if len(trained_classes) != len(set(trained_classes)):
        raise ArtifactContractError("Manifest trained_classes contains duplicates.")
    unknown = sorted(set(trained_classes) - set(CANONICAL_ROLES))
    if unknown:
        raise ArtifactContractError(f"Manifest includes roles outside canonical taxonomy: {unknown}")
    hashes = manifest.get("artifact_hashes_sha256")
    if not isinstance(hashes, dict):
        raise ArtifactContractError("Manifest has no artifact hash map.")
    for name in REQUIRED_ARTIFACTS:
        expected = hashes.get(name)
        path = artifact_dir / name
        if not isinstance(expected, str) or len(expected) != 64:
            raise ArtifactContractError(f"Manifest hash missing/invalid for {name}.")
        if not path.is_file():
            raise ArtifactContractError(f"Artifact file is missing: {name}.")
        actual = sha256_file(path)
        if actual != expected:
            raise ArtifactContractError(f"Artifact integrity check failed for {name}.")
    if int(manifest.get("synthetic_rows_in_holdout", -1)) != 0:
        raise ArtifactContractError("Synthetic data is not allowed in the internal source-split holdout.")
    if int(manifest.get("holdout_rows", 0)) <= 0:
        raise ArtifactContractError("Artifact has no internal source-split holdout evaluation.")
    return manifest

def validate_loaded_components(model: Any, vectorizer: Any, scaler: Any, encoder: Any, manifest: dict) -> None:
    classes = [str(x) for x in getattr(encoder, "classes_", [])]
    if classes != manifest.get("trained_classes"):
        raise ArtifactContractError("Loaded label encoder classes do not match the artifact manifest.")
    if not classes or set(classes) - set(CANONICAL_ROLES):
        raise ArtifactContractError("Loaded encoder has empty or non-canonical classes.")
    embedding_dim = int(manifest.get("embedding_dim", 0))
    if int(getattr(scaler, "n_features_in_", -1)) != embedding_dim:
        raise ArtifactContractError("SBERT scaler dimension does not match the manifest.")
    vocab_size = len(getattr(vectorizer, "vocabulary_", {}) or {})
    if vocab_size <= 0:
        raise ArtifactContractError("TF-IDF vocabulary is empty.")
    expected_features = embedding_dim + vocab_size
    model_features = int(getattr(model, "n_features_in_", -1))
    if model_features != expected_features:
        raise ArtifactContractError(
            f"Classifier feature width mismatch: model={model_features}, expected={expected_features}."
        )
    model_classes = list(getattr(model, "classes_", []))
    if model_classes and set(int(x) for x in model_classes) != set(range(len(classes))):
        raise ArtifactContractError("Classifier class IDs do not match the label encoder index range.")
