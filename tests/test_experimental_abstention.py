# tests/test_experimental_abstention.py
"""
Regression tests for the experimental inference service's minimum-text abstention.

The experimental model (experiments/deadline_baseline_20261015) was trained on
texts with at least 80 cleaned characters (models/train_model.py rejects
shorter texts as 'text_too_short'). These tests pin the matching inference
behaviour: garbage or too-short inputs must produce an explicit error instead
of an unsupported canonical prediction, while substantive resumes classify
normally with an experimental flag.
"""
import sys
import tempfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models.train_model import CANONICAL_ROLES  # noqa: E402
from app.services_experimental import (  # noqa: E402
    MIN_CLASSIFICATION_TEXT_LENGTH,
    process_resume_file,
)


def _screen_text(content: str, suffix: str = '.txt'):
    """Write content to a temp file and screen it through the experimental service."""
    with tempfile.NamedTemporaryFile('w', suffix=suffix, delete=False,
                                     encoding='utf-8') as f:
        f.write(content)
        path = f.name
    try:
        return process_resume_file(path, '')
    finally:
        Path(path).unlink(missing_ok=True)


class TestMinTextAbstention:
    def test_threshold_matches_training_minimum(self):
        assert MIN_CLASSIFICATION_TEXT_LENGTH == 80

    def test_garbage_input_abstains_instead_of_predicting(self):
        result = _screen_text('x' * 20)
        assert 'error' in result, f"garbage input must produce an error, got: {result}"
        assert 'too short' in result['error'].lower()
        assert 'predicted_category' not in result

    def test_short_real_words_abstain(self):
        result = _screen_text('Java developer.')
        assert 'error' in result
        assert 'predicted_category' not in result

    def test_boundary_below_minimum_abstains(self):
        # Cleaned length strictly below the training minimum must abstain.
        result = _screen_text('a' * (MIN_CLASSIFICATION_TEXT_LENGTH - 1))
        assert 'error' in result

    def test_substantive_resume_classifies_with_experimental_flag(self):
        resume = (
            'PROFILE\n'
            'Java developer with 6+ years of experience building enterprise applications.\n'
            'SKILLS\n'
            'Java. Spring Boot, Hibernate, PostgreSQL, Kafka, Docker, Kubernetes.\n'
            'EXPERIENCE\n'
            'Designed event-driven microservices handling high transaction volumes.\n'
        )
        result = _screen_text(resume)
        assert 'error' not in result, f"unexpected error: {result.get('error')}"
        assert result['predicted_category'] in set(CANONICAL_ROLES)
        assert result['predicted_category'] == 'Java Developer'
        assert result['experimental_flag']


if __name__ == '__main__':
    sys.exit(pytest.main([__file__, '-v']))