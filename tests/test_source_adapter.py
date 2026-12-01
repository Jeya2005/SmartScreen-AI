# tests/test_source_adapter.py
"""
Tests for the SourceAdapter and SourceRegistry abstraction layer.

These tests verify the source abstraction layer without requiring
external network access or credentials.
"""

import tempfile
from pathlib import Path

import pytest

from data.sources.base import ResumeRecord
from data.sources.registry import SourceRegistry, SourceConfig, SourceStatus, LicenseStatus, ProviderType
from data.sources.local import LocalFileAdapter


class FakeAdapter:
    """Fake adapter for testing that yields mock records."""

    def __init__(self, config, records=None):
        self.config = config
        self._records = records or [
            {"text": "Software Engineer with Python experience", "category": "Software Engineer"},
            {"text": "Data Scientist with ML experience", "category": "Data Scientist"},
        ]

    def iter_records(self):
        for record in self._records:
            yield record

    def get_metadata(self):
        return {"source": "fake", "records": len(self._records)}


class TestSourceConfig:
    """Tests for SourceConfig metadata model."""

    def test_source_config_creation(self):
        """Test creating a SourceConfig with all fields."""
        config = SourceConfig(
            name="test-source",
            provider=ProviderType.HUGGINGFACE,
            dataset_id="test/dataset",
            revision="main",
            license="MIT",
            license_status=LicenseStatus.CLEAR,
            enabled=True,
            adapter="huggingface",
            schema_mapping={"text": "text", "category": "category"},
            estimated_size=100,
            notes="Test dataset",
            quality_status="high",
            version="1.0",
            dataset_url="https://huggingface.co/datasets/test",
            schema="test-schema",
            estimated_rows=100,
            access_method="streaming",
            quality="high",
            source_url="https://example.com",
            status=SourceStatus.UNVERIFIED,
        )
        assert config.name == "test-source"
        assert config.provider == ProviderType.HUGGINGFACE
        assert config.dataset_id == "test/dataset"
        assert config.license_status == LicenseStatus.CLEAR
        assert config.status == SourceStatus.UNVERIFIED

    def test_source_config_to_dict(self):
        """Test serialization to dictionary."""
        config = SourceConfig(
            name="test",
            provider=ProviderType.LOCAL,
            dataset_id="test",
            revision="v1",
            license="MIT",
            license_status=LicenseStatus.CLEAR,
            enabled=True,
            adapter="local",
            schema_mapping={"text": "text", "category": "category"},
        )
        data = config.to_dict()
        assert data["provider"] == "local"
        assert data["license_status"] == "CLEAR"
        assert data["status"] == "UNVERIFIED"

    def test_source_config_from_dict(self):
        """Test deserialization from dictionary."""
        data = {
            "name": "test",
            "provider": "local",
            "dataset_id": "test",
            "revision": "v1",
            "license": "MIT",
            "license_status": "CLEAR",
            "enabled": True,
            "adapter": "local",
            "schema_mapping": {"text": "text", "category": "category"},
            "estimated_size": 100,
            "notes": "Test",
            "quality_status": "high",
            "version": "1.0",
            "dataset_url": "https://example.com",
            "schema": "test",
            "estimated_rows": 100,
            "access_method": "local",
            "quality": "high",
            "source_url": "https://example.com",
            "status": "VERIFIED",
        }
        config = SourceConfig.from_dict(data)
        assert config.provider == ProviderType.LOCAL
        assert config.license_status == LicenseStatus.CLEAR
        assert config.status == SourceStatus.VERIFIED

    def test_source_status_enum(self):
        assert SourceStatus.UNVERIFIED.value == "UNVERIFIED"
        assert SourceStatus.VERIFIED.value == "VERIFIED"
        assert SourceStatus.DISABLED.value == "DISABLED"
        assert SourceStatus.BLOCKED.value == "BLOCKED"

    def test_license_status_enum(self):
        assert LicenseStatus.CLEAR.value == "CLEAR"
        assert LicenseStatus.UNCLEAR.value == "UNCLEAR"
        assert LicenseStatus.RESTRICTED.value == "RESTRICTED"
        assert LicenseStatus.UNKNOWN.value == "UNKNOWN"

    def test_provider_type_enum(self):
        assert ProviderType.HUGGINGFACE.value == "huggingface"
        assert ProviderType.KAGGLE.value == "kaggle"
        assert ProviderType.GITHUB.value == "github"
        assert ProviderType.LOCAL.value == "local"
        assert ProviderType.HTTP.value == "http"


class TestSourceRegistry:
    """Tests for the SourceRegistry class."""

    def setup_method(self):
        """Create a fresh registry for each test."""
        import tempfile
        self.temp_manifest = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        self.temp_manifest.close()
        self.registry = SourceRegistry(Path(self.temp_manifest.name))

    def teardown_method(self):
        """Clean up temp manifest."""
        import os
        try:
            os.unlink(self.temp_manifest.name)
        except Exception:
            pass

    def _make_config(self, name="test", dataset_id="test/data"):
        return SourceConfig(
            name=name,
            provider=ProviderType.LOCAL,
            dataset_id=dataset_id,
            revision="v1",
            license="MIT",
            license_status=LicenseStatus.CLEAR,
            enabled=True,
            adapter="local",
            schema_mapping={"text": "text", "category": "category"},
        )

    def test_registry_creation(self):
        """Test registry creation."""
        import tempfile
        from pathlib import Path
        temp_manifest = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        temp_manifest.close()
        try:
            registry = SourceRegistry(Path(temp_manifest.name))
            assert len(registry.list_all()) == 0
        finally:
            Path(temp_manifest.name).unlink()

    def test_register_source(self):
        """Test registering a source."""
        config = self._make_config("test-source")
        self.registry.register(config)
        assert "test-source" in [c.name for c in self.registry.list_all()]

    def test_duplicate_registration(self):
        """Test that duplicate registration warns but succeeds."""
        config = self._make_config("test")
        self.registry.register(config)
        self.registry.register(self._make_config("test", dataset_id="different"))
        assert "test" in [c.name for c in self.registry.list_all()]

    def test_get_source(self):
        """Test getting a source by name."""
        config = self._make_config("test-source")
        self.registry.register(config)
        source = self.registry.get("test-source")
        assert source is not None
        assert source.name == "test-source"

    def test_unregister(self):
        """Test unregistering a source."""
        config = self._make_config("to-remove")
        self.registry.register(config)
        assert self.registry.unregister("to-remove") is True
        assert self.registry.get("to-remove") is None
        assert self.registry.unregister("nonexistent") is False

    def test_list_enabled(self):
        """Test listing enabled sources."""
        self.registry.register(self._make_config("enabled"))
        self.registry.register(SourceConfig(
            name="disabled",
            provider=ProviderType.LOCAL,
            dataset_id="disabled",
            enabled=False,
        ))
        enabled = self.registry.list_enabled()
        names = [s.name for s in enabled]
        assert "enabled" in names
        assert "disabled" not in names

    def test_list_all(self):
        """Test listing all sources."""
        self.registry.register(self._make_config("a"))
        self.registry.register(self._make_config("b"))
        all_sources = self.registry.list_all()
        assert len(all_sources) == 2
        names = {s.name for s in all_sources}
        assert "a" in names
        assert "b" in names

    def test_enable_disable(self):
        """Test enabling and disabling sources."""
        self.registry.register(self._make_config("toggle"))
        assert self.registry.get("toggle").enabled is True
        assert self.registry.disable("toggle") is True
        assert self.registry.get("toggle").enabled is False
        assert self.registry.enable("toggle") is True
        assert self.registry.get("toggle").enabled is True

    def test_set_status(self):
        """Test setting source status."""
        self.registry.register(self._make_config("status-test"))
        assert self.registry.get_status("status-test") == SourceStatus.UNVERIFIED
        assert self.registry.set_status("status-test", SourceStatus.VERIFIED) is True
        assert self.registry.get_status("status-test") == SourceStatus.VERIFIED
        assert self.registry.set_status("nonexistent", SourceStatus.VERIFIED) is False

    def test_get_license_status(self):
        """Test getting license status for a source."""
        self.registry.register(SourceConfig(
            name="clear-license",
            provider=ProviderType.LOCAL,
            dataset_id="clear",
            license_status=LicenseStatus.CLEAR,
        ))
        self.registry.register(SourceConfig(
            name="restricted-license",
            provider=ProviderType.LOCAL,
            dataset_id="restricted",
            license_status=LicenseStatus.RESTRICTED,
        ))
        self.registry.register(SourceConfig(
            name="unclear-license",
            provider=ProviderType.LOCAL,
            dataset_id="unclear",
            license_status=LicenseStatus.UNKNOWN,
        ))

        assert self.registry.get_license_status("clear-license") == LicenseStatus.CLEAR
        assert self.registry.get_license_status("restricted-license") == LicenseStatus.RESTRICTED
        assert self.registry.get_license_status("unclear-license") == LicenseStatus.UNKNOWN
        assert self.registry.get_license_status("nonexistent") is None

    def test_is_license_clear(self):
        """Test license clearance check."""
        self.registry.register(SourceConfig(
            name="clear",
            provider=ProviderType.LOCAL,
            dataset_id="clear",
            license_status=LicenseStatus.CLEAR,
        ))
        self.registry.register(SourceConfig(
            name="restricted",
            provider=ProviderType.LOCAL,
            dataset_id="restricted",
            license_status=LicenseStatus.RESTRICTED,
        ))
        self.registry.register(SourceConfig(
            name="unclear",
            provider=ProviderType.LOCAL,
            dataset_id="unclear",
            license_status=LicenseStatus.UNKNOWN,
        ))

        assert self.registry.is_license_clear("clear") is True
        assert self.registry.is_license_clear("restricted") is False
        assert self.registry.is_license_clear("unclear") is False

    def test_validate_source(self):
        """Test source validation."""
        self.registry.register(self._make_config("valid"))
        self.registry.register(SourceConfig(
            name="invalid",
            provider=ProviderType.LOCAL,
            dataset_id="invalid",
            license_status=LicenseStatus.RESTRICTED,
            status=SourceStatus.BLOCKED,
        ))

        valid, errors = self.registry.validate_source("valid")
        assert valid is True
        assert len(errors) == 0

        valid, errors = self.registry.validate_source("invalid")
        assert valid is False
        assert "License is restricted" in errors
        assert "Source is blocked" in errors

        valid, errors = self.registry.validate_source("nonexistent")
        assert valid is False
        assert "not found" in errors[0]

    def test_get_source_metadata(self):
        """Test getting source metadata for provenance."""
        self.registry.register(self._make_config("meta-test", dataset_id="test/data"))
        meta = self.registry.get_source_metadata("meta-test")
        assert meta is not None
        assert meta["name"] == "meta-test"
        assert meta["provider"] == "local"
        assert meta["dataset_id"] == "test/data"
        assert meta["status"] == "UNVERIFIED"
        assert meta["license_status"] == "CLEAR"


class TestLocalFileAdapter:
    """Tests for the LocalFileAdapter."""

    def test_local_adapter_creation(self):
        """Test creating a local file adapter."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("text,category\n")
            f.write('"Software Engineer with Python","Software Engineer - Backend"\n')
            f.write('"Data Scientist with ML","Data Scientist"\n')
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "name": "test-csv",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            assert adapter.name == "test-csv"
            assert adapter.enabled is True
        finally:
            Path(temp_path).unlink()

    def test_csv_iteration(self):
        """Test iterating over CSV records."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("text,category\n")
            f.write('"Software Engineer with Python","Software Engineer - Backend"\n')
            f.write('"Data Scientist with ML","Data Scientist"\n')
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "name": "test-csv",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            records = list(adapter.iter_records())
            assert len(records) == 2
            assert records[0]["category"] == "Software Engineer - Backend"
            assert records[1]["category"] == "Data Scientist"
            assert records[0]["document_id"].startswith("test-csv_0")
            assert records[1]["document_id"].startswith("test-csv_1")
        finally:
            Path(temp_path).unlink()

    def test_jsonl_iteration(self):
        """Test iterating over JSONL records."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            f.write('{"text": "Engineer", "category": "Software Engineer - Backend"}\n')
            f.write('{"text": "Scientist", "category": "Data Scientist"}\n')
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "name": "test-jsonl",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            records = list(adapter.iter_records())
            assert len(records) == 2
            assert records[0]["category"] == "Software Engineer - Backend"
        finally:
            Path(temp_path).unlink()

    def test_json_array(self):
        """Test iterating over JSON array."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            import json
            json.dump([
                {"text": "Engineer", "category": "Software Engineer - Backend"},
                {"text": "Scientist", "category": "Data Scientist"},
            ], f)
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "name": "test-json",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            records = list(adapter.iter_records())
            assert len(records) == 2
        finally:
            Path(temp_path).unlink()

    def test_unsupported_format(self):
        """Test unsupported file format."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("text")
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "name": "test-txt",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            records = list(adapter.iter_records())
            assert len(records) == 0
        finally:
            Path(temp_path).unlink()


class TestSourceRegistryIntegration:
    """Integration tests for SourceRegistry with real adapters."""

    def test_registry_with_local_adapter(self):
        """Test registry with local file adapter."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("text,category\n")
            f.write('"Python Developer","Software Engineer - Backend"\n')
            f.write('"ML Engineer","AI/ML Engineer"\n')
            temp_path = f.name

        try:
            registry = SourceRegistry()
            registry.register(SourceConfig(
                name="local-test",
                provider=ProviderType.LOCAL,
                dataset_id=temp_path,
                adapter="local",
                schema_mapping={"text": "text", "category": "category"},
            ))

            adapter = LocalFileAdapter({
                "format": "csv",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })

            records = list(adapter.iter_records())
            assert len(records) == 2
            assert records[0]["category"] == "Software Engineer - Backend"
            assert records[1]["category"] == "AI/ML Engineer"
        finally:
            Path(temp_path).unlink()

    def test_registry_license_check(self):
        """Test license status checking."""
        registry = SourceRegistry()
        registry.register(SourceConfig(
            name="clear",
            provider=ProviderType.LOCAL,
            dataset_id="clear",
            license_status=LicenseStatus.CLEAR,
        ))
        registry.register(SourceConfig(
            name="restricted",
            provider=ProviderType.LOCAL,
            dataset_id="restricted",
            license_status=LicenseStatus.RESTRICTED,
        ))

        assert registry.is_license_clear("clear") is True
        assert registry.is_license_clear("restricted") is False
        assert registry.is_license_clear("nonexistent") is False

    def test_duplicate_registration_prevention(self):
        """Test that duplicate registration is handled."""
        registry = SourceRegistry()
        config = SourceConfig(
            name="dup-test",
            provider=ProviderType.LOCAL,
            dataset_id="data1",
        )
        registry.register(config)
        config2 = SourceConfig(
            name="dup-test",
            provider=ProviderType.LOCAL,
            dataset_id="data2",
        )
        registry.register(config2)
        assert "dup-test" in [c.name for c in registry.list_all()]


class TestSourceAdapterProtocol:
    """Test the SourceAdapter protocol/interface."""

    def test_adapter_interface(self):
        """Test that SourceAdapter defines the required interface."""
        from data.sources.base import SourceAdapter
        import inspect

        assert hasattr(SourceAdapter, 'iter_records')
        assert hasattr(SourceAdapter, 'get_metadata')
        # SourceAdapter inherits from ABC and has abstract methods
        assert inspect.isabstract(SourceAdapter)
        assert 'iter_records' in SourceAdapter.__abstractmethods__
        assert 'get_metadata' in SourceAdapter.__abstractmethods__

    def test_lazy_iteration(self):
        """Test that iter_records is lazy and doesn't load all records at once."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("text,category\n")
            for i in range(1000):
                f.write(f'Record {i},Category\n')
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "format": "csv",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })

            iterator = adapter.iter_records()

            assert hasattr(iterator, '__iter__')
            assert hasattr(iterator, '__next__')

            count = 0
            for _ in adapter.iter_records():
                count += 1
                if count >= 5:
                    break
            assert count == 5
        finally:
            Path(temp_path).unlink()


class TestNoNetworkAccess:
    """Verify no network access occurs during tests."""

    def test_no_network_in_registry(self):
        """Registry operations should not require network."""
        registry = SourceRegistry()
        config = SourceConfig(
            name="offline",
            provider=ProviderType.LOCAL,
            dataset_id="offline",
        )
        registry.register(config)
        source = registry.get("offline")
        assert source is not None
        assert source.dataset_id == "offline"

    def test_local_adapter_no_network(self):
        """Local adapter should work without network."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("text,category\n")
            f.write("Test,Category\n")
            temp_path = f.name

        try:
            adapter = LocalFileAdapter({
                "format": "csv",
                "file_path": temp_path,
                "text_column": "text",
                "label_column": "category",
            })
            records = list(adapter.iter_records())
            assert len(records) >= 1
        finally:
            Path(temp_path).unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])