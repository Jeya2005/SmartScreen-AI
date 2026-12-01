"""Tests for evidence-only candidate comparison; no LLM or causal ranking claims."""
from nlp.ranking_explainer import generate_ranking_explanation


def record(screening_id, status, *, score=80, similarity=65):
    requirement_id = "req-python"
    jd_evidence = {
        "evidence_id": "jd-python",
        "requirement_id": requirement_id,
        "source": "job_description",
        "value": "Python",
        "status": "matched",
    }
    evidence = [jd_evidence]
    if status == "matched":
        evidence.append({
            "evidence_id": f"resume-python-{screening_id}",
            "requirement_id": requirement_id,
            "source": "resume",
            "value": "Python",
            "status": "matched",
        })
    return {
        "screening_id": screening_id,
        "name": screening_id,
        "rank": 1 if screening_id.endswith("a") else 2,
        "ranking_basis": "jd_semantic_similarity",
        "classifier_confidence": score,
        "jd_semantic_similarity": similarity,
        "original_jd_sha256": "same-jd-hash",
        "requirement_comparison": {
            "skills": [{"requirement_id": requirement_id, "term": "Python", "status": status}],
            "experience": None,
            "education": [],
        },
        "evidence": evidence,
    }


def test_explanation_only_uses_persisted_evidence_and_neutral_factors():
    result = generate_ranking_explanation(record("candidate-a", "matched"), record("candidate-b", "not_found"))
    assert result["comparison_status"] == "evidence_only"
    assert result["ranking_basis"] == "jd_semantic_similarity"
    assert result["score_difference"] is None
    assert result["generated_by"] == "deterministic_stored_evidence"
    assert result["key_factors"]
    assert all(item["impact"] == "neutral" for item in result["key_factors"])
    assert all(item["text"] in {"Python"} for item in result["evidence"])
    assert "causal" in result["ranking_reason"].lower()


def test_missing_candidate_evidence_is_reported_as_unavailable_not_not_found():
    a = record("candidate-a", "matched")
    b = record("candidate-b", "not_found")
    b["requirement_comparison"]["skills"] = []
    b["evidence"] = []
    result = generate_ranking_explanation(a, b)
    factor = result["key_factors"][0]
    assert factor["candidate_b_value"] == "unavailable"
    assert factor["impact"] == "neutral"


def test_absent_original_jd_is_insufficient_evidence():
    a = record("candidate-a", "matched")
    b = record("candidate-b", "matched")
    a.pop("original_jd_sha256")
    result = generate_ranking_explanation(a, b)
    assert result["comparison_status"] == "insufficient_evidence"
    assert "Insufficient" in result["summary"]


def test_identical_scores_do_not_create_causal_ranking_explanation():
    a = record("candidate-a", "matched", score=90, similarity=78)
    b = record("candidate-b", "matched", score=90, similarity=78)
    result = generate_ranking_explanation(a, b)
    assert result["ranking_reason"].startswith("No causal ranking explanation")
    assert result["score_difference"] is None
    assert result["key_factors"] == []
