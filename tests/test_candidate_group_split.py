# tests/test_candidate_group_split.py
"""Tests for candidate-group-aware splitting (data/pipeline/split.py).

Verifies identifier normalization, candidate grouping, and that no
candidate group crosses train/validation/test splits.
"""
from types import SimpleNamespace

import pytest

from data.pipeline.split import (
    CandidateGroupExtractor,
    CandidateGroupSplitter,
    create_candidate_group_split,
    verify_no_leakage,
)


def _rec(doc_id, text, category="Software Engineer - Backend", source="test_source"):
    return SimpleNamespace(
        document_id=doc_id,
        text=text,
        category=category,
        source=source,
    )


class TestCandidateGroupExtractor:
    def test_same_email_groups_together(self):
        extractor = CandidateGroupExtractor()
        g1 = extractor.process_record(_rec("a", "reach me at john.doe@example.com thanks"))
        g2 = extractor.process_record(_rec("b", "email JOHN.DOE@example.com preferred"))
        assert g1 == g2

    def test_different_emails_do_not_group(self):
        extractor = CandidateGroupExtractor()
        g1 = extractor.process_record(_rec("a", "contact alpha@example.com"))
        g2 = extractor.process_record(_rec("b", "contact beta@example.com"))
        assert g1 != g2

    def test_same_phone_groups_together(self):
        extractor = CandidateGroupExtractor()
        g1 = extractor.process_record(_rec("a", "call +1 555 123 4567 anytime"))
        g2 = extractor.process_record(_rec("b", "phone +15551234567"))
        assert g1 == g2

    def test_no_identifiers_yields_unique_groups(self):
        extractor = CandidateGroupExtractor()
        g1 = extractor.process_record(_rec("a", "plain resume text without contacts"))
        g2 = extractor.process_record(_rec("b", "another plain resume without contacts"))
        assert g1 != g2

    def test_group_metadata_preserved(self):
        extractor = CandidateGroupExtractor()
        extractor.process_record(_rec("a", "one@example.com"))
        extractor.process_record(_rec("b", "two@example.com"))
        groups = extractor.get_groups()
        assert len(groups) == 2
        assert all(len(g.document_ids) == 1 for g in groups.values())

    def test_stats_counts(self):
        extractor = CandidateGroupExtractor()
        extractor.process_record(_rec("a", "x@example.com or +1 555 123 4567"))
        extractor.process_record(_rec("b", "y@example.com"))
        stats = extractor.get_stats()
        assert stats["total_groups"] == 2
        assert stats["total_records"] == 2


class TestCandidateGroupSplit:
    def _records(self):
        recs = []
        for i in range(20):
            email = "user{}@example.com".format(i)
            recs.append(_rec("doc{}".format(i), "contact " + email))
        # Two extra resume versions belonging to candidate 0 (same email).
        recs.append(_rec("doc0b", "contact user0@example.com updated version"))
        recs.append(_rec("doc0c", "contact user0@example.com latest version"))
        return recs

    def test_split_has_no_group_leakage(self):
        records = self._records()
        result = create_candidate_group_split(
            records, train_ratio=0.7, validation_ratio=0.15, test_ratio=0.15, seed=42
        )
        extractor = CandidateGroupExtractor()
        mapping = extractor.process_records(records)
        is_clean, violations = verify_no_leakage(
            result.train, result.validation, result.test, mapping
        )
        assert is_clean, violations

    def test_same_candidate_stays_in_single_split(self):
        records = self._records()
        result = create_candidate_group_split(
            records, train_ratio=0.7, validation_ratio=0.15, test_ratio=0.15, seed=42
        )
        location = {}
        for split_name, split_records in (
            ("train", result.train),
            ("validation", result.validation),
            ("test", result.test),
        ):
            for r in split_records:
                location[r.document_id] = split_name
        candidate0_splits = {location[d] for d in ("doc0", "doc0b", "doc0c")}
        assert len(candidate0_splits) == 1

    def test_split_covers_all_records(self):
        records = self._records()
        result = create_candidate_group_split(records)
        assert len(result.train) + len(result.validation) + len(result.test) == len(records)

    def test_ratios_must_sum_to_one(self):
        with pytest.raises(ValueError):
            CandidateGroupSplitter(train_ratio=0.5, validation_ratio=0.2, test_ratio=0.2)

    def test_no_leakage_detector_reports_overlap(self):
        a = [_rec("a1", "same@example.com")]
        b = [_rec("b1", "mail same@example.com here")]
        extractor = CandidateGroupExtractor()
        mapping = extractor.process_records(a + b)
        is_clean, violations = verify_no_leakage(a, [], b, mapping)
        assert not is_clean
        assert violations
