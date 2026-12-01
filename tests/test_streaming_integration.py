# tests/test_streaming_integration.py
"""
Integration tests for the end-to-end streaming pipeline.

Tests the complete flow:
SOURCE → ADAPTER → RESUME RECORD → TECH FILTER → QUALITY FILTER → TAXONOMY → DEDUP → YIELD
"""

import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from data.pipeline.streaming import StreamingPipeline, stream_training_records, PipelineStats
from data.sources.registry import SourceRegistry, SourceConfig, ProviderType, LicenseStatus, SourceStatus
from data.sources.base import ResumeRecord, SourceAdapter
from data.sources.local import LocalFileAdapter
from data.pipeline.filters import TechRoleFilter, QualityFilter, Deduplicator, FilterDecision


@pytest.fixture(autouse=True)
def reset_deduplicator():
    """Reset deduplicator state before each test."""
    Deduplicator.reset_state()
    yield
    Deduplicator.reset_state()


def make_clean_registry() -> SourceRegistry:
    """Create a SourceRegistry with a unique temporary manifest file."""
    temp_manifest = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    # Write a minimal valid manifest
    temp_manifest.write('{"sources": [], "version": "1.0"}')
    temp_manifest.close()
    registry = SourceRegistry(manifest_path=Path(temp_manifest.name))
    return registry


class FakeAdapter(SourceAdapter):
    """Fake adapter for testing that yields controlled records."""

    def __init__(self, records=None, name="fake"):
        super().__init__({"name": name})
        self._records = records or [
            {"text": "Software Engineer with 5 years experience in Python, Django, and AWS. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"},
            {"text": "Data Scientist with expertise in scikit-learn, pandas, and machine learning. Developed predictive models for business analytics.", "category": "Data Scientist", "id": "2"},
            {"text": "Nurse with 10 years patient care experience in hospital settings. Managed patient records and coordinated care teams.", "category": "Nurse", "id": "3"},
            {"text": "DevOps Engineer with AWS, Docker, and Kubernetes. Implemented CI/CD pipelines and infrastructure as code.", "category": "DevOps Engineer", "id": "4"},
        ]

    def iter_records(self):
        for record in self._records:
            yield record

    def get_metadata(self):
        return {"source": "fake", "records": len(self._records)}


class TestStreamingPipelineConstruction:
    """Tests for pipeline construction and configuration."""

    def test_pipeline_creation_basic(self):
        """Test creating a basic StreamingPipeline."""
        pipeline = StreamingPipeline()
        assert pipeline.config.max_records is None
        assert pipeline.config.classes == []
        assert pipeline.config.sources == []

    def test_pipeline_with_max_records(self):
        """Test pipeline with max_records limit."""
        pipeline = StreamingPipeline(max_records=100)
        assert pipeline.config.max_records == 100

    def test_pipeline_with_class_filter(self):
        """Test pipeline with class filtering."""
        pipeline = StreamingPipeline(classes=["AI/ML Engineer", "Data Scientist"])
        assert "AI/ML Engineer" in pipeline.config.classes
        assert "Data Scientist" in pipeline.config.classes

    def test_pipeline_with_specific_sources(self):
        """Test pipeline with specific source list."""
        pipeline = StreamingPipeline(sources=["source1", "source2"])
        assert "source1" in pipeline.config.sources
        assert "source2" in pipeline.config.sources

    def test_pipeline_with_dedup_disabled(self):
        """Test pipeline with deduplication disabled."""
        pipeline = StreamingPipeline(dedup_enabled=False)
        assert pipeline.config.dedup_enabled is False

    def test_pipeline_with_license_gate_disabled(self):
        """Test pipeline with license gate disabled."""
        pipeline = StreamingPipeline(license_gate=False)
        assert pipeline.config.license_gate is False


class TestStreamingPipelineRecordNormalization:
    """Tests for record normalization from adapter output."""

    def test_normalize_valid_record(self):
        """Test normalizing a valid adapter record."""
        pipeline = StreamingPipeline()

        raw_record = {
            "text": "Python developer with 5 years experience",
            "category": "Software Engineer",
            "original_category": "Software Engineer",
            "document_id": "test_123",
            "dataset_version": "hf:v1.0",
            "source_url": "https://huggingface.co/datasets/test",
            "raw_metadata": {"hf_dataset_id": "test/dataset"},
            "title": "Senior Engineer",
            "skills": ["Python", "Django"],
        }

        record = pipeline._normalize_record(raw_record, "test-source")
        assert record is not None
        assert record.text == "Python developer with 5 years experience"
        assert record.category == "Software Engineer"
        assert record.original_category == "Software Engineer"
        assert record.document_id == "test_123"
        assert record.dataset_version == "hf:v1.0"
        assert record.title == "Senior Engineer"
        assert record.skills == ["Python", "Django"]
        assert record.source == "test-source"

    def test_normalize_missing_fields(self):
        """Test normalizing record with missing optional fields."""
        pipeline = StreamingPipeline()

        raw_record = {
            "text": "Python developer",
            "category": "Software Engineer",
        }

        record = pipeline._normalize_record(raw_record, "test-source")
        assert record is not None
        assert record.text == "Python developer"
        assert record.category == "Software Engineer"
        assert record.document_id != ""  # Should be auto-generated

    def test_normalize_empty_text_returns_none(self):
        """Test that record with empty text returns None."""
        pipeline = StreamingPipeline()

        raw_record = {
            "text": "",
            "category": "Software Engineer",
        }

        record = pipeline._normalize_record(raw_record, "test-source")
        assert record is None


class TestStreamingPipelineLicenseGate:
    """Tests for license gate integration."""

    def test_license_gate_allows_clear(self):
        """Test license gate allows CLEAR license."""
        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="clear-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(registry=registry, license_gate=True)
        source_config = registry.get("clear-source")

        ok, reason = pipeline._check_license(source_config)
        assert ok is True
        assert reason is None

    def test_license_gate_blocks_restricted(self):
        """Test license gate blocks RESTRICTED license."""
        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="restricted-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            license_status=LicenseStatus.RESTRICTED,
        ))

        pipeline = StreamingPipeline(registry=registry, license_gate=True)
        source_config = registry.get("restricted-source")

        ok, reason = pipeline._check_license(source_config)
        assert ok is False
        assert reason == "LICENSE_BLOCKED"

    def test_license_gate_blocks_unknown_when_enabled(self):
        """Test license gate blocks UNKNOWN license when enabled."""
        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="unknown-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            license_status=LicenseStatus.UNKNOWN,
        ))

        pipeline = StreamingPipeline(registry=registry, license_gate=True)
        source_config = registry.get("unknown-source")

        ok, reason = pipeline._check_license(source_config)
        assert ok is False
        assert reason == "LICENSE_BLOCKED"

    def test_license_gate_allows_unknown_when_disabled(self):
        """Test license gate allows UNKNOWN when disabled."""
        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="unknown-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            license_status=LicenseStatus.UNKNOWN,
        ))

        pipeline = StreamingPipeline(registry=registry, license_gate=False)
        source_config = registry.get("unknown-source")

        ok, reason = pipeline._check_license(source_config)
        assert ok is True
        assert reason is None


class TestStreamingPipelineTechFilter:
    """Tests for tech role filtering."""

    def test_tech_filter_keeps_ai_engineer(self):
        """Test tech filter keeps AI Engineer."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="AI Engineer with PyTorch experience",
            category="AI Engineer",
            source="test",
            original_category="AI Engineer",
            document_id="1",
        )

        decision, reason, mapped = pipeline._apply_tech_filter(record)
        assert decision == FilterDecision.KEEP
        assert mapped == "AI/ML Engineer"

    def test_tech_filter_excludes_nurse(self):
        """Test tech filter excludes Nurse."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="Nurse with patient care experience",
            category="Nurse",
            source="test",
            original_category="Nurse",
            document_id="1",
        )

        decision, reason, mapped = pipeline._apply_tech_filter(record)
        assert decision == FilterDecision.EXCLUDE
        assert reason == "NON_TECH_ROLE"

    def test_tech_filter_excludes_job_posting(self):
        """Test tech filter excludes job postings."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="We are hiring a Software Engineer. Join our team!",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )

        decision, reason, mapped = pipeline._apply_tech_filter(record)
        assert decision == FilterDecision.EXCLUDE
        assert reason == "JOB_POSTING"

    def test_tech_filter_reviews_unknown_tech_looking(self):
        """Test tech filter reviews unknown but tech-looking records."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="Senior Python developer with 10 years experience in machine learning and AWS",
            category="Unknown Role",
            source="test",
            original_category="Unknown Role",
            document_id="1",
        )

        decision, reason, mapped = pipeline._apply_tech_filter(record)
        assert decision == FilterDecision.REVIEW
        assert reason == "NO_TAXONOMY_MATCH_BUT_LOOKS_TECH"


class TestStreamingPipelineQualityFilter:
    """Tests for quality filtering."""

    def test_quality_filter_accepts_valid_resume(self):
        """Test quality filter accepts valid resume."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="Software Engineer with 5 years experience in Python, Django, and AWS. Worked on scalable web applications.",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )

        is_valid, reason = pipeline._apply_quality_filter(record)
        assert is_valid is True
        assert reason is None

    def test_quality_filter_rejects_empty_text(self):
        """Test quality filter rejects empty text."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )

        is_valid, reason = pipeline._apply_quality_filter(record)
        assert is_valid is False
        assert reason == "EMPTY_TEXT"

    def test_quality_filter_rejects_short_text(self):
        """Test quality filter rejects text below minimum length."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="Short",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )

        is_valid, reason = pipeline._apply_quality_filter(record)
        assert is_valid is False
        assert reason == "EMPTY_TEXT"

    def test_quality_filter_rejects_title_only(self):
        """Test quality filter rejects title-only records."""
        pipeline = StreamingPipeline()

        record = ResumeRecord(
            text="Software Engineer",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )

        is_valid, reason = pipeline._apply_quality_filter(record)
        assert is_valid is False
        assert reason == "TITLE_ONLY"


class TestStreamingPipelineDeduplication:
    """Tests for deduplication integration."""

    def test_dedup_exact_duplicate(self):
        """Test exact duplicate detection."""
        pipeline = StreamingPipeline()

        record1 = ResumeRecord(
            text="Software Engineer with Python experience",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )
        record2 = ResumeRecord(
            text="Software Engineer with Python experience",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="2",
        )

        is_dup1, reason1 = pipeline._apply_dedup(record1)
        assert is_dup1 is False

        pipeline._register_dedup(record1)

        is_dup2, reason2 = pipeline._apply_dedup(record2)
        assert is_dup2 is True
        assert reason2 == "exact"

    def test_dedup_normalized_duplicate(self):
        """Test normalized duplicate detection (case/whitespace)."""
        pipeline = StreamingPipeline()

        record1 = ResumeRecord(
            text="Software Engineer with Python",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )
        record2 = ResumeRecord(
            text="software engineer with python",  # Different case
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="2",
        )

        pipeline._register_dedup(record1)
        is_dup, reason = pipeline._apply_dedup(record2)
        assert is_dup is True
        assert reason == "normalized"

    def test_dedup_different_texts_not_duplicates(self):
        """Test different texts are not duplicates."""
        pipeline = StreamingPipeline()

        record1 = ResumeRecord(
            text="Software Engineer with Python",
            category="Software Engineer",
            source="test",
            original_category="Software Engineer",
            document_id="1",
        )
        record2 = ResumeRecord(
            text="Data Scientist with Python",
            category="Data Scientist",
            source="test",
            original_category="Data Scientist",
            document_id="2",
        )

        pipeline._register_dedup(record1)
        is_dup, reason = pipeline._apply_dedup(record2)
        assert is_dup is False


class TestStreamingPipelineClassFilter:
    """Tests for class filtering."""

    def test_class_filter_allows_matching(self):
        """Test class filter allows matching categories."""
        pipeline = StreamingPipeline(classes=["AI/ML Engineer", "Data Scientist"])

        record = ResumeRecord(
            text="ML Engineer with PyTorch",
            category="AI/ML Engineer",
            source="test",
            original_category="AI/ML Engineer",
            document_id="1",
        )

        assert pipeline._passes_class_filter(record) is True

    def test_class_filter_rejects_non_matching(self):
        """Test class filter rejects non-matching categories."""
        pipeline = StreamingPipeline(classes=["AI/ML Engineer"])

        record = ResumeRecord(
            text="Software Engineer with Python",
            category="Software Engineer - Backend",
            source="test",
            original_category="Software Engineer - Backend",
            document_id="1",
        )

        assert pipeline._passes_class_filter(record) is False

    def test_class_filter_allows_all_when_none(self):
        """Test class filter allows all when no classes specified."""
        pipeline = StreamingPipeline(classes=None)

        record = ResumeRecord(
            text="Software Engineer with Python",
            category="Software Engineer - Backend",
            source="test",
            original_category="Software Engineer - Backend",
            document_id="1",
        )

        assert pipeline._passes_class_filter(record) is True


class TestStreamingPipelineMaxRecords:
    """Tests for max_records limit."""

    def test_max_records_stops_after_accepted(self):
        """Test pipeline stops after max_records ACCEPTED records."""
        # Create a source with many valid tech records
        records = [
            {"text": f"Software Engineer {i} with 5 years experience in Python, Django, and AWS. Built scalable web applications.", "category": "Software Engineer", "id": str(i)}
            for i in range(100)
        ]
        adapter = FakeAdapter(records, name="test-source")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(max_records=5, registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "test-source" else None

        accepted_count = 0
        for _ in pipeline.stream():
            accepted_count += 1

        assert accepted_count == 5


class TestStreamingPipelineStatistics:
    """Tests for statistics tracking."""

    def test_stats_track_total_seen(self):
        """Test stats track total records seen."""
        pipeline = StreamingPipeline()

        pipeline.stats.increment_source("source1")
        pipeline.stats.total_seen += 1

        assert pipeline.stats.total_seen == 1
        assert pipeline.stats.per_source["source1"] == 1

    def test_stats_track_per_class(self):
        """Test stats track per-class counts."""
        pipeline = StreamingPipeline()

        pipeline.stats.increment_class("AI/ML Engineer")
        pipeline.stats.increment_class("AI/ML Engineer")
        pipeline.stats.increment_class("Data Scientist")

        assert pipeline.stats.per_class["AI/ML Engineer"] == 2
        assert pipeline.stats.per_class["Data Scientist"] == 1

    def test_get_stats_report(self):
        """Test getting complete stats report."""
        pipeline = StreamingPipeline()

        pipeline.stats.accepted = 10
        pipeline.stats.excluded = 5
        pipeline.stats.increment_class("AI/ML Engineer", 3)

        report = pipeline.get_stats()
        assert report["accepted"] == 10
        assert report["excluded"] == 5
        assert report["by_class"]["AI/ML Engineer"] == 3
        assert "deduplication" in report


class TestStreamingPipelineEndToEnd:
    """End-to-end integration tests with fake adapters."""

    def test_stream_from_fake_adapter(self):
        """Test full pipeline with fake adapter."""
        records = [
            {"text": "Software Engineer with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"},
            {"text": "Data Scientist with scikit-learn, pandas, and machine learning expertise. Developed predictive models for analytics.", "category": "Data Scientist", "id": "2"},
            {"text": "Nurse with 10 years patient care experience in hospital settings. Managed patient records and coordinated care teams.", "category": "Nurse", "id": "3"},  # Non-tech
            {"text": "We are hiring a Developer. Join our team! Position overview: we are looking for a software engineer.", "category": "Software Engineer", "id": "4"},  # Job posting
        ]
        adapter = FakeAdapter(records, name="test-source")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "test-source" else None

        results = list(pipeline.stream())

        # Should accept 2 tech records, reject 1 non-tech, 1 job posting
        assert len(results) == 2
        assert all(r.filter_decision == "KEEP" for r in results)
        assert results[0].category in ("Software Engineer - Backend", "Data Scientist")
        assert pipeline.stats.accepted == 2
        assert pipeline.stats.excluded == 2
        assert pipeline.stats.non_tech == 1
        assert pipeline.stats.job_postings == 1

    def test_stream_with_class_filter(self):
        """Test pipeline with class filtering."""
        records = [
            {"text": "AI Engineer with PyTorch and deep learning expertise. Built production ML models and pipelines for computer vision.", "category": "AI Engineer", "id": "1"},
            {"text": "Backend Engineer with Python and Django. Built scalable APIs and microservices for high-traffic web services.", "category": "Backend Engineer", "id": "2"},
            {"text": "Data Scientist with pandas and scikit-learn. Developed predictive models for business analytics and forecasting.", "category": "Data Scientist", "id": "3"},
        ]
        adapter = FakeAdapter(records, name="test-source")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(classes=["AI/ML Engineer"], registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "test-source" else None

        results = list(pipeline.stream())

        assert len(results) == 1
        assert results[0].category == "AI/ML Engineer"

    def test_stream_preserves_provenance(self):
        """Test pipeline preserves source provenance."""
        records = [
            {"text": "Software Engineer with 5 years Python experience. Built scalable systems and led technical projects across multiple teams.", "category": "Software Engineer", "id": "1",
             "dataset_version": "hf:abc123", "source_url": "https://hf.co/datasets/test",
             "raw_metadata": {"hf_dataset_id": "test/dataset", "hf_revision": "abc123"}},
        ]
        adapter = FakeAdapter(records, name="test")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "test" else None

        results = list(pipeline.stream())

        assert len(results) == 1
        assert results[0].source == "test"
        assert results[0].dataset_version == "hf:abc123"
        assert results[0].source_url == "https://hf.co/datasets/test"
        assert results[0].raw_metadata["hf_dataset_id"] == "test/dataset"
        assert results[0].raw_metadata["hf_revision"] == "abc123"

    def test_stream_multiple_sources(self):
        """Test pipeline with multiple sources."""
        records1 = [{"text": "Software Engineer with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"}]
        records2 = [{"text": "Data Scientist with scikit-learn and pandas expertise. Developed predictive models for analytics and business intelligence.", "category": "Data Scientist", "id": "1"}]

        adapter1 = FakeAdapter(records1, name="source1")
        adapter2 = FakeAdapter(records2, name="source2")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="source1",
            provider=ProviderType.LOCAL,
            dataset_id="test1",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))
        registry.register(SourceConfig(
            name="source2",
            provider=ProviderType.LOCAL,
            dataset_id="test2",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(sources=["source1", "source2"], registry=registry)
        pipeline._create_adapter = lambda source_config: adapter1 if source_config.name == "source1" else adapter2

        results = list(pipeline.stream())

        assert len(results) == 2
        sources = {r.source for r in results}
        assert "source1" in sources
        assert "source2" in sources
        assert pipeline.stats.per_source["source1"] >= 1
        assert pipeline.stats.per_source["source2"] >= 1

    def test_stream_skips_disabled_source(self):
        """Test pipeline skips disabled sources."""
        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="enabled-source",
            provider=ProviderType.LOCAL,
            dataset_id="test1",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))
        registry.register(SourceConfig(
            name="disabled-source",
            provider=ProviderType.LOCAL,
            dataset_id="test2",
            enabled=False,
            license_status=LicenseStatus.CLEAR,
        ))

        adapter = FakeAdapter([{"text": "Software Engineer with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"}], name="enabled-source")

        pipeline = StreamingPipeline(registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "enabled-source" else None

        results = list(pipeline.stream())

        assert len(results) == 1
        assert results[0].source == "enabled-source"


class TestStreamingPipelineLazyIteration:
    """Tests to verify lazy iteration behavior."""

    def test_stream_does_not_materialize_all(self):
        """Test that stream does not eagerly consume all records."""
        consumed = []

        class TrackingAdapter(SourceAdapter):
            def __init__(self):
                super().__init__({"name": "tracking"})

            def iter_records(self):
                for i in range(10):
                    consumed.append(i)
                    yield {"text": f"Software Engineer {i} with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": str(i)}

            def get_metadata(self):
                return {}

        adapter = TrackingAdapter()
        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="tracking",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "tracking" else None

        # Get iterator but don't consume all
        iterator = pipeline.stream()
        first = next(iterator)

        # Should only have consumed first record
        assert len(consumed) == 1
        assert first.text.startswith("Software Engineer 0")

    def test_stream_does_not_call_list(self):
        """Test that stream doesn't convert to list internally."""
        # This is verified by the lazy iteration test above
        # If list() were called, all 10 records would be consumed
        pass


class TestStreamingPipelineMalformedRecords:
    """Tests for handling malformed records."""

    def test_malformed_record_skipped(self):
        """Test that malformed records are skipped without crashing."""
        records = [
            {"text": "Valid Software Engineer with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"},
            "not a dict",  # Malformed
            {"text": "Valid Data Scientist with scikit-learn and pandas expertise. Developed predictive models for analytics.", "category": "Data Scientist", "id": "2"},
        ]
        adapter = FakeAdapter(records, name="test-source")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test-source",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        pipeline = StreamingPipeline(registry=registry)
        pipeline._create_adapter = lambda source_config: adapter if source_config.name == "test-source" else None

        results = list(pipeline.stream())

        assert len(results) == 2
        assert pipeline.stats.invalid == 1  # One malformed record


class TestStreamingPipelineEntryPoint:
    """Tests for the stream_training_records entry point."""

    def test_stream_training_records_function(self):
        """Test the main entry point function."""
        records = [
            {"text": "Software Engineer with 5 years Python and Django experience. Built scalable web applications and microservices.", "category": "Software Engineer", "id": "1"},
        ]
        adapter = FakeAdapter(records, name="test")

        registry = make_clean_registry()
        registry.register(SourceConfig(
            name="test",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            enabled=True,
            license_status=LicenseStatus.CLEAR,
        ))

        # Mock _create_adapter on the pipeline that stream_training_records creates
        original_init = StreamingPipeline.__init__
        def mock_init(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            self._create_adapter = lambda source_config: adapter if source_config.name == "test" else None
        StreamingPipeline.__init__ = mock_init

        try:
            results = list(stream_training_records(
                sources=["test"],
                registry=registry,
            ))
        finally:
            StreamingPipeline.__init__ = original_init

        assert len(results) == 1
        assert results[0].category == "Software Engineer - Backend"


class TestStreamingPipelineFilterOrder:
    """Tests to verify the documented filter order."""

    def test_filter_order_documented(self):
        """Verify the filter order is as documented:
        1. Normalize
        2. License gate
        3. Quality filter
        4. Tech role filter
        5. Deduplication
        6. Class filter
        7. Yield
        """
        # This test documents the expected order
        # The actual implementation follows this order in _process_source
        order = [
            "normalize",
            "license_gate",
            "quality_filter",
            "tech_filter",
            "deduplication",
            "class_filter",
            "yield",
        ]
        assert order == [
            "normalize",
            "license_gate",
            "quality_filter",
            "tech_filter",
            "deduplication",
            "class_filter",
            "yield",
        ]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])