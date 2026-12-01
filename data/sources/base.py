# data/sources/base.py
"""
Base classes for the SmartScreen AI streaming data pipeline.

Defines the core interfaces and data structures for the streaming
tech-resume pipeline.
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Optional, Iterator
from pathlib import Path
from enum import Enum
import hashlib
import logging

logger = logging.getLogger(__name__)


class FilterDecision(str, Enum):
    """Decision from the tech filter stage."""
    KEEP = "KEEP"
    EXCLUDE = "EXCLUDE"
    REVIEW = "REVIEW"


class RejectReason(str, Enum):
    """Reason for rejecting a record."""
    EMPTY_TEXT = "EMPTY_TEXT"
    NOT_RESUME = "NOT_RESUME"
    JOB_POSTING = "JOB_POSTING"
    NON_TECH_ROLE = "NON_TECH_ROLE"
    NO_VALID_LABEL = "NO_VALID_LABEL"
    DUPLICATE = "DUPLICATE"
    LICENSE_BLOCKED = "LICENSE_BLOCKED"
    MALFORMED = "MALFORMED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class LicenseStatus(str, Enum):
    """License status for a data source."""
    CLEAR = "CLEAR"
    UNCLEAR = "UNCLEAR"
    RESTRICTED = "RESTRICTED"
    UNKNOWN = "UNKNOWN"


class SourceStatus(str, Enum):
    """Status of a data source in the registry."""
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    DISABLED = "DISABLED"
    BLOCKED = "BLOCKED"


@dataclass
class ResumeRecord:
    """
    Normalized resume record for the SmartScreen pipeline.
    
    This is the canonical internal representation used throughout
    the streaming pipeline.
    """
    text: str
    category: str
    source: str
    original_category: str
    document_id: str
    dataset_version: str = "1.0"
    
    # Optional fields
    title: Optional[str] = None
    skills: Optional[list[str]] = None
    education: Optional[list[dict]] = None
    experience: Optional[list[dict]] = None
    source_url: Optional[str] = None
    license: Optional[str] = None
    is_synthetic: bool = False
    label_method: Optional[str] = None
    raw_metadata: dict = field(default_factory=dict)
    
    # Provenance fields
    source: str = ""  # source name
    original_category: str = ""  # original label before mapping
    category: str = ""  # mapped taxonomy category
    document_id: str = ""  # unique document identifier
    dataset_version: str = "1.0"
    
    # Processing metadata
    filter_decision: Optional[str] = None
    reject_reason: Optional[str] = None
    dedup_hash: Optional[str] = None
    normalized_hash: Optional[str] = None
    template_group: Optional[str] = None
    processed_at: Optional[str] = None
    
    def __post_init__(self):
        """Initialize derived fields."""
        if not self.document_id and self.text:
            self.document_id = hashlib.sha256(self.text.encode()).hexdigest()[:16]
        if not self.processed_at:
            self.processed_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return asdict(self)
    
    def compute_hashes(self) -> tuple[str, str]:
        """Compute exact and normalized hashes for deduplication."""
        # Exact hash
        exact = hashlib.sha256(self.text.encode("utf-8")).hexdigest()
        
        # Normalized hash (lowercase, strip whitespace, remove extra spaces)
        normalized_text = " ".join(self.text.lower().split())
        normalized = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
        
        return exact, normalized
    
    @classmethod
    def from_dict(cls, data: dict) -> "ResumeRecord":
        """Create a ResumeRecord from a dictionary."""
        # Handle both old and new field names
        data = data.copy()
        # Ensure required fields have defaults
        defaults = {
            "text": "",
            "category": "",
            "source": "",
            "original_category": "",
            "document_id": "",
            "dataset_version": "1.0",
        }
        for key, default in defaults.items():
            if key not in data:
                data[key] = default
        return cls(**data)


class SourceAdapter(ABC):
    """
    Abstract base class for data source adapters.
    
    All source adapters must implement the iter_records method
    to provide a streaming interface for resume records.
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.name = config.get("name", self.__class__.__name__)
        self.enabled = config.get("enabled", True)
    
    @abstractmethod
    def iter_records(self) -> Iterator[dict]:
        """
        Iterate over raw records from the source.
        
        Yields:
            Raw record dictionaries with at minimum:
            - text: resume text content
            - category: original category/label
            - source: source identifier
            - any other source-specific fields
        """
        pass
    
    @abstractmethod
    def get_metadata(self) -> dict:
        """Return metadata about this source."""
        pass
    
    def validate_config(self) -> bool:
        """Validate the adapter configuration."""
        return True
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class LicenseGate:
    """License gate for filtering sources by license status."""
    
    def __init__(self):
        self._status_cache: dict[str, str] = {}
    
    def check(self, source_name: str, license: str) -> str:
        """Check license status for a source."""
        # Simple heuristic-based license classification
        license_lower = license.lower().strip()
        
        if not license or license.upper() == "UNKNOWN":
            return "UNKNOWN"
        
        # Clear licenses
        clear_licenses = {
            "cc0", "public domain", "mit", "apache-2.0", "apache 2.0",
            "bsd-3-clause", "bsd-2-clause", "bsd", "isc"
        }
        
        # Restricted licenses
        restricted_licenses = {
            "gpl", "agpl", "lgpl", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"
        }
        
        license_lower = license.lower()
        for clear in clear_licenses:
            if clear in license_lower:
                return "CLEAR"
        for restricted in restricted_licenses:
            if restricted in license_lower:
                return "RESTRICTED"
        
        return "UNCLEAR"
    
    def is_clear(self, source_name: str, license: str) -> bool:
        """Check if license is clear for use."""
        status = self.check(source_name, license)
        return status == "CLEAR"


class Deduplicator:
    """
    Scalable deduplication for resume records.
    
    Supports exact and normalized deduplication with optional
    near-duplicate and template detection.
    """
    
    def __init__(self, cache_path: Optional[str] = None):
        self._exact_hashes: set[str] = set()
        self._normalized_hashes: set[str] = set()
        self._template_signatures: dict[str, list[str]] = {}  # signature -> list of doc_ids
        self._cache_path = Path(cache_path) if cache_path else None
        self._stats = {
            "total_processed": 0,
            "exact_duplicates": 0,
            "normalized_duplicates": 0,
            "near_duplicates": 0,
            "template_duplicates": 0,
        }
        
        if self._cache_path and self._cache_path.exists():
            self._load_cache()
    
    def _load_cache(self) -> None:
        """Load deduplication cache from disk."""
        if not self._cache_path:
            return
        try:
            with open(self._cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._exact_hashes = set(data.get("exact_hashes", []))
            self._normalized_hashes = set(data.get("normalized_hashes", []))
            self._template_signatures = data.get("template_signatures", {})
            logger.info(f"Loaded deduplication cache: {len(self._exact_hashes)} exact, {len(self._normalized_hashes)} normalized")
        except Exception as e:
            logger.warning(f"Failed to load deduplication cache: {e}")
    
    def save_cache(self) -> None:
        """Save deduplication cache to disk."""
        if not self._cache_path:
            return
        try:
            data = {
                "exact_hashes": list(self._exact_hashes),
                "normalized_hashes": list(self._normalized_hashes),
                "template_signatures": self._template_signatures,
            }
            with open(self._cache_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            logger.debug("Saved deduplication cache")
        except Exception as e:
            logger.warning(f"Failed to save deduplication cache: {e}")
    
    def check_exact(self, text: str) -> tuple[bool, str]:
        """Check for exact duplicate."""
        exact_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        is_dup = exact_hash in self._exact_hashes
        return is_dup, exact_hash
    
    def check_normalized(self, text: str) -> tuple[bool, str]:
        """Check for normalized duplicate (case/whitespace insensitive)."""
        normalized_text = " ".join(text.lower().split())
        normalized_hash = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
        is_dup = normalized_hash in self._normalized_hashes
        return is_dup, normalized_hash
    
    def check_template(self, text: str) -> tuple[bool, str, str]:
        """
        Check for template duplicate.
        
        Returns:
            (is_template_dup, template_signature, template_group_id)
        """
        # Extract template signature (first 200 chars of normalized text)
        normalized = " ".join(text.lower().split())
        signature = normalized[:200]
        signature_hash = hashlib.sha256(signature.encode()).hexdigest()[:16]
        
        if signature_hash in self._template_signatures:
            return True, signature, self._template_signatures[signature_hash][0]
        
        return False, signature, signature_hash
    
    def register(self, text: str, doc_id: str, exact_hash: str, normalized_hash: str, template_signature: str, template_group: str) -> None:
        """Register a record's hashes and template info."""
        self._exact_hashes.add(exact_hash)
        self._normalized_hashes.add(normalized_hash)
        
        if template_signature not in self._template_signatures:
            self._template_signatures[template_signature] = []
        if doc_id not in self._template_signatures[template_signature]:
            self._template_signatures[template_signature].append(doc_id)
    
    def is_duplicate(self, record) -> tuple[bool, str]:
        """
        Check if a record is a duplicate.
        
        Returns:
            (is_duplicate, reason)
        """
        exact_dup, exact_hash = self.check_exact(record.text)
        if exact_dup:
            self._stats["exact_duplicates"] += 1
            return True, "exact"
        
        norm_dup, norm_hash = self.check_normalized(record.text)
        if norm_dup:
            self._stats["normalized_duplicates"] += 1
            return True, "normalized"
        
        template_dup, signature, template_group = self.check_template(record.text)
        if template_dup:
            self._stats["template_duplicates"] += 1
            return True, f"template:{template_group}"
        
        return False, ""
    
    def register_record(self, record) -> None:
        """Register a record's hashes."""
        exact_hash, normalized_hash = record.compute_hashes()
        
        # Template signature
        normalized = " ".join(record.text.lower().split())
        signature = normalized[:200]
        
        self.register(
            record.text,
            record.document_id,
            exact_hash,
            normalized_hash,
            signature,
            record.template_group or "unknown"
        )
        
        self._stats["total_processed"] += 1
    
    def get_stats(self) -> dict:
        """Get deduplication statistics."""
        return self._stats.copy()


class StreamingStats:
    """Statistics tracker for streaming operations."""
    
    def __init__(self):
        self.counts = {
            "total_streamed": 0,
            "total_accepted": 0,
            "total_rejected": 0,
            "total_review": 0,
            "technical": 0,
            "non_technical": 0,
            "job_postings": 0,
            "duplicates": 0,
            "by_class": {},
            "by_source": {},
        }
    
    def increment(self, key: str, count: int = 1) -> None:
        if key in self.counts:
            self.counts[key] += count
    
    def increment_class(self, category: str, count: int = 1) -> None:
        if category not in self.counts["by_class"]:
            self.counts["by_class"][category] = 0
        self.counts["by_class"][category] += count
    
    def increment_source(self, source: str, count: int = 1) -> None:
        if source not in self.counts["by_source"]:
            self.counts["by_source"][source] = 0
        self.counts["by_source"][source] += count
    
    def get_report(self) -> dict:
        return self.counts.copy()


class PipelineConfig:
    """Configuration for the streaming pipeline."""
    
    def __init__(
        self,
        sources: Optional[list[str]] = None,
        classes: Optional[list[str]] = None,
        max_records: Optional[int] = None,
        enable_cache: bool = True,
        cache_dir: str = "data/cache",
        dedup_enabled: bool = True,
        license_gate: bool = True,
        shuffle: bool = False,
        seed: int = 42,
    ):
        self.sources = sources or []
        self.classes = classes or []
        self.max_records = max_records
        self.enable_cache = enable_cache
        self.cache_dir = cache_dir
        self.dedup_enabled = dedup_enabled
        self.license_gate = license_gate
        self.shuffle = shuffle
        self.seed = seed


# Utility functions
def compute_text_hash(text: str) -> str:
    """Compute SHA256 hash of text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_text(text: str) -> str:
    """Normalize text for comparison (lowercase, collapse whitespace)."""
    return " ".join(text.lower().split())


def is_valid_resume_text(text: str, min_length: int = 100) -> bool:
    """Check if text appears to be a valid resume."""
    if not text or len(text.strip()) < min_length:
        return False
    # Basic heuristic: should contain some resume-like keywords
    text_lower = text.lower()
    resume_keywords = [
        "experience", "education", "skills", "project", "work",
        "university", "college", "degree", "developer", "engineer",
        "analyst", "manager", "project", "team", "lead"
    ]
    return any(kw in text_lower for kw in resume_keywords)


def clean_resume_text(text: str) -> str:
    """Clean resume text for processing."""
    if not text:
        return ""
    # Remove excessive whitespace
    text = " ".join(text.split())
    # Remove common artifacts
    text = text.replace("\r", " ")
    text = text.replace("\t", " ")
    return text.strip()


def is_tech_role(category: str, taxonomy_map: dict) -> bool:
    """Check if a category maps to a tech role."""
    if not category:
        return False
    return category.strip() in taxonomy_map


# Import datetime for base.py
from datetime import datetime