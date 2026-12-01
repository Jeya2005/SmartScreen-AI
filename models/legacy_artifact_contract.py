"""Explicit, hash-verified inference compatibility for the existing v1 model.

This module does NOT convert a v1 RandomForest into a v2 model and does not
permit v1 artifacts to pass the v2 taxonomy/promotion gate. It only permits an
explicitly-manifested legacy production bundle to run under its original 29
class label contract.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

LEGACY_BUNDLE_TYPE = "legacy_production_v1"
LEGACY_TAXONOMY_VERSION = "1.0"
REQUIRED_LEGACY_ARTIFACTS = (
    "category_classifier.joblib",
    "tfidf_vectorizer.joblib",
    "sbert_scaler.joblib",
    "label_encoder.joblib",
    "category_mapping.joblib",
    "training_meta.json",
)


class LegacyArtifactContractError(RuntimeError):
    """The existing v1 artifact bundle is incomplete or incompatible."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_legacy_v1_bundle(
    artifact_dir: Path,
    *,
    expected_preprocessing_version: str,
) -> dict[str, Any]:
    """Validate an explicit legacy-v1 manifest and its exact artifact bytes."""
    artifact_dir = Path(artifact_dir)
    manifest_path = artifact_dir / "artifact_manifest.json"
    if not manifest_path.is_file():
        raise LegacyArtifactContractError(
            "Missing artifact_manifest.json. For the preserved 29-class production "
            "model, run: python -m models.create_legacy_v1_manifest --acknowledge-legacy-v1"
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        raise LegacyArtifactContractError("Legacy artifact manifest is unreadable JSON.") from None

    if manifest.get("manifest_schema_version") != 1:
        raise LegacyArtifactContractError("Unsupported legacy artifact manifest schema version.")
    if manifest.get("artifact_bundle_type") != LEGACY_BUNDLE_TYPE:
        raise LegacyArtifactContractError("Manifest is not explicitly marked as a legacy v1 bundle.")
    if manifest.get("legacy_v1_inference_only") is not True:
        raise LegacyArtifactContractError("Legacy bundle is not explicitly restricted to v1 inference.")
    if manifest.get("promotion_status") != "LEGACY_PRODUCTION_BASELINE":
        raise LegacyArtifactContractError("Unexpected legacy promotion status.")
    if manifest.get("taxonomy_version") != LEGACY_TAXONOMY_VERSION:
        raise LegacyArtifactContractError("Legacy model taxonomy must remain exactly v1.0.")
    if manifest.get("preprocessing_version") != expected_preprocessing_version:
        raise LegacyArtifactContractError(
            "Legacy preprocessing contract does not match the current inference implementation."
        )

    metadata_path = artifact_dir / "training_meta.json"
    if not metadata_path.is_file():
        raise LegacyArtifactContractError("Missing training_meta.json.")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        raise LegacyArtifactContractError("training_meta.json is unreadable.") from None

    classes = metadata.get("classes")
    if (
        metadata.get("taxonomy_version") != LEGACY_TAXONOMY_VERSION
        or metadata.get("best_model") != "RandomForest"
        or metadata.get("sbert_model") != manifest.get("embedding_model")
        or not isinstance(classes, list)
        or len(classes) != 29
        or len(set(classes)) != 29
        or metadata.get("num_classes") != 29
    ):
        raise LegacyArtifactContractError(
            "training_meta.json is not the expected 29-class RandomForest v1 metadata."
        )
    if classes != manifest.get("trained_classes"):
        raise LegacyArtifactContractError("Manifest classes do not exactly match training_meta.json order.")
    if manifest.get("embedding_model") != "all-MiniLM-L6-v2":
        raise LegacyArtifactContractError("Unexpected legacy embedding model.")
    if int(manifest.get("embedding_dim", 0)) != 384:
        raise LegacyArtifactContractError("Legacy embedding dimension must be 384.")
    dimensions = manifest.get("feature_dimensions") or {}
    if dimensions != {"tfidf_features": 6000, "embedding_features": 384, "classifier_features": 6384}:
        raise LegacyArtifactContractError("Legacy feature dimensions do not match the inventoried production model.")

    hashes = manifest.get("artifact_hashes_sha256")
    if not isinstance(hashes, dict):
        raise LegacyArtifactContractError("Legacy manifest has no artifact hash map.")
    for filename in REQUIRED_LEGACY_ARTIFACTS:
        path = artifact_dir / filename
        expected = hashes.get(filename)
        if not path.is_file():
            raise LegacyArtifactContractError(f"Missing legacy artifact: {filename}")
        if not isinstance(expected, str) or len(expected) != 64:
            raise LegacyArtifactContractError(f"Invalid/missing SHA-256 for {filename}")
        if _sha256(path) != expected:
            raise LegacyArtifactContractError(f"Legacy artifact integrity check failed for {filename}")

    # Training metadata has no run id or dataset fingerprint. Keep these fields
    # explicitly unknown rather than manufacturing provenance.
    if manifest.get("training_run_id") is not None or manifest.get("dataset_fingerprint") is not None:
        raise LegacyArtifactContractError("Legacy provenance fields must remain null when not recorded.")

    return manifest


def validate_legacy_v1_loaded_components(
    model: Any,
    vectorizer: Any,
    scaler: Any,
    encoder: Any,
    manifest: dict[str, Any],
) -> None:
    """Check loaded dimensions/classes without pretending the bundle is v2."""
    classes = [str(value) for value in getattr(encoder, "classes_", [])]
    if classes != manifest.get("trained_classes") or len(classes) != 29:
        raise LegacyArtifactContractError("Loaded legacy encoder does not match the 29 recorded v1 classes.")

    scaler_dim = int(getattr(scaler, "n_features_in_", -1))
    if scaler_dim != 384:
        raise LegacyArtifactContractError(f"Legacy SBERT scaler dimension is {scaler_dim}, expected 384.")

    vocabulary = getattr(vectorizer, "vocabulary_", None) or {}
    if len(vocabulary) != 6000:
        raise LegacyArtifactContractError(
            f"Legacy TF-IDF vocabulary has {len(vocabulary)} features, expected 6000."
        )

    model_features = int(getattr(model, "n_features_in_", -1))
    if model_features != 6384:
        raise LegacyArtifactContractError(
            f"Legacy classifier expects {model_features} features, expected 6384."
        )

    model_classes = list(getattr(model, "classes_", []))
    if model_classes and set(int(value) for value in model_classes) != set(range(29)):
        raise LegacyArtifactContractError("Legacy classifier class IDs do not match the encoder's 0..28 range.")
