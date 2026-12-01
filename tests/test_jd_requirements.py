"""Unit tests for nlp.jd_requirements — pure regex extraction, no external dependencies."""
from nlp.jd_requirements import extract_jd_requirements


def test_years_required_plus_form():
    result = extract_jd_requirements("We require 5+ years of experience in backend development.")
    assert result["min_years_required"] == 5


def test_years_required_minimum_form():
    result = extract_jd_requirements("Minimum of 3 years experience with cloud platforms.")
    assert result["min_years_required"] == 3


def test_years_required_at_least_form():
    result = extract_jd_requirements("Candidates should have at least 2 years of relevant experience.")
    assert result["min_years_required"] == 2


def test_years_required_takes_max_when_multiple_mentioned():
    result = extract_jd_requirements(
        "2 years of experience with Python. 5+ years of experience in distributed systems preferred."
    )
    assert result["min_years_required"] == 5


def test_no_years_mentioned_returns_none():
    result = extract_jd_requirements("Looking for a passionate engineer to join our team.")
    assert result["min_years_required"] is None


def test_bachelor_degree_detected():
    result = extract_jd_requirements("Bachelor's degree in Computer Science required.")
    assert "bachelor" in result["degrees_required"]
    assert "master" not in result["degrees_required"]


def test_bachelor_degree_abbreviation_detected():
    result = extract_jd_requirements("B.Tech or B.E. in relevant field required.")
    assert "bachelor" in result["degrees_required"]


def test_master_degree_detected():
    result = extract_jd_requirements("Master's degree or MBA preferred.")
    assert "master" in result["degrees_required"]


def test_phd_detected():
    result = extract_jd_requirements("PhD in Machine Learning or related field required.")
    assert "phd" in result["degrees_required"]


def test_multiple_degrees_detected():
    result = extract_jd_requirements("Bachelor's required, Master's preferred.")
    assert "bachelor" in result["degrees_required"]
    assert "master" in result["degrees_required"]


def test_no_degree_mentioned_returns_empty_list():
    result = extract_jd_requirements("Looking for a passionate engineer to join our team.")
    assert result["degrees_required"] == []


def test_empty_string_returns_safe_defaults():
    result = extract_jd_requirements("")
    assert result["min_years_required"] is None
    assert result["degrees_required"] == []


def test_whitespace_only_returns_safe_defaults():
    result = extract_jd_requirements("   \n\t  ")
    assert result["min_years_required"] is None
    assert result["degrees_required"] == []


def test_combined_years_and_degree():
    result = extract_jd_requirements(
        "PhD in Machine Learning or related field, at least 2 years of research experience."
    )
    assert result["min_years_required"] == 2
    assert "phd" in result["degrees_required"]


def test_does_not_false_positive_on_resume_shaped_text():
    """Sanity check: function still works correctly if fed resume-shaped text,
    even though in production it's only ever called on JD text."""
    result = extract_jd_requirements(
        "John Doe has 7 years of experience as a Software Engineer with a Bachelor's degree in CS."
    )
    assert result["min_years_required"] == 7
    assert "bachelor" in result["degrees_required"]
