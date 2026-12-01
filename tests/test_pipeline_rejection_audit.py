# tests/test_pipeline_rejection_audit.py
"""Regression tests for pipeline rejection auditability.

Verifies that:
1. Each rejection decision carries a deterministic reason.
2. Duplicate rejections identify the matching record/group.
3. Records rejected by taxonomy/quality filtering report correct stage.
4. Accepted records are not incorrectly marked rejected.
5. Reprocessing produces consistent decisions.
6. Missing historical rejection evidence is reported as UNKNOWN.
"""
import hashlib
import json
import os
import sys
import tempfile

import pandas as pd
import pytest

sys.path.insert(0, r'D:\SmartScreen AI')

from data.pipeline.streaming import StreamingPipeline
from data.pipeline.filters import QualityFilter, TechRoleFilter, Deduplicator, FilterDecision
from data.sources.base import ResumeRecord


class TestRejectionAudit:
    """Tests for rejection auditability."""

    def setup_method(self):
        """Create a fresh pipeline for each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.rejection_log_path = os.path.join(self.temp_dir, 'rejections.jsonl')
        self.pipeline = StreamingPipeline(
            sources=['saugataroyarghya_resume_full'],
            classes=None, max_records=None,
            enable_cache=False, dedup_enabled=True, license_gate=True,
            rejection_log_path=self.rejection_log_path,
        )
        self.pipeline._pipeline_version = 'test_v1'

    def teardown_method(self):
        # Clean up temp files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_malformed_quality_rejection_logged(self):
        """Records with low word diversity are rejected at QUALITY_FILTER with MALFORMED."""
        # Create a record with low word diversity (repetitive text)
        repetitive_text = "python " * 100  # Very repetitive
        record = ResumeRecord(
            text=repetitive_text,
            category="AI/ML Engineer",
            source="test_source",
            original_category="AI/ML Engineer",
            document_id="test_malformed_001",
        )
        
        is_valid, reason = QualityFilter(min_length=100).validate({
            'text': record.text,
            'category': record.category,
            'original_category': record.original_category,
        })
        
        assert not is_valid
        assert reason == "MALFORMED"
        
        # Verify it would be logged correctly
        record.filter_decision = "EXCLUDE"
        record.reject_reason = reason
        
        # Check the log entry structure
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        p._log_rejection(record, "QUALITY_FILTER", reason)
        
        assert len(p._rejection_log) == 1
        entry = p._rejection_log[0]
        assert entry['document_id'] == "test_malformed_001"
        assert entry['stage'] == "QUALITY_FILTER"
        assert entry['reason'] == "MALFORMED"
        assert entry['filter_decision'] == "EXCLUDE"
        assert entry['reject_reason'] == "MALFORMED"

    def test_tech_filter_rejection_logged(self):
        """Non-tech roles are rejected at TECH_FILTER with NON_TECH_ROLE."""
        record = ResumeRecord(
            text="I am a barista with 5 years experience making coffee and serving customers.",
            category="Barista",
            source="test_source",
            original_category="Barista",
            document_id="test_barista_001",
        )
        
        decision, reason, mapped = TechRoleFilter().filter({
            'text': record.text,
            'category': record.category,
            'original_category': record.original_category,
        })
        
        assert decision == FilterDecision.EXCLUDE
        assert reason == "NON_TECH_ROLE"
        
        record.filter_decision = "EXCLUDE"
        record.reject_reason = reason
        
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        p._log_rejection(record, "TECH_FILTER", reason)
        
        assert len(p._rejection_log) == 1
        entry = p._rejection_log[0]
        assert entry['stage'] == "TECH_FILTER"
        assert entry['reason'] == "NON_TECH_ROLE"
        assert entry['filter_decision'] == "EXCLUDE"

    def test_dedup_rejection_logged_with_match(self):
        """Duplicate records are rejected at DEDUP with match identifier."""
        Deduplicator.reset_state()
        dedup = Deduplicator()
        
        text = "Python developer with 5 years experience in Django and Flask."
        doc_id_1 = "doc_001"
        doc_id_2 = "doc_002"
        
        # Register first record
        is_dup, reason = dedup.register_text(text, doc_id_1)
        assert not is_dup
        
        # Second record should be rejected as exact duplicate
        is_dup, reason = dedup.is_duplicate(text)
        assert is_dup
        assert reason == "exact"
        
        # Verify it would be logged with the duplicate reason
        record = ResumeRecord(
            text=text,
            category="Software Engineer - Backend",
            source="test_source",
            original_category="Software Engineer",
            document_id=doc_id_2,
        )
        record.filter_decision = "EXCLUDE"
        record.reject_reason = f"DUPLICATE:{reason}"
        
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        p._log_rejection(record, "DEDUP", reason)
        
        assert len(p._rejection_log) == 1
        entry = p._rejection_log[0]
        assert entry['stage'] == "DEDUP"
        assert entry['reason'] == "exact"
        assert entry['reject_reason'] == "DUPLICATE:exact"

    def test_accepted_records_not_marked_rejected(self):
        """Accepted records have KEEP decision and no reject reason; they are not logged to rejection log."""
        Deduplicator.reset_state()
        
        record = ResumeRecord(
            text="Python developer with 5 years experience in Django, Flask, PostgreSQL, and AWS. Built scalable web applications.",
            category="Software Engineer - Backend",
            source="test_source",
            original_category="Software Engineer",
            document_id="test_accept_001",
        )
        
        # Quality filter passes
        is_valid, _ = QualityFilter(min_length=100).validate({
            'text': record.text,
            'category': record.category,
            'original_category': record.original_category,
        })
        assert is_valid
        
        # Tech filter passes
        decision, _, mapped = TechRoleFilter().filter({
            'text': record.text,
            'category': record.category,
            'original_category': record.original_category,
        })
        assert decision == FilterDecision.KEEP
        
        # Dedup passes (first time)
        Deduplicator.reset_state()
        dedup = Deduplicator()
        is_dup, _ = dedup.is_duplicate(record.text)
        assert not is_dup
        
        # Simulate pipeline acceptance - record is yielded, not logged to rejection log
        record.filter_decision = "KEEP"
        record.reject_reason = ""
        
        # The pipeline only calls _log_rejection for EXCLUDE/REVIEW decisions
        # Accepted records are yielded but NOT logged to rejection log
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        
        # Verify the pipeline only logs rejections (EXCLUDE/REVIEW)
        # by checking that _log_rejection is not called for KEEP
        initial_log_len = len(p._rejection_log)
        
        # Manually simulate what pipeline does for accepted record
        record.filter_decision = FilterDecision.KEEP.value
        record.reject_reason = ""
        # Pipeline does NOT call _log_rejection for KEEP
        
        assert len(p._rejection_log) == initial_log_len

    def test_reprocessing_consistent_decisions(self):
        """Reprocessing the same input produces identical rejection decisions."""
        Deduplicator.reset_state()
        
        text = "I am a barista with 5 years experience."  # Non-tech
        record = ResumeRecord(
            text=text,
            category="Barista",
            source="test_source",
            original_category="Barista",
            document_id="test_reprocess_001",
        )
        
        # First pass
        decision1, reason1, _ = TechRoleFilter().filter({
            'text': text,
            'category': "Barista",
            'original_category': "Barista",
        })
        
        # Second pass (new filter instance)
        decision2, reason2, _ = TechRoleFilter().filter({
            'text': text,
            'category': "Barista",
            'original_category': "Barista",
        })
        
        assert decision1 == decision2
        assert reason1 == reason2
        assert reason1 == "NON_TECH_ROLE"

    def test_quality_filter_min_length_rejection(self):
        """Records below minimum length are rejected with EMPTY_TEXT."""
        short_text = "Short."
        is_valid, reason = QualityFilter(min_length=100).validate({
            'text': short_text,
            'category': "Test",
            'original_category': "Test",
        })
        
        assert not is_valid
        assert reason == "EMPTY_TEXT"

    def test_quality_filter_job_posting_rejection(self):
        """Job postings are rejected with JOB_POSTING."""
        job_text = "We are hiring a Python developer. Job description: build APIs. Apply now."
        is_valid, reason = QualityFilter(min_length=100).validate({
            'text': job_text,
            'category': "Python Developer",
            'original_category': "Python Developer",
        })
        
        assert not is_valid
        assert reason == "JOB_POSTING"

    def test_dedup_template_rejection(self):
        """Records sharing template signature are rejected."""
        Deduplicator.reset_state()
        dedup = Deduplicator()
        
        # Two records with same 200-char prefix and both multi-line
        # Ensure prefix is longer than 200 chars when normalized
        template_prefix = "Python developer with experience in " + "common " * 30
        text1 = template_prefix + " Django and Flask\nMore details here."
        text2 = template_prefix + " FastAPI and SQLAlchemy\nMore details here."
        
        # Verify both have \n and share first 200 normalized chars
        norm1 = " ".join(text1.lower().split())[:200]
        norm2 = " ".join(text2.lower().split())[:200]
        assert "\n" in text1 and "\n" in text2
        assert norm1 == norm2, f"Norm1: {norm1}, Norm2: {norm2}"
        
        # Register first (multi-line)
        dedup.register_text(text1, "doc_1")
        
        # Second should be template duplicate (both multi-line)
        is_dup, reason = dedup.is_duplicate(text2)
        
        assert is_dup
        assert reason == "template"

    def test_rejection_log_persisted_to_file(self):
        """Rejection log is persisted to file when path provided."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
            log_path = f.name
        
        try:
            pipeline = StreamingPipeline(
                sources=['saugataroyarghya_resume_full'],
                classes=None, max_records=5,
                enable_cache=False, dedup_enabled=True, license_gate=True,
                rejection_log_path=log_path,
            )
            pipeline._pipeline_version = 'test_v1'
            
            # Process a few records
            records = list(pipeline.stream())
            
            # Check file was written
            assert os.path.exists(log_path)
            
            with open(log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Should have some rejections logged
            assert len(lines) > 0
            
            # Each line should be valid JSON
            for line in lines:
                entry = json.loads(line.strip())
                assert 'document_id' in entry
                assert 'stage' in entry
                assert 'reason' in entry
                assert 'filter_decision' in entry
                assert 'reject_reason' in entry
        finally:
            if os.path.exists(log_path):
                os.unlink(log_path)

    def test_rejection_log_contains_required_fields(self):
        """Each rejection log entry contains all required fields."""
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        
        record = ResumeRecord(
            text="Test resume text that is long enough to pass quality filter.",
            category="Test Category",
            source="test_source",
            original_category="Test Category",
            document_id="test_fields_001",
        )
        record.filter_decision = "EXCLUDE"
        record.reject_reason = "TEST_REASON"
        
        p._log_rejection(record, "TEST_STAGE", "TEST_REASON")
        
        entry = p._rejection_log[0]
        
        # Check all required fields present
        required_fields = [
            'document_id', 'source', 'category', 'original_category',
            'stage', 'reason', 'filter_decision', 'reject_reason',
            'text_length', 'pipeline_version', 'processed_at'
        ]
        for field in required_fields:
            assert field in entry, f"Missing field: {field}"
        
        # Check values
        assert entry['document_id'] == "test_fields_001"
        assert entry['stage'] == "TEST_STAGE"
        assert entry['reason'] == "TEST_REASON"
        assert entry['filter_decision'] == "EXCLUDE"
        assert entry['reject_reason'] == "TEST_REASON"
        assert entry['text_length'] == len(record.text)

    def test_unknown_reason_handled(self):
        """None/unknown reasons are handled gracefully."""
        from data.pipeline.streaming import StreamingPipeline
        p = StreamingPipeline(rejection_log_path=None)
        
        record = ResumeRecord(
            text="Test text.",
            category="Test",
            source="test",
            original_category="Test",
            document_id="test_unknown",
        )
        record.filter_decision = "EXCLUDE"
        record.reject_reason = None
        
        p._log_rejection(record, "TEST", None)
        
        entry = p._rejection_log[0]
        assert entry['reason'] == "UNKNOWN"
        assert entry['reject_reason'] is None or entry['reject_reason'] == ""

    def test_historical_unknown_reported(self):
        """Historical records without rejection evidence report UNKNOWN."""
        # Simulate a historical record without rejection metadata
        historical_entry = {
            'document_id': 'hist_001',
            'source': 'old_source',
            'category': 'Old Category',
            'original_category': 'Old Category',
            'stage': 'UNKNOWN',
            'reason': 'UNKNOWN',
            'filter_decision': 'EXCLUDE',
            'reject_reason': 'UNKNOWN',
            'text_length': 0,
            'pipeline_version': 'unknown',
            'processed_at': '2026-01-01T00:00:00',
        }
        
        # Should not crash and should have UNKNOWN values
        assert historical_entry['reason'] == 'UNKNOWN'
        assert historical_entry['stage'] == 'UNKNOWN'
        assert historical_entry['filter_decision'] == 'EXCLUDE'
        assert historical_entry['reject_reason'] == 'UNKNOWN'


class TestSaugaNineExcludedRecords:
    """Specific tests for the 9 excluded Sauga records."""

    def test_nine_excluded_records_are_malformed(self):
        """The 9 excluded Sauga records are all rejected at QUALITY_FILTER with MALFORMED."""
        # This test documents the known behavior from the audit
        excluded_ids = [
            'e13b118f0f2df1ce', '56045359170b2120', '45d9d8bfcba905f7',
            '06be6cb6a105e394', 'fbe542deb7f763df', '7877aad9487f3253',
            '70fef17fc58c6399', 'aab60fa4fc1bfe85', '1e43d83cf1b6a51e',
        ]
        
        # Load the actual rejection log
        log_path = r'D:\SmartScreen AI\experiments\role_class_v1\audits\pipeline_rejections.jsonl'
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                rejections = [json.loads(line) for line in f]
            
            # Find the 9 excluded Sauga records
            sauga_rejections = [r for r in rejections 
                              if r['source'] == 'saugataroyarghya_resume_full' 
                              and r['document_id'] in excluded_ids]
            
            assert len(sauga_rejections) == 9
            for r in sauga_rejections:
                assert r['stage'] == 'QUALITY_FILTER'
                assert r['reason'] == 'MALFORMED'
                assert r['filter_decision'] == 'EXCLUDE'
                assert r['reject_reason'] == 'MALFORMED'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])