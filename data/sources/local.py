# data/sources/local.py
"""
Local file adapter for the SmartScreen AI pipeline.

Provides access to local CSV/JSON/JSONL files with incremental
iteration and schema mapping.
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
class LocalSourceConfig:
    """Configuration for local file source."""
    file_path: str
    text_column: str = "text"
    label_column: str = "category"
    source_column: Optional[str] = None
    encoding: str = "utf-8"
    delimiter: str = ","
    skip_rows: int = 0
    chunk_size: int = 1000


class LocalFileAdapter(SourceAdapter):
    """
    Local file adapter for CSV/JSON/JSONL files.
    
    Provides incremental iteration over local files with
    schema mapping and incremental reading.
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.name = config.get("name", "local")
        self.enabled = config.get("enabled", True)
        
        # Parse local file config
        self.local_config = LocalSourceConfig(
            file_path=config.get("file_path", ""),
            text_column=config.get("text_column", "text"),
            label_column=config.get("label_column", "category"),
            source_column=config.get("source_column"),
            encoding=config.get("encoding", "utf-8"),
            delimiter=config.get("delimiter", ","),
            skip_rows=config.get("skip_rows", 0),
            chunk_size=config.get("chunk_size", 1000),
        )
        
        self._schema = config.get("schema_mapping", {})
        self._file_path = Path(config.get("file_path", ""))
        self._schema = config.get("schema_mapping", {})
    
    def iter_records(self) -> Iterator[dict]:
        """
        Iterate over records from the local file.
        
        Yields raw record dictionaries with standardized fields.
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
            logger.error(f"Failed to load local file {self._file_path}: {e}")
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
        with open(self._file_path, "r", encoding=self.config.get("encoding", "utf-8")) as f:
            # Skip rows if configured
            for _ in range(self.config.get("skip_rows", 0)):
                next(f, None)
            
            reader = csv.DictReader(f, delimiter=self.config.get("delimiter", ","))
            for idx, row in enumerate(reader):
                yield self._transform_record(row, idx)
    
    def _iter_json(self) -> Iterator[dict]:
        """Iterate over JSON/JSONL records."""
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
        """Transform a raw record into a standardized format."""
        # Extract text and label
        text = record.get(self.config.get("text_column", "text"), "")
        if not text or not isinstance(text, str):
            text = ""
        
        label = record.get(self.config.get("label_column", "category"), "")
        if not label or not isinstance(label, str):
            label = ""
        
        # Parse array strings in label (e.g., "['item1', 'item2']" -> first element)
        label = self._parse_array_string(label)
        
        if not label:
            label = ""
        
        # Determine source identifier
        source_col = self.config.get("source_column")
        source_id = record.get(source_col, "") if source_col else self.config.get("name", "local")
        
        # Build standardized record
        record_data = {
            "text": str(text).strip(),
            "category": str(label).strip(),
            "source": self.config.get("name", "local"),
            "original_category": str(label).strip(),
            "document_id": f"{self.config.get('name', 'local')}_{idx}",
            "dataset_version": f"local:v1",
            "source_url": "",
            "raw_metadata": {
                "source_file": self.config.get("file_path", ""),
                "original_index": idx,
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
            "name": self.config.get("name", "local"),
            "provider": "local",
            "file_path": self.config.get("file_path", ""),
            "enabled": self.config.get("enabled", True),
        }
    
    def get_metadata_detailed(self) -> dict:
        """Get detailed metadata for reporting."""
        return {
            "source": self.config.get("name", "local"),
            "provider": "local",
            "file_path": self.config.get("file_path", ""),
            "text_column": self.config.get("text_column", "text"),
            "label_column": self.config.get("label_column", "category"),
            "enabled": self.config.get("enabled", True),
        }