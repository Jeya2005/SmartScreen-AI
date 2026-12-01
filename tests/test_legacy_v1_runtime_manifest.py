from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from models.create_legacy_v1_manifest import create_manifest, write_manifest
from models.legacy_artifact_contract import (
    LegacyArtifactContractError,
    REQUIRED_LEGACY_ARTIFACTS,
    validate_legacy_v1_bundle,
    validate_legacy_v1_loaded_components,
)
from models.preprocessing import PREPROCESSING_VERSION


def _artifact_dir(tmp_path: Path) -> Path:
    root = tmp_path / "artifacts"
    root.mkdir()
    classes = [f"Legacy Role {i:02d}" for i in range(29)]
    metadata = {
        "trained_at": "2026-09-04T20:19:57.798468",
        "best_model": "RandomForest",
        "sbert_model": "all-MiniLM-L6-v2",
        "accuracy": 0.9004,
        "macro_f1": 0.8587,
        "weighted_f1": 0.9019,
        "train_samples": 9315,
        "test_samples": 2329,
        "num_classes": 29,
        "classes": classes,
        "taxonomy_version": "1.0",
    }
    (root / "training_meta.json").write_text(json.dumps(metadata), encoding="utf-8")
    for name in REQUIRED_LEGACY_ARTIFACTS:
        if name == "training_meta.json":
            continue
        (root / name).write_bytes((name + " test fixture").encode("utf-8"))
    return root


def test_create_and_validate_explicit_legacy_v1_manifest(tmp_path):
    root = _artifact_dir(tmp_path)
    manifest = create_manifest(root)
    assert manifest["artifact_bundle_type"] == "legacy_production_v1"
    assert manifest["taxonomy_version"] == "1.0"
    assert manifest["promotion_to_v2_allowed"] is False
    assert manifest["training_run_id"] is None
    assert manifest["dataset_fingerprint"] is None
    write_manifest(root / "artifact_manifest.json", manifest)

    validated = validate_legacy_v1_bundle(
        root, expected_preprocessing_version=PREPROCESSING_VERSION
    )
    assert len(validated["trained_classes"]) == 29


def test_legacy_manifest_fails_closed_after_artifact_tampering(tmp_path):
    root = _artifact_dir(tmp_path)
    write_manifest(root / "artifact_manifest.json", create_manifest(root))
    (root / "category_classifier.joblib").write_bytes(b"tampered")

    with pytest.raises(LegacyArtifactContractError, match="integrity check failed"):
        validate_legacy_v1_bundle(root, expected_preprocessing_version=PREPROCESSING_VERSION)


def test_legacy_bundle_is_rejected_when_marked_as_v2(tmp_path):
    root = _artifact_dir(tmp_path)
    manifest = create_manifest(root)
    manifest["taxonomy_version"] = "smartscreen_role_taxonomy_v2"
    write_manifest(root / "artifact_manifest.json", manifest)

    with pytest.raises(LegacyArtifactContractError, match="v1.0"):
        validate_legacy_v1_bundle(root, expected_preprocessing_version=PREPROCESSING_VERSION)


def test_loaded_legacy_components_must_match_feature_contract():
    classes = [f"Legacy Role {i:02d}" for i in range(29)]
    manifest = {"trained_classes": classes}
    model = SimpleNamespace(n_features_in_=6384, classes_=list(range(29)))
    vectorizer = SimpleNamespace(vocabulary_={f"term_{i}": i for i in range(6000)})
    scaler = SimpleNamespace(n_features_in_=384)
    encoder = SimpleNamespace(classes_=classes)

    validate_legacy_v1_loaded_components(model, vectorizer, scaler, encoder, manifest)

    bad_model = SimpleNamespace(n_features_in_=6383, classes_=list(range(29)))
    with pytest.raises(LegacyArtifactContractError, match="expected 6384"):
        validate_legacy_v1_loaded_components(bad_model, vectorizer, scaler, encoder, manifest)
