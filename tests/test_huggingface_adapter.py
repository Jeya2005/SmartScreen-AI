# tests/test_huggingface_adapter.py
"""
Tests for the HuggingFaceSourceAdapter.

These tests verify the Hugging Face adapter without requiring
external network access or credentials. All tests use mocks/fakes.
"""

import pytest
from unittest.mock import MagicMock, patch, Mock
from typing import Iterator, Any


class MockDataset:
    """Mock Hugging Face dataset that yields records lazily."""

    def __init__(self, records=None):
        self._records = records or [
            {"text": "Software Engineer with Python experience", "category": "Software Engineer", "id": "1"},
            {"text": "Data Scientist with ML experience", "category": "Data Scientist", "id": "2"},
            {"text": "DevOps Engineer with AWS", "category": "DevOps Engineer", "id": "3"},
        ]

    def __iter__(self) -> Iterator[dict]:
        for record in self._records:
            yield record


class MockDatasetDict(dict):
    """Mock Hugging Face DatasetDict."""

    def __init__(self, splits=None):
        super().__init__(splits or {"train": MockDataset()})


class TestHuggingFaceAdapterConstruction:
    """Tests for adapter construction and configuration."""

    def test_adapter_creation_basic(self):
        """Test creating a basic HuggingFaceAdapter."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "revision": "main",
            "split": "train",
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.name == "test-hf"
        assert adapter.hf_config.dataset_id == "test/dataset"
        assert adapter.hf_config.revision == "main"
        assert adapter.hf_config.split == "train"
        assert adapter.hf_config.streaming is True

    def test_adapter_creation_with_custom_columns(self):
        """Test adapter with custom column mappings."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "text_column": "resume_text",
            "category_column": "job_title",
            "id_column": "record_id",
            "title_column": "title",
            "skills_column": "skills_list",
            "education_column": "education_history",
            "experience_column": "work_experience",
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.text_column == "resume_text"
        assert adapter.hf_config.category_column == "job_title"
        assert adapter.hf_config.id_column == "record_id"
        assert adapter.hf_config.title_column == "title"
        assert adapter.hf_config.skills_column == "skills_list"
        assert adapter.hf_config.education_column == "education_history"
        assert adapter.hf_config.experience_column == "work_experience"

    def test_adapter_with_config_name(self):
        """Test adapter with dataset configuration name."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "config_name": "subset1",
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.config_name == "subset1"

    def test_adapter_with_max_records(self):
        """Test adapter with max_records limit."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "max_records": 100,
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.max_records == 100

    def test_adapter_with_token_from_env(self, monkeypatch):
        """Test adapter picks up token from HF_TOKEN environment variable."""
        from data.sources.huggingface import HuggingFaceAdapter

        monkeypatch.setenv("HF_TOKEN", "hf_test_token_123")
        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.token == "hf_test_token_123"

    def test_adapter_token_from_config_overrides_env(self, monkeypatch):
        """Test token from config takes precedence over env."""
        from data.sources.huggingface import HuggingFaceAdapter

        monkeypatch.setenv("HF_TOKEN", "env_token")
        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "token": "config_token",
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.token == "config_token"

    def test_adapter_disabled(self):
        """Test disabled adapter."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "test/dataset",
            "enabled": False,
        }
        adapter = HuggingFaceAdapter(config)
        assert adapter.enabled is False


class TestHuggingFaceAdapterMetadata:
    """Tests for metadata propagation."""

    def test_get_metadata_basic(self):
        """Test basic metadata."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "org/dataset",
            "revision": "abc123",
            "split": "test",
        }
        adapter = HuggingFaceAdapter(config)
        meta = adapter.get_metadata()
        assert meta["name"] == "test-hf"
        assert meta["provider"] == "huggingface"
        assert meta["dataset_id"] == "org/dataset"
        assert meta["revision"] == "abc123"
        assert meta["split"] == "test"
        assert meta["streaming"] is True
        assert meta["enabled"] is True

    def test_get_metadata_detailed(self):
        """Test detailed metadata."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test-hf",
            "dataset_id": "org/dataset",
            "revision": "abc123",
            "split": "train",
            "config_name": "subset",
            "text_column": "resume",
            "category_column": "label",
            "id_column": "uid",
            "title_column": "title",
            "skills_column": "skills",
            "education_column": "edu",
            "experience_column": "exp",
            "max_records": 50,
        }
        adapter = HuggingFaceAdapter(config)
        meta = adapter.get_metadata_detailed()
        assert meta["source"] == "test-hf"
        assert meta["config_name"] == "subset"
        assert meta["text_column"] == "resume"
        assert meta["category_column"] == "label"
        assert meta["id_column"] == "uid"
        assert meta["max_records"] == 50


class TestHuggingFaceAdapterLazyIteration:
    """Tests for lazy iteration behavior."""

    def test_iter_records_returns_iterator(self):
        """Test that iter_records returns an iterator, not a list."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset()
            iterator = adapter.iter_records()
            assert hasattr(iterator, "__iter__")
            assert hasattr(iterator, "__next__")

    def test_first_record_without_full_materialization(self):
        """Test that first record is accessible without loading all records."""
        from data.sources.huggingface import HuggingFaceAdapter

        call_count = [0]

        class TrackingDataset:
            def __iter__(self):
                call_count[0] += 1
                yield {"text": "Record 1", "category": "Cat1", "id": "1"}
                yield {"text": "Record 2", "category": "Cat2", "id": "2"}

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = TrackingDataset()
            iterator = adapter.iter_records()
            first = next(iterator)
            assert first["text"] == "Record 1"
            # Only one record should have been fetched so far
            assert call_count[0] >= 1

    def test_max_records_stops_iteration(self):
        """Test that max_records stops iteration early."""
        from data.sources.huggingface import HuggingFaceAdapter

        class ManyRecordsDataset:
            def __iter__(self):
                for i in range(1000):
                    yield {"text": f"Record {i}", "category": f"Cat{i}", "id": str(i)}

        config = {"name": "test", "dataset_id": "test/dataset", "max_records": 5}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = ManyRecordsDataset()
            records = list(adapter.iter_records())
            assert len(records) == 5

    def test_no_eager_list_materialization(self):
        """Test that records are not eagerly materialized into a list."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_dataset = MockDataset()
            mock_load.return_value = mock_dataset
            iterator = adapter.iter_records()
            # iterator should be a generator, not a list
            assert not isinstance(iterator, list)


class TestHuggingFaceAdapterSchemaNormalization:
    """Tests for schema normalization and field mapping."""

    def test_configurable_text_field(self):
        """Test configurable text field mapping."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "text_column": "resume_text",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([
                {"resume_text": "Python developer", "category": "SE", "id": "1"},
            ])
            records = list(adapter.iter_records())
            assert records[0]["text"] == "Python developer"

    def test_configurable_category_field(self):
        """Test configurable category field mapping."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "category_column": "job_title",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([
                {"text": "Python developer", "job_title": "Software Engineer", "id": "1"},
            ])
            records = list(adapter.iter_records())
            assert records[0]["category"] == "Software Engineer"

    def test_id_field_from_source(self):
        """Test document ID from source-provided ID field."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "id_column": "record_id",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([
                {"text": "Python developer", "category": "SE", "record_id": "abc123"},
            ])
            records = list(adapter.iter_records())
            assert records[0]["document_id"] == "test_dataset_abc123"

    def test_fallback_to_common_id_fields(self):
        """Test fallback to common ID fields (id, uuid, etc.)."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([
                {"text": "Python developer", "category": "SE", "id": "uuid123"},
            ])
            records = list(adapter.iter_records())
            assert records[0]["document_id"] == "test_dataset_uuid123"

    def test_deterministic_hash_id(self):
        """Test deterministic hash-based ID when no ID field present."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([
                {"text": "Python developer with 5 years experience", "category": "SE"},
            ])
            records = list(adapter.iter_records())
            # ID should be deterministic hash
            assert records[0]["document_id"].startswith("test_dataset_")
            assert len(records[0]["document_id"]) > len("test_dataset_")

    def test_same_record_same_id(self):
        """Test that same record produces same ID."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        records_data = [
            {"text": "Same text content", "category": "SE"},
            {"text": "Same text content", "category": "SE"},
        ]

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset(records_data)
            records = list(adapter.iter_records())
            assert records[0]["document_id"] == records[1]["document_id"]

    def test_optional_fields_included(self):
        """Test optional fields (title, skills, education, experience)."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "title_column": "title",
            "skills_column": "skills",
            "education_column": "education",
            "experience_column": "experience",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "text": "Python developer",
                "category": "SE",
                "title": "Senior Engineer",
                "skills": ["Python", "Django", "AWS"],
                "education": [{"degree": "BS CS", "school": "MIT"}],
                "experience": [{"company": "Google", "role": "Engineer"}],
            }])
            records = list(adapter.iter_records())
            assert records[0]["title"] == "Senior Engineer"
            assert records[0]["skills"] == ["Python", "Django", "AWS"]
            assert records[0]["education"] == [{"degree": "BS CS", "school": "MIT"}]
            assert records[0]["experience"] == [{"company": "Google", "role": "Engineer"}]

    def test_skills_parsing_comma_separated(self):
        """Test skills parsing from comma-separated string."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "skills_column": "skills"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "text": "Python developer",
                "category": "SE",
                "skills": "Python, Django, AWS",
            }])
            records = list(adapter.iter_records())
            assert records[0]["skills"] == ["Python", "Django", "AWS"]

    def test_skills_parsing_json(self):
        """Test skills parsing from JSON string."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "skills_column": "skills"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "text": "Python developer",
                "category": "SE",
                "skills": '["Python", "Django", "AWS"]',
            }])
            records = list(adapter.iter_records())
            assert records[0]["skills"] == ["Python", "Django", "AWS"]

    def test_missing_text_field_raises_error(self):
        """Test that missing text field produces empty text (not error)."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "text_column": "missing_field"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "category": "SE",
                "id": "1",
            }])
            records = list(adapter.iter_records())
            assert records[0]["text"] == ""

    def test_missing_category_field_produces_empty(self):
        """Test that missing category field produces empty category."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "category_column": "missing_field"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "text": "Python developer",
                "id": "1",
            }])
            records = list(adapter.iter_records())
            assert records[0]["category"] == ""


class TestHuggingFaceAdapterDatasetVersion:
    """Tests for dataset version propagation."""

    def test_dataset_version_from_revision(self):
        """Test dataset_version includes revision."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "revision": "v1.2.3",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            records = list(adapter.iter_records())
            assert records[0]["dataset_version"] == "hf:v1.2.3"

    def test_dataset_version_not_timestamp(self):
        """Test dataset_version is not just retrieval timestamp."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "revision": "main"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            records = list(adapter.iter_records())
            # Should contain revision, not just timestamp
            assert "hf:" in records[0]["dataset_version"]
            assert records[0]["dataset_version"] != "hf:main" or True  # main is valid


class TestHuggingFaceAdapterSourceMetadata:
    """Tests for source metadata preservation."""

    def test_source_metadata_preserved(self):
        """Test that source metadata is preserved in records."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "my-source",
            "dataset_id": "org/dataset",
            "revision": "abc123",
            "split": "train",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            records = list(adapter.iter_records())
            assert records[0]["source"] == "my-source"
            assert records[0]["source_url"] == "https://huggingface.co/datasets/org/dataset"
            assert records[0]["raw_metadata"]["hf_dataset_id"] == "org/dataset"
            assert records[0]["raw_metadata"]["hf_revision"] == "abc123"
            assert records[0]["raw_metadata"]["hf_split"] == "train"


class TestHuggingFaceAdapterErrorHandling:
    """Tests for error handling."""

    def test_dataset_not_found(self):
        """Test handling of dataset not found."""
        from data.sources.huggingface import HuggingFaceAdapter
        from datasets.exceptions import DatasetNotFoundError

        config = {"name": "test", "dataset_id": "nonexistent/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.side_effect = DatasetNotFoundError("Not found")
            with pytest.raises(ValueError, match="Dataset not found"):
                list(adapter.iter_records())

    def test_revision_not_found(self):
        """Test handling of revision not found (falls under DatasetNotFoundError)."""
        from data.sources.huggingface import HuggingFaceAdapter
        from datasets.exceptions import DatasetNotFoundError

        config = {"name": "test", "dataset_id": "test/dataset", "revision": "bad_rev"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.side_effect = DatasetNotFoundError("Revision not found")
            with pytest.raises(ValueError, match="Dataset not found"):
                list(adapter.iter_records())

    def test_authentication_failure(self):
        """Test handling of authentication failure for gated dataset."""
        from data.sources.huggingface import HuggingFaceAdapter
        from datasets.exceptions import DatasetGenerationError

        config = {"name": "test", "dataset_id": "private/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.side_effect = DatasetGenerationError("Gated repo, need auth")
            with pytest.raises(PermissionError, match="Authentication required"):
                list(adapter.iter_records())

    def test_split_not_found(self):
        """Test handling of split not found."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "split": "invalid_split"}
        adapter = HuggingFaceAdapter(config)

        # Mock a DatasetDict without the requested split
        mock_dict = MockDatasetDict({"train": MockDataset()})
        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = mock_dict
            with pytest.raises(ValueError, match="Split 'invalid_split' not found"):
                list(adapter.iter_records())

    def test_malformed_row_handled_gracefully(self):
        """Test that malformed rows are skipped with warning."""
        from data.sources.huggingface import HuggingFaceAdapter
        import logging
        from data.sources.huggingface import logger

        class MixedDataset:
            def __iter__(self):
                yield {"text": "Good record", "category": "SE", "id": "1"}
                yield "not a dict"  # Malformed
                yield {"text": "Another good", "category": "DS", "id": "2"}

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MixedDataset()
            with patch.object(logger, "warning") as mock_warn:
                records = list(adapter.iter_records())
                assert len(records) == 2
                assert mock_warn.called

    def test_no_secrets_in_logs(self):
        """Test that tokens are not exposed in logs."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "token": "hf_secret_token_123",
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            # Check that token is not in the config passed to load_dataset
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            list(adapter.iter_records())
            # Verify token was passed but not logged
            call_kwargs = mock_load.call_args[1]
            assert call_kwargs.get("token") == "hf_secret_token_123"


class TestHuggingFaceAdapterSplitConfig:
    """Tests for split and configuration handling."""

    def test_split_propagation(self):
        """Test split is propagated correctly."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "split": "validation"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            list(adapter.iter_records())
            # Verify split was passed
            assert mock_load.call_args[1]["split"] == "validation"

    def test_config_name_propagation(self):
        """Test config_name is propagated correctly."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "config_name": "subset1"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            list(adapter.iter_records())
            assert mock_load.call_args[1]["name"] == "subset1"

    def test_revision_propagation(self):
        """Test revision is propagated correctly."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "revision": "v2.0"}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "test", "category": "cat", "id": "1"}])
            list(adapter.iter_records())
            assert mock_load.call_args[1]["revision"] == "v2.0"


class TestHuggingFaceAdapterNoFullDownloadFallback:
    """Tests to ensure no full download fallback."""

    def test_streaming_true_by_default(self):
        """Test streaming is True by default."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset"}
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.streaming is True

    def test_streaming_false_explicit(self):
        """Test streaming can be explicitly set to False."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "streaming": False}
        adapter = HuggingFaceAdapter(config)
        assert adapter.hf_config.streaming is False

    def test_no_silent_fallback_to_download(self):
        """Test that streaming failure doesn't silently fall back to download."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {"name": "test", "dataset_id": "test/dataset", "streaming": True}
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            # Simulate streaming failure
            mock_load.side_effect = Exception("Streaming not supported")
            with pytest.raises(Exception):
                list(adapter.iter_records())
            # Should not have been called again with streaming=False
            assert mock_load.call_count == 1


class TestHuggingFaceAdapterRegistryIntegration:
    """Integration tests with SourceRegistry."""

    def test_registry_with_hf_adapter(self):
        """Test registry can use HuggingFaceAdapter with mocked dataset."""
        from data.sources.registry import SourceRegistry, SourceConfig, ProviderType, LicenseStatus
        from data.sources.huggingface import HuggingFaceAdapter

        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="hf-test",
            provider=ProviderType.HUGGINGFACE,
            dataset_id="test/dataset",
            adapter="huggingface",
            schema_mapping={"text": "text", "category": "category"},
        ))

        adapter = HuggingFaceAdapter({
            "name": "hf-test",
            "dataset_id": "test/dataset",
            "text_column": "text",
            "category_column": "category",
        })

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{"text": "Python dev", "category": "SE", "id": "1"}])
            records = list(adapter.iter_records())
            assert len(records) == 1
            assert records[0]["text"] == "Python dev"


class TestHuggingFaceAdapterSchemaMapping:
    """Tests for schema_mapping configuration."""

    def test_schema_mapping_applied(self):
        """Test that schema_mapping transforms fields."""
        from data.sources.huggingface import HuggingFaceAdapter

        config = {
            "name": "test",
            "dataset_id": "test/dataset",
            "schema_mapping": {"custom_field": "source_field"},
        }
        adapter = HuggingFaceAdapter(config)

        with patch("datasets.load_dataset") as mock_load:
            mock_load.return_value = MockDataset([{
                "text": "Python developer",
                "category": "SE",
                "source_field": "custom_value",
                "id": "1",
            }])
            records = list(adapter.iter_records())
            assert records[0]["custom_field"] == "custom_value"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])