# tests/test_model_accuracy.py
"""
Tests that run only when model artifacts exist.
Skip gracefully during CI if artifacts haven't been trained yet.
"""
import pytest
from pathlib import Path
import numpy as np

ARTIFACTS = Path('models/artifacts')
artifacts_present = (
    (ARTIFACTS / 'category_classifier.joblib').exists() and
    (ARTIFACTS / 'tfidf_vectorizer.joblib').exists() and
    (ARTIFACTS / 'label_encoder.joblib').exists() and
    (ARTIFACTS / 'sbert_scaler.joblib').exists()
)

pytestmark = pytest.mark.skipif(
    not artifacts_present,
    reason="Model artifacts not found — run python -m models.train_model first"
)


@pytest.fixture(scope='module')
def artifacts():
    import joblib
    import torch
    from sentence_transformers import SentenceTransformer
    
    model   = joblib.load(ARTIFACTS / 'category_classifier.joblib')
    tfidf   = joblib.load(ARTIFACTS / 'tfidf_vectorizer.joblib')
    encoder = joblib.load(ARTIFACTS / 'label_encoder.joblib')
    scaler  = joblib.load(ARTIFACTS / 'sbert_scaler.joblib')
    
    # Load SBERT
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    sbert = SentenceTransformer('all-MiniLM-L6-v2', device=device)
    
    return {
        'model':   model,
        'tfidf':   tfidf,
        'encoder': encoder,
        'scaler':  scaler,
        'sbert':   sbert,
    }


def _build_hybrid_features(text, artifacts):
    """Build hybrid features (SBERT + TF-IDF) matching training pipeline."""
    # SBERT embedding
    emb = artifacts['sbert'].encode(
        [text], 
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    ).astype(np.float32)
    emb_sc = artifacts['scaler'].transform(emb)
    
    # TF-IDF
    tfidf_v = artifacts['tfidf'].transform([text]).toarray().astype(np.float32)
    
    # Combine
    return np.hstack([emb_sc, tfidf_v])


class TestModelArtifacts:
    def test_model_loads(self, artifacts):
        assert artifacts['model'] is not None

    def test_tfidf_loads(self, artifacts):
        assert artifacts['tfidf'] is not None

    def test_scaler_loads(self, artifacts):
        assert artifacts['scaler'] is not None

    def test_sbert_loads(self, artifacts):
        assert artifacts['sbert'] is not None

    def test_encoder_has_classes(self, artifacts):
        assert len(artifacts['encoder'].classes_) > 0

    def test_encoder_classes_are_strings(self, artifacts):
        for cls in artifacts['encoder'].classes_:
            assert isinstance(cls, str)

    def test_prediction_returns_valid_class(self, artifacts):
        sample = "Python developer with 3 years of experience in machine learning and TensorFlow"
        X = _build_hybrid_features(sample, artifacts)
        pred = artifacts['model'].predict(X)[0]
        label = artifacts['encoder'].inverse_transform([pred])[0]
        assert label in artifacts['encoder'].classes_

    def test_predict_proba_sums_to_one(self, artifacts):
        sample = "Java Spring Boot developer with microservices and AWS experience"
        X = _build_hybrid_features(sample, artifacts)
        proba = artifacts['model'].predict_proba(X)[0]
        assert abs(proba.sum() - 1.0) < 1e-5

    def test_confidence_in_valid_range(self, artifacts):
        sample = "Data analyst with SQL, Python, Tableau and Power BI skills"
        X = _build_hybrid_features(sample, artifacts)
        proba = artifacts['model'].predict_proba(X)[0]
        conf = float(proba.max()) * 100
        assert 0.0 <= conf <= 100.0

    def test_training_meta_exists(self):
        meta_path = ARTIFACTS / 'training_meta.json'
        assert meta_path.exists(), "training_meta.json missing — re-run train_model.py"

    def test_training_meta_has_required_keys(self):
        import json
        meta = json.loads((ARTIFACTS / 'training_meta.json').read_text())
        for key in ('best_model', 'accuracy', 'macro_f1', 'num_classes', 'trained_at'):
            assert key in meta, f"Missing key in training_meta.json: {key}"

    def test_accuracy_above_threshold(self):
        import json
        meta = json.loads((ARTIFACTS / 'training_meta.json').read_text())
        assert meta.get('accuracy', 0) >= 0.75, \
            f"Model accuracy {meta.get('accuracy')} is below 0.75 — consider retraining"