"""Create an explicit hash-locked manifest for the existing v1 production bundle.

This does not train, deserialize, rewrite, migrate, or promote model artifacts.
It reads training_meta.json and hashes the six existing artifact files only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from models.legacy_artifact_contract import REQUIRED_LEGACY_ARTIFACTS, LEGACY_BUNDLE_TYPE
from models.preprocessing import PREPROCESSING_VERSION

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARTIFACT_DIR = PROJECT_ROOT / "models" / "artifacts"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_manifest(artifact_dir: Path) -> dict:
    artifact_dir = Path(artifact_dir)
    missing = [name for name in REQUIRED_LEGACY_ARTIFACTS if not (artifact_dir / name).is_file()]
    if missing:
        raise SystemExit(f"Cannot create legacy manifest; missing files: {', '.join(missing)}")

    metadata_path = artifact_dir / "training_meta.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    classes = metadata.get("classes")
    if (
        metadata.get("taxonomy_version") != "1.0"
        or metadata.get("best_model") != "RandomForest"
        or metadata.get("sbert_model") != "all-MiniLM-L6-v2"
        or metadata.get("num_classes") != 29
        or not isinstance(classes, list)
        or len(classes) != 29
        or len(set(classes)) != 29
    ):
        raise SystemExit(
            "Refusing to mark this bundle as legacy v1: training_meta.json must declare "
            "RandomForest, taxonomy 1.0, all-MiniLM-L6-v2 and exactly 29 unique classes."
        )

    hashes = {name: sha256_file(artifact_dir / name) for name in REQUIRED_LEGACY_ARTIFACTS}
    trained_at = str(metadata.get("trained_at", ""))
    derived_stamp = trained_at[:10] if len(trained_at) >= 10 else "date-unknown"
    model_version = f"legacy-randomforest-v1-{derived_stamp}"

    # The original training_meta does not record run ID or a dataset fingerprint.
    # Keep both null instead of inventing provenance.
    return {
        "manifest_schema_version": 1,
        "artifact_bundle_type": LEGACY_BUNDLE_TYPE,
        "legacy_v1_inference_only": True,
        "manifest_created_at": datetime.now(timezone.utc).isoformat(),
        "model_version": model_version,
        "model_version_source": "derived identifier; original metadata did not declare model_version",
        "taxonomy_version": "1.0",
        "training_run_id": None,
        "training_run_id_status": "NOT_RECORDED_IN_ORIGINAL_METADATA",
        "trained_at": metadata.get("trained_at"),
        "dataset_fingerprint": None,
        "dataset_fingerprint_status": "NOT_RECORDED_IN_ORIGINAL_METADATA",
        "embedding_model": metadata["sbert_model"],
        "embedding_dim": 384,
        "preprocessing_version": PREPROCESSING_VERSION,
        "preprocessing_provenance": (
            "Legacy training clean_text and the current inference cleaner were source-reviewed "
            "for equivalent identity-line, URL, email, phone, control-character and whitespace transforms. "
            "Original training metadata did not store a preprocessing version."
        ),
        "trained_classes": list(classes),
        "feature_dimensions": {
            "tfidf_features": 6000,
            "embedding_features": 384,
            "classifier_features": 6384,
        },
        "class_evaluation_status": {
            role: {"evaluation_status": "LEGACY_REPORTED_METRICS_NOT_INDEPENDENTLY_REVALIDATED"}
            for role in classes
        },
        "metrics": {
            "accuracy": metadata.get("accuracy"),
            "macro_f1": metadata.get("macro_f1"),
            "weighted_f1": metadata.get("weighted_f1"),
            "reported_train_samples": metadata.get("train_samples"),
            "reported_test_samples": metadata.get("test_samples"),
            "source": "original training_meta.json; claims not independently revalidated by this manifest",
        },
        "evaluation_status": "LEGACY_REPORTED_METRICS_NOT_INDEPENDENTLY_REVALIDATED",
        "inference_policy": {
            "confidence_threshold": 0.0,
            "low_confidence_action": "preserve_legacy_v1_prediction_behavior",
            "confidence_semantics": "classifier output confidence; not calibrated hiring-fit probability",
        },
        "artifact_hashes_sha256": hashes,
        "promotion_status": "LEGACY_PRODUCTION_BASELINE",
        "promotion_to_v2_allowed": False,
        "runtime_compatibility": "v1_inference_only; never relabel as taxonomy v2",
    }


def write_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="artifact-manifest-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(manifest, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.remove(temp_name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument(
        "--acknowledge-legacy-v1",
        action="store_true",
        help="Explicitly allow the exact hash-verified v1 model to run in v1 inference-only mode.",
    )
    args = parser.parse_args()
    if not args.acknowledge_legacy_v1:
        parser.error("Pass --acknowledge-legacy-v1 to explicitly enable the existing v1 inference-only bundle.")

    manifest = create_manifest(args.artifacts_dir)
    path = args.artifacts_dir / "artifact_manifest.json"
    write_manifest(path, manifest)
    print(f"Legacy v1 artifact manifest created: {path}")
    print(f"Model: {manifest['model_version']}")
    print(f"Taxonomy: {manifest['taxonomy_version']} ({len(manifest['trained_classes'])} classes)")
    print("Promotion to taxonomy v2: blocked")
    print("Artifact files were hashed, not deserialized or modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
