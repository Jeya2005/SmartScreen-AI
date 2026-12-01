# data/sources/manual.py
"""
Manual file adapter for the SmartScreen AI pipeline.

Provides access to manually curated resume/CV files with enhanced
provenance tracking for manual acquisition workflows.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Optional

from data.sources.base import ResumeRecord, SourceAdapter

logger = logging.getLogger(__name__)


@dataclass
class ManualSourceConfig:
    """Configuration for manual file source."""
    file_path: str
    text_column: str = "text"
    label_column: str = "category"
    original_category_column: Optional[str] = "original_category"
    source_column: Optional[str] = None
    document_id_column: Optional[str] = None
    dataset_version_column: Optional[str] = None
    title_column: Optional[str] = None
    skills_column: Optional[str] = None
    education_column: Optional[str] = None
    experience_column: Optional[str] = None
    source_url_column: Optional[str] = None
    license_column: Optional[str] = None
    is_synthetic_column: Optional[str] = None
    label_method_column: Optional[str] = None
    encoding: str = "utf-8"
    delimiter: str = ","
    skip_rows: int = 0
    chunk_size: int = 1000


class ManualFileAdapter(SourceAdapter):
    """
    Manual file adapter for CSV/JSON/JSONL files.

    Extends the local file adapter with enhanced provenance tracking
    for manually acquired resume/CV records.
    """

    def __init__(self, config: dict):
        self.config = config
        self.name = config.get("name", "manual")
        self.enabled = config.get("enabled", True)

        # Parse manual file config
        self.local_config = ManualSourceConfig(
            file_path=config.get("file_path", ""),
            text_column=config.get("text_column", "text"),
            label_column=config.get("label_column", "category"),
            original_category_column=config.get("original_category_column", "original_category"),
            source_column=config.get("source_column"),
            document_id_column=config.get("document_id_column"),
            dataset_version_column=config.get("dataset_version_column"),
            title_column=config.get("title_column"),
            skills_column=config.get("skills_column"),
            education_column=config.get("education_column"),
            experience_column=config.get("experience_column"),
            source_url_column=config.get("source_url_column"),
            license_column=config.get("license_column"),
            is_synthetic_column=config.get("is_synthetic_column"),
            label_method_column=config.get("label_method_column"),
            encoding=config.get("encoding", "utf-8"),
            delimiter=config.get("delimiter", ","),
            skip_rows=config.get("skip_rows", 0),
            chunk_size=config.get("chunk_size", 1000),
        )

        self._schema = config.get("schema_mapping", {})
        self._file_path = Path(config.get("file_path", ""))

    def iter_records(self) -> Iterator[dict]:
        """
        Iterate over records from the manual file.

        Yields raw record dictionaries with enhanced provenance fields.
        """
        if not self.enabled:
            logger.warning(f"Source {self.name} is disabled")
            return

        if not self._validate_config():
            return

        if not self._file_path.exists():
            logger.error(f"Source {self.name}: File not found: {self._file_path}")
            return

        try:
            suffix = self._file_path.suffix.lower()

            if suffix == ".csv":
                yield from self._iter_csv()
            elif suffix in (".json", ".jsonl"):
                yield from self._iter_json()
            else:
                logger.error(f"Unsupported file format: {suffix}")
                return

        except Exception as e:
            logger.error(f"Failed to load manual file {self._file_path}: {e}")
            raise

    def _validate_config(self) -> bool:
        """Validate the adapter configuration."""
        if not self._file_path:
            logger.error(f"Source {self.name}: No file_path specified")
            return False
        if not self._file_path.exists():
            logger.error(f"Source {self.name}: File not found: {self._file_path}")
            return False
        return True

    def _iter_csv(self) -> Iterator[dict]:
        """Iterate over CSV records."""
        import csv
        with open(self._file_path, "r", encoding=self.config.get("encoding", "utf-8")) as f:
            # Skip rows if configured
            for _ in range(self.config.get("skip_rows", 0)):
                next(f, None)

            reader = csv.DictReader(f, delimiter=self.config.get("delimiter", ","))
            for idx, row in enumerate(reader):
                yield self._transform_record(row, idx)

    def _iter_json(self) -> Iterator[dict]:
        """Iterate over JSON/JSONL records."""
        import json
        with open(self._file_path, "r", encoding=self.config.get("encoding", "utf-8")) as f:
            suffix = self._file_path.suffix.lower()
            if suffix == ".jsonl":
                for idx, line in enumerate(f):
                    if line.strip():
                        try:
                            record = json.loads(line)
                            yield self._transform_record(record, idx)
                        except json.JSONDecodeError as e:
                            logger.warning(f"Failed to parse JSONL line {idx}: {e}")
            else:
                # JSON array
                try:
                    data = json.load(f)
                    if isinstance(data, list):
                        for idx, record in enumerate(data):
                            yield self._transform_record(record, idx)
                    elif isinstance(data, dict):
                        # Single object
                        yield self._transform_record(data, 0)
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON: {e}")

    def _parse_array_string(self, value: str) -> str:
        """Parse an array string like \"['item1', 'item2']\" and return the first element."""
        if not value or not isinstance(value, str):
            return ""
        value = value.strip()
        # Check if it's an array string representation
        if value.startswith('[') and value.endswith(']'):
            try:
                # Try to parse as JSON array
                parsed = json.loads(value.replace("'", '"'))
                if isinstance(parsed, list) and len(parsed) > 0:
                    # Return the first non-empty element
                    for item in parsed:
                        if item and isinstance(item, str) and item.strip():
                            return item.strip()
                return ""
            except (json.JSONDecodeError, TypeError):
                # Fallback: simple string parsing
                content = value[1:-1]  # Remove brackets
                # Split by comma and clean up
                items = [item.strip().strip("'\"") for item in content.split(',') if item.strip()]
                if items:
                    return items[0]
                return ""
        return value.strip()

    def _transform_record(self, record: dict, idx: int) -> dict:
        """Transform a raw record into a standardized format with enhanced provenance."""
        import hashlib

        # Extract text
        text = record.get(self.config.get("text_column", "text"), "")
        if not text or not isinstance(text, str):
            text = ""

        # Extract category/label
        label = record.get(self.config.get("label_column", "category"), "")
        if not label or not isinstance(label, str):
            label = ""

        # Parse array strings in label (e.g., "['item1', 'item2']" -> first element)
        label = self._parse_array_string(label)

        if not label:
            label = ""

        # Original category (preserve before any mapping)
        original_category = record.get(self.config.get("original_category_column", "original_category"), "")
        if not original_category or not isinstance(original_category, str):
            original_category = label
        original_category = self._parse_array_string(original_category)
        if not original_category:
            original_category = label

        # Document ID
        document_id = ""
        if self.config.get("document_id_column") and self.config.get("document_id_column") in record:
            document_id = str(record.get(self.config.get("document_id_column"), "")).strip()
        if not document_id and text:
            document_id = hashlib.sha256(text.encode()).hexdigest()[:16]

        # Dataset version
        dataset_version = "1.0"
        if self.config.get("dataset_version_column") and self.config.get("dataset_version_column") in record:
            dataset_version = str(record.get(self.config.get("dataset_version_column"), "")).strip()
        if not dataset_version:
            dataset_version = "1.0"

        # Title
        title = ""
        if self.config.get("title_column") and self.config.get("title_column") in record:
            title = str(record.get(self.config.get("title_column"), "")).strip()

        # Skills
        skills = []
        if self.config.get("skills_column") and self.config.get("skills_column") in record:
            skills_val = record.get(self.config.get("skills_column"), "")
            if skills_val:
                if isinstance(skills_val, str):
                    # Try to parse as JSON array or comma-separated
                    try:
                        parsed = json.loads(skills_val.replace("'", '"'))
                        if isinstance(parsed, list):
                            skills = [str(s).strip() for s in parsed if s]
                        else:
                            skills = [s.strip() for s in skills_val.split(',') if s.strip()]
                    except (json.JSONDecodeError, TypeError):
                        skills = [s.strip() for s in skills_val.split(',') if s.strip()]

        # Education
        education = []
        if self.config.get("education_column") and self.config.get("education_column") in record:
            edu_val = record.get(self.config.get("education_column"), "")
            if edu_val:
                try:
                    parsed = json.loads(edu_val.replace("'", '"'))
                    if isinstance(parsed, list):
                        education = [str(e).strip() for e in parsed if e]
                    else:
                        education = [e.strip() for e in str(edu_val).split(',') if e.strip()]
                except (json.JSONDecodeError, TypeError):
                    education = [e.strip() for e in str(edu_val).split(',') if e.strip()]

        # Experience
        experience = []
        if self.config.get("experience_column") and self.config.get("experience_column") in record:
            exp_val = record.get(self.config.get("experience_column"), "")
            if exp_val:
                try:
                    parsed = json.loads(exp_val.replace("'", '"'))
                    if isinstance(parsed, list):
                        experience = [str(e).strip() for e in parsed if e]
                    else:
                        experience = [e.strip() for e in str(exp_val).split(',') if e.strip()]
                except (json.JSONDecodeError, TypeError):
                    experience = [e.strip() for e in str(exp_val).split(',') if e.strip()]

        # Source URL
        source_url = ""
        if self.config.get("source_url_column") and self.config.get("source_url_column") in record:
            source_url = str(record.get(self.config.get("source_url_column"), "")).strip()

        # License
        license_val = ""
        if self.config.get("license_column") and self.config.get("license_column") in record:
            license_val = str(record.get(self.config.get("license_column"), "")).strip()

        # Is synthetic
        is_synthetic = False
        if self.config.get("is_synthetic_column") and self.config.get("is_synthetic_column") in record:
            syn_val = str(record.get(self.config.get("is_synthetic_column"), "")).strip().lower()
            is_synthetic = syn_val in ("true", "1", "yes", "y")

        # Label method
        label_method = ""
        if self.config.get("label_method_column") and self.config.get("label_method_column") in record:
            label_method = str(record.get(self.config.get("label_method_column"), "")).strip()

        # Source URL
        source_url = ""
        if self.config.get("source_url_column") and self.config.get("source_url_column") in record:
            source_url = str(record.get(self.config.get("source_url_column"), "")).strip()

        # License
        license_val = ""
        if self.config.get("license_column") and self.config.get("license_column") in record:
            license_val = str(record.get(self.config.get("license_column"), "")).strip()

        # Source identifier
        source_col = self.config.get("source_column")
        source_id = record.get(source_col, "") if source_col else self.config.get("name", "manual")

        # Build standardized record with enhanced provenance
        record_data = {
            "text": str(text).strip(),
            "category": str(label).strip(),
            "source": self.config.get("name", "manual"),
            "original_category": str(original_category).strip(),
            "document_id": document_id,
            "dataset_version": dataset_version,
            "title": title if title else "",
            "skills": skills,
            "education": education,
            "experience": experience,
            "source_url": source_url,
            "license": license_val,
            "is_synthetic": is_synthetic,
            "label_method": label_method,
            "raw_metadata": {
                "source_file": self.config.get("file_path", ""),
                "original_index": idx,
                "acquisition_method": "manual",
                "acquisition_date": "",
            }
        }

        # Apply schema mapping if provided
        if self._schema:
            for target_field, source_field in self._schema.items():
                if source_field in record:
                    record_data[target_field] = record[source_field]

        return record_data

    def get_metadata(self) -> dict:
        """Return metadata about this source."""
        return {
            "name": self.config.get("name", "manual"),
            "provider": "manual",
            "file_path": self.config.get("file_path", ""),
            "enabled": self.config.get("enabled", True),
        }

    def get_metadata_detailed(self) -> dict:
        """Get detailed metadata for reporting."""
        return {
            "source": self.config.get("name", "manual"),
            "provider": "manual",
            "file_path": self.config.get("file_path", ""),
            "text_column": self.config.get("text_column", "text"),
            "label_column": self.config.get("label_column", "category"),
            "original_category_column": self.config.get("original_category_column", "original_category"),
            "enabled": self.config.get("enabled", True),
        }