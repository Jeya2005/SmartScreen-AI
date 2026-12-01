"""Regression tests for Phase 1 evidence-only ranking explanations."""

try:
    from nlp import ranking_explainer
except ImportError:  # Allows this flattened uploaded snapshot to be tested locally.
    import ranking_explainer


def test_incomplete_history_does_not_produce_a_ranking_claim():
    result = ranking_explainer.generate_ranking_explanation(
        candidate_a={"name": "Candidate A", "confidence": 93.0},
        candidate_b={"name": "Candidate B", "confidence": 71.0},
        job_description="Senior Python Developer",
    )

    assert result["generated_by"] == "evidence_only_fallback"
    assert "Insufficient evidence" in result["summary"]
    assert "No causal explanation is inferred" in result["summary"]
    assert result["key_factors"] == []
    assert result["strengths_of_a"] == []
    assert result["strengths_of_b"] == []
    assert result["gaps_for_b"] == []
    assert result["evidence"] == []
    assert result["candidate_a"]["rank"] == "Unavailable"
    assert result["candidate_b"]["rank"] == "Unavailable"
    assert result["score_difference"] is None


def test_only_explicitly_stored_skill_terms_are_returned():
    result = ranking_explainer.generate_ranking_explanation(
        candidate_a={"name": "Candidate A", "matched_skills": ["Python"]},
        candidate_b={"name": "Candidate B", "matched_skills": [], "missing_skills": ["AWS"]},
        job_description="Senior Python Developer",
    )

    assert result["strengths_of_a"] == ["Python"]
    assert result["strengths_of_b"] == []
    assert result["gaps_for_b"] == ["AWS"]
    assert result["key_factors"] == []
    assert result["score_difference"] is None
    assert "No causal explanation is inferred" in result["summary"]
