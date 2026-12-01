from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pytest
from scipy import sparse
from sklearn.linear_model import LogisticRegression

from models.role_taxonomy import CANONICAL_ROLES, TAXONOMY_VERSION, canonicalize_role, migrate_legacy_label
from models.preprocessing import clean_resume_text, PREPROCESSING_VERSION
from models.dataset_provenance import fingerprint_frame
from models.artifact_contract import (
    REQUIRED_ARTIFACTS, build_artifact_manifest, write_artifact_manifest,
    validate_artifact_bundle, ArtifactContractError,
)
from models.evaluation import calibration_metrics, abstention_metrics, fairness_metrics


def _fake_manifest_bundle(tmp_path):
    for name in REQUIRED_ARTIFACTS:
        (tmp_path / name).write_bytes(("content:" + name).encode())
    return tmp_path


def test_v2_taxonomy_has_34_unique_canonical_roles():
    assert len(CANONICAL_ROLES) == 34
    assert len(CANONICAL_ROLES) == len(set(CANONICAL_ROLES))
    assert TAXONOMY_VERSION == "smartscreen_role_taxonomy_v2"


def test_taxonomy_never_returns_removed_noncanonical_alias_target():
    assert canonicalize_role("Database Administrator") is None
    assert canonicalize_role("Cybersecurity Analyst") is None
    assert canonicalize_role("Software Engineer") == "Software Engineer"


def test_legacy_contextual_mapping_requires_resume_evidence():
    result = migrate_legacy_label("Business Analyst", "")
    assert result["target_role"] is None
    result = migrate_legacy_label("Business Analyst", "Built Python ETL pipelines and SQL dashboards for AWS analytics.")
    assert result["target_role"] == "Technical Business Analyst"


def test_preprocessing_contract_removes_identity_and_is_repeatable():
    raw = "Name: Jane Doe\nEmail: jane@example.com\nPython developer with FastAPI and AWS."
    cleaned = clean_resume_text(raw)
    assert "jane@example.com" not in cleaned
    assert "Jane Doe" not in cleaned
    assert clean_resume_text(cleaned) == cleaned
    assert PREPROCESSING_VERSION.startswith("smartscreen_resume_clean_")


def test_dataset_fingerprint_is_order_invariant_and_content_sensitive():
    import pandas as pd
    a = pd.DataFrame([
        {"source":"s1", "category":"Python Developer", "text":"resume A", "is_synthetic":False},
        {"source":"s2", "category":"AI Engineer", "text":"resume B", "is_synthetic":False},
    ])
    b = a.iloc[::-1].reset_index(drop=True)
    assert fingerprint_frame(a) == fingerprint_frame(b)
    b.loc[0,"text"] = "different"
    assert fingerprint_frame(a) != fingerprint_frame(b)


def test_manifest_validates_hashes_and_contract(tmp_path):
    bundle = _fake_manifest_bundle(tmp_path)
    manifest = build_artifact_manifest(
        bundle, model_version="test-model-v2", training_run_id="run-123",
        dataset_fingerprint="a"*64, embedding_model="all-MiniLM-L6-v2", embedding_dim=384,
        trained_classes=["AI Engineer"], classes_without_independent_test_coverage=[],
        synthetic_only_classes=[], class_readiness={}, metrics={"accuracy":0.9},
        holdout_rows=20, synthetic_rows_in_holdout=0, production_use_allowed=True,
        production_comparison={"status":"COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"},
    )
    write_artifact_manifest(bundle, manifest)
    loaded = validate_artifact_bundle(bundle)
    assert loaded["taxonomy_version"] == TAXONOMY_VERSION
    (bundle / "label_encoder.joblib").write_bytes(b"tampered")
    with pytest.raises(ArtifactContractError, match="integrity check failed"):
        validate_artifact_bundle(bundle)


def test_manifest_rejects_legacy_taxonomy(tmp_path):
    bundle = _fake_manifest_bundle(tmp_path)
    manifest = build_artifact_manifest(
        bundle, model_version="test-model-v2", training_run_id="run-123",
        dataset_fingerprint="a"*64, embedding_model="all-MiniLM-L6-v2", embedding_dim=384,
        trained_classes=["AI Engineer"], classes_without_independent_test_coverage=[],
        synthetic_only_classes=[], class_readiness={}, metrics={"accuracy":0.9},
        holdout_rows=20, synthetic_rows_in_holdout=0, production_use_allowed=True,
        production_comparison={"status":"COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"},
    )
    manifest["taxonomy_version"] = "1.0"
    write_artifact_manifest(bundle, manifest)
    with pytest.raises(ArtifactContractError, match="Taxonomy mismatch"):
        validate_artifact_bundle(bundle)


def test_calibration_and_abstention_metrics_have_explicit_status():
    y = np.array([0,1,0,1])
    p = np.array([[.9,.1],[.2,.8],[.7,.3],[.1,.9]])
    cal = calibration_metrics(y,p,n_bins=5)
    assert cal["status"] == "ASSESSED"
    assert cal["multiclass_brier_score"] < 0.1
    abst = abstention_metrics(y, p.argmax(axis=1), p)
    assert abst["status"] == "ASSESSED"
    assert abst["ood_status"] == "NOT_ASSESSED"


def test_fairness_audit_does_not_infer_protected_attributes():
    result = fairness_metrics([0,1],[0,1],group_labels=None)
    assert result["status"] == "NOT_ASSESSED"
    assert "not inferred" in result["reason"]


def test_compare_models_fits_preprocessing_inside_each_cv_fold(monkeypatch):
    import models.train_model as trainer
    calls = []
    def fake_fit(texts, embeddings):
        calls.append(tuple(texts))
        x = np.asarray([[float(len(text))] for text in texts])
        return x, object(), object()
    def fake_transform(texts, embeddings, vectorizer, scaler):
        return np.asarray([[float(len(text))] for text in texts])
    monkeypatch.setattr(trainer, "fit_hybrid", fake_fit)
    monkeypatch.setattr(trainer, "transform_hybrid", fake_transform)
    monkeypatch.setattr(trainer, "candidates", lambda: {"LogisticRegression": LogisticRegression(max_iter=200)})
    texts = ["alpha" * (i+1) for i in range(12)]
    embeddings = np.zeros((12, 3), dtype=np.float32)
    y = np.array([0]*6 + [1]*6)
    groups = np.asarray([f"g{i}" for i in range(12)])
    trainer.compare_models(texts, embeddings, y, groups, 3)
    assert len(calls) == 3
    assert all(len(fold_training_texts) < len(texts) for fold_training_texts in calls)



def test_manifest_records_external_holdout_as_not_provided_by_default(tmp_path):
    bundle = _fake_manifest_bundle(tmp_path)
    manifest = build_artifact_manifest(
        bundle, model_version="test-model-v2", training_run_id="run-123",
        dataset_fingerprint="a"*64, embedding_model="all-MiniLM-L6-v2", embedding_dim=384,
        trained_classes=["AI Engineer"], classes_without_independent_test_coverage=[],
        synthetic_only_classes=[], class_readiness={}, metrics={"accuracy":0.9},
        holdout_rows=20, synthetic_rows_in_holdout=0, production_use_allowed=True,
        production_comparison={"status":"COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"},
    )
    assert manifest["external_independent_holdout"]["status"] == "NOT_PROVIDED"



def test_independent_holdout_loader_rejects_train_overlap(tmp_path, monkeypatch):
    import pandas as pd
    import models.train_model as trainer

    train_dir = tmp_path / "train"
    holdout_dir = tmp_path / "independent_holdout"
    train_dir.mkdir(); holdout_dir.mkdir()
    shared_text = "Independent backend engineer built Python REST services and deployed them to cloud infrastructure with monitoring and testing responsibilities." * 2
    train_file = train_dir / "training.csv"
    holdout_file = holdout_dir / "holdout.csv"
    pd.DataFrame([{"resume_text": shared_text, "category": "Python Developer"}]).to_csv(train_file, index=False)
    pd.DataFrame([{"resume_text": shared_text, "category": "Python Developer"}]).to_csv(holdout_file, index=False)
    training_frame, _ = trainer._load_one_resume_csv(train_file)
    monkeypatch.setattr(trainer, "license_record_for_path", lambda *a, **k: {
        "license": "Test license", "license_status": "CLEAR", "allowed_contexts": ["production"],
        "production_use_allowed": True, "evidence_url": "https://example.test/license",
    })
    with pytest.raises(ValueError, match="same SHA-256"):
        trainer.load_independent_holdout(holdout_dir, train_dir, training_frame)


def test_independent_holdout_loader_rejects_shared_template_prefix(tmp_path, monkeypatch):
    import pandas as pd
    import models.train_model as trainer

    train_dir = tmp_path / "train"
    holdout_dir = tmp_path / "independent_holdout"
    train_dir.mkdir(); holdout_dir.mkdir()
    common = "Distinct Candidate Header and Experience Summary " + ("shared template material " * 15)
    train_text = common + " unique training source Python APIs backend systems." * 2
    holdout_text = common + " unique separate holdout source Python APIs server systems." * 2
    train_file = train_dir / "training.csv"
    holdout_file = holdout_dir / "holdout.csv"
    pd.DataFrame([{"resume_text": train_text, "category": "Python Developer"}]).to_csv(train_file, index=False)
    pd.DataFrame([{"resume_text": holdout_text, "category": "Python Developer"}]).to_csv(holdout_file, index=False)
    training_frame, _ = trainer._load_one_resume_csv(train_file)
    monkeypatch.setattr(trainer, "license_record_for_path", lambda *a, **k: {
        "license": "Test license", "license_status": "CLEAR", "allowed_contexts": ["production"],
        "production_use_allowed": True, "evidence_url": "https://example.test/license",
    })
    with pytest.raises(ValueError, match="shared_template_signatures"):
        trainer.load_independent_holdout(holdout_dir, train_dir, training_frame)


def test_promotion_blocks_candidate_without_external_independent_holdout(tmp_path):
    from models.promote_candidate import promote
    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    bundle = _fake_manifest_bundle(candidate_dir)
    manifest = build_artifact_manifest(
        bundle, model_version="test-model-v2", training_run_id="run-123",
        dataset_fingerprint="a"*64, embedding_model="all-MiniLM-L6-v2", embedding_dim=384,
        trained_classes=["AI Engineer"], classes_without_independent_test_coverage=[],
        synthetic_only_classes=[], class_readiness={}, metrics={"accuracy":0.9},
        holdout_rows=20, synthetic_rows_in_holdout=0, production_use_allowed=True,
        production_comparison={"status":"COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"},
    )
    write_artifact_manifest(bundle, manifest)
    with pytest.raises(RuntimeError, match="genuinely independent external holdout"):
        promote(bundle, tmp_path / "production", approve=True)



def test_independent_holdout_evaluation_reports_unseen_roles_and_fairness_limit(tmp_path, monkeypatch):
    import numpy as np
    import pandas as pd
    import models.train_model as trainer

    class FakeModel:
        def predict(self, features):
            return np.asarray([0, 1, 0], dtype=int)
        def predict_proba(self, features):
            return np.asarray([[.8, .2], [.1, .9], [.7, .3]], dtype=float)

    class FakeEncoder:
        classes_ = np.asarray(["AI Engineer", "Python Developer"])
        def transform(self, labels):
            table = {label: i for i, label in enumerate(self.classes_)}
            return np.asarray([table[label] for label in labels], dtype=int)

    holdout = pd.DataFrame({
        "text": ["external resume one", "external resume two", "external resume three"],
        "category": ["AI Engineer", "Python Developer", "Software Engineer"],
        "source_path": ["ext/a.csv", "ext/a.csv", "ext/b.csv"],
    })
    monkeypatch.setattr(trainer, "get_sbert_embeddings", lambda texts, *a, **k: np.zeros((len(texts), 4), dtype=np.float32))
    monkeypatch.setattr(trainer, "transform_hybrid", lambda texts, embeddings, vectorizer, scaler: np.zeros((len(texts), 2)))
    monkeypatch.setattr(trainer, "compare_production_on_same_holdout", lambda *a, **k: {
        "status": "COMPARED_ON_SAME_EXTERNAL_HOLDOUT", "holdout_rows": 3,
    })
    metrics, comparison = trainer.evaluate_independent_holdout(
        FakeModel(), object(), object(), FakeEncoder(), holdout,
        device="cpu", embeddings_dir=tmp_path / "embeddings", reports_dir=tmp_path / "reports",
        production_artifacts_dir=tmp_path / "legacy",
    )
    assert metrics["status"] == "ASSESSED"
    assert metrics["rows"] == 3
    assert metrics["canonical_holdout_classes_not_trained"] == ["Software Engineer"]
    assert "Software Engineer" in metrics["per_class"]
    assert metrics["fairness"]["status"] == "NOT_ASSESSED"
    assert comparison["holdout_rows"] == 3


def test_runtime_manifest_requires_explicit_promotion(tmp_path):
    bundle = _fake_manifest_bundle(tmp_path)
    manifest = build_artifact_manifest(
        bundle, model_version="test-model-v2", training_run_id="run-123",
        dataset_fingerprint="a"*64, embedding_model="all-MiniLM-L6-v2", embedding_dim=384,
        trained_classes=["AI Engineer"], classes_without_independent_test_coverage=[],
        synthetic_only_classes=[], class_readiness={}, metrics={"accuracy":0.9},
        holdout_rows=20, synthetic_rows_in_holdout=0, production_use_allowed=True,
        production_comparison={"status":"COMPARED_ON_SAME_INTERNAL_SOURCE_SPLIT_HOLDOUT"},
    )
    write_artifact_manifest(bundle, manifest)
    with pytest.raises(ArtifactContractError, match="staged"):
        validate_artifact_bundle(bundle, require_promoted=True)
    manifest["promotion_status"] = "PROMOTED"
    write_artifact_manifest(bundle, manifest)
    assert validate_artifact_bundle(bundle, require_promoted=True)["promotion_status"] == "PROMOTED"


def test_license_registry_uses_dataset_path_not_ambiguous_basenames(tmp_path):
    from models.dataset_provenance import license_record_for_path
    data_root = tmp_path / "data"
    known = data_root / "jillanisofttech_updated-resume-dataset" / "UpdatedResumeDataSet.csv"
    ambiguous = data_root / "unrelated" / "UpdatedResumeDataSet.csv"
    known.parent.mkdir(parents=True); ambiguous.parent.mkdir(parents=True)
    known.write_text("fixture", encoding="utf-8")
    ambiguous.write_text("fixture", encoding="utf-8")
    assert license_record_for_path(known, data_root)["license_status"] == "CLEAR"
    assert license_record_for_path(ambiguous, data_root)["license_status"] == "UNKNOWN"
