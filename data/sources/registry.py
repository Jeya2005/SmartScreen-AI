# data/sources/registry.py
"""
Source Registry for SmartScreen AI.

Manages configuration and registration of data sources for the
streaming tech-resume pipeline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class SourceStatus(str, Enum):
    """Status of a data source in the registry."""
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    DISABLED = "DISABLED"
    BLOCKED = "BLOCKED"


class LicenseStatus(str, Enum):
    """License status for a data source."""
    CLEAR = "CLEAR"
    UNCLEAR = "UNCLEAR"
    RESTRICTED = "RESTRICTED"
    UNKNOWN = "UNKNOWN"


class ProviderType(str, Enum):
    """Data provider type."""
    HUGGINGFACE = "huggingface"
    KAGGLE = "kaggle"
    GITHUB = "github"
    LOCAL = "local"
    HTTP = "http"
    MANUAL = "manual"


@dataclass
class SourceConfig:
    """Configuration for a data source."""
    name: str
    provider: ProviderType
    dataset_id: str
    revision: str = "main"
    license: str = ""
    license_status: LicenseStatus = LicenseStatus.UNKNOWN
    enabled: bool = True
    adapter: str = ""  # adapter class name
    schema_mapping: dict = field(default_factory=dict)
    estimated_size: int = 0
    notes: str = ""
    quality_status: str = "unknown"
    file_path: str = ""

    # Additional metadata fields
    version: str = "1.0"
    dataset_url: str = ""
    schema: str = ""
    estimated_rows: int = 0
    access_method: str = "auto"
    quality: str = "unknown"
    source_url: str = ""
    access_method: str = "auto"
    estimated_rows: int = 0
    notes: str = ""
    quality: str = "unknown"
    status: SourceStatus = SourceStatus.UNVERIFIED

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data["provider"] = self.provider.value
        data["license_status"] = self.license_status.value
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> SourceConfig:
        """Create from dictionary."""
        data = data.copy()
        data["provider"] = ProviderType(data["provider"])
        data["license_status"] = LicenseStatus(data["license_status"])
        if "status" in data:
            data["status"] = SourceStatus(data["status"])
        return cls(**data)


class SourceRegistry:
    """Registry for managing data source configurations."""

    def __init__(self, manifest_path: Optional[Path] = None):
        self._sources: dict[str, SourceConfig] = {}
        self.manifest_path = manifest_path or Path("data/sources/manifest.json")
        self._load_manifest()

    def _load_manifest(self) -> None:
        """Load source manifest from disk."""
        if self.manifest_path.exists():
            try:
                with open(self.manifest_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data.get("sources", []):
                    config = SourceConfig.from_dict(item)
                    self._sources[config.name] = config
                logger.info(f"Loaded {len(self._sources)} sources from manifest")
            except Exception as e:
                logger.warning(f"Failed to load manifest: {e}")

    def save_manifest(self) -> None:
        """Save source manifest to disk."""
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "sources": [config.to_dict() for config in self._sources.values()],
            "version": "1.0",
        }
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved {len(self._sources)} sources to manifest")

    def register(self, config: SourceConfig) -> None:
        """Register a new source configuration."""
        if config.name in self._sources:
            logger.warning(f"Overwriting existing source: {config.name}")
        self._sources[config.name] = config
        self.save_manifest()

    def unregister(self, name: str) -> bool:
        """Unregister a source by name."""
        if name in self._sources:
            del self._sources[name]
            self.save_manifest()
            return True
        return False

    def get(self, name: str) -> Optional[SourceConfig]:
        """Get a source configuration by name."""
        return self._sources.get(name)

    def list_enabled(self) -> list[SourceConfig]:
        """List all enabled sources."""
        return [c for c in self._sources.values() if c.enabled]

    def list_all(self) -> list[SourceConfig]:
        """List all sources."""
        return list(self._sources.values())

    def enable(self, name: str) -> bool:
        """Enable a source."""
        if name in self._sources:
            self._sources[name].enabled = True
            self.save_manifest()
            return True
        return False

    def disable(self, name: str) -> bool:
        """Disable a source."""
        if name in self._sources:
            self._sources[name].enabled = False
            self.save_manifest()
            return True
        return False

    def set_status(self, name: str, status: SourceStatus) -> bool:
        """Set source status."""
        if name in self._sources:
            self._sources[name].status = status
            self.save_manifest()
            return True
        return False

    def get_status(self, name: str) -> Optional[SourceStatus]:
        """Get source status."""
        if name in self._sources:
            return self._sources[name].status
        return None

    def get_license_status(self, name: str) -> Optional[LicenseStatus]:
        """Get license status for a source."""
        if name in self._sources:
            return self._sources[name].license_status
        return None

    def is_license_clear(self, name: str) -> bool:
        """Check if source license is clear for use."""
        if name in self._sources:
            source = self._sources[name]
            # Check explicit license status first
            if source.license_status == LicenseStatus.CLEAR:
                return True
            if source.license_status == LicenseStatus.RESTRICTED:
                return False
            # Fallback to heuristic check
            from data.sources.base import LicenseGate
            gate = LicenseGate()
            return gate.is_clear(name, source.license)
        return False

    def validate_source(self, name: str) -> tuple[bool, list[str]]:
        """Validate source configuration."""
        errors = []
        if name not in self._sources:
            errors.append(f"Source '{name}' not found")
            return False, errors

        source = self._sources[name]
        if not source.name:
            errors.append("Source name is empty")
        if not source.provider:
            errors.append("Provider not specified")
        if not source.dataset_id:
            errors.append("Dataset ID not specified")
        if not source.name:
            errors.append("Source name is empty")
        if source.license_status == LicenseStatus.RESTRICTED:
            errors.append("License is restricted")
        if source.status == SourceStatus.BLOCKED:
            errors.append("Source is blocked")

        return len(errors) == 0, errors

    def get_source_metadata(self, name: str) -> Optional[dict]:
        """Get source metadata for provenance."""
        if name not in self._sources:
            return None
        source = self._sources[name]
        return {
            "name": source.name,
            "provider": source.provider.value,
            "dataset_id": source.dataset_id,
            "revision": source.revision,
            "license": source.license,
            "license_status": source.license_status.value,
            "enabled": source.enabled,
            "status": source.status.value,
            "version": source.version,
            "dataset_url": source.dataset_url,
            "schema": source.schema,
            "estimated_rows": source.estimated_rows,
            "access_method": source.access_method,
            "quality": source.quality,
            "source_url": source.source_url,
            "access_method": source.access_method,
            "estimated_rows": source.estimated_rows,
            "notes": source.notes,
            "quality": source.quality,
            "status": source.status.value,
        }


# Default registry instance
_default_registry: Optional[SourceRegistry] = None


def get_registry(manifest_path: Optional[Path] = None) -> SourceRegistry:
    """Get or create the default source registry."""
    global _default_registry
    if _default_registry is None:
        _default_registry = SourceRegistry(manifest_path)
    return _default_registry