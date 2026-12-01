# data/sources/huggingface.py
"""
Hugging Face streaming adapter for the SmartScreen AI pipeline.

Provides streaming access to Hugging Face datasets with support for
streaming mode, revision pinning, and incremental iteration.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Iterator, Optional
from dataclasses import dataclass, field

from data.sources.base import SourceAdapter

logger = logging.getLogger(__name__)


@dataclass
class HFSourceConfig:
    """Configuration for Hugging Face dataset source."""
    dataset_id: str
    revision: str = "main"
    split: str = "train"
    text_column: str = "text"
    category_column: str = "category"
    id_column: Optional[str] = None
    title_column: Optional[str] = None
    skills_column: Optional[str] = None
    education_column: Optional[str] = None
    experience_column: Optional[str] = None
    streaming: bool = True
    config_name: Optional[str] = None
    download_mode: str = "reuse_dataset_if_exists"
    trust_remote_code: bool = False
    token: Optional[str] = None
    max_records: Optional[int] = None


class HuggingFaceAdapter(SourceAdapter):
    """
    Hugging Face dataset streaming adapter.

    Provides streaming access to Hugging Face datasets with
    incremental iteration, revision pinning, and schema mapping.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.name = config.get("name", "huggingface")

        # Parse HF-specific config
        self.hf_config = HFSourceConfig(
            dataset_id=config.get("dataset_id", ""),
            revision=config.get("revision", "main"),
            split=config.get("split", "train"),
            text_column=config.get("text_column", "text"),
            category_column=config.get("category_column", "category"),
            id_column=config.get("id_column"),
            title_column=config.get("title_column"),
            skills_column=config.get("skills_column"),
            education_column=config.get("education_column"),
            experience_column=config.get("experience_column"),
            streaming=config.get("streaming", True),
            config_name=config.get("config_name"),
            download_mode=config.get("download_mode", "reuse_dataset_if_exists"),
            trust_remote_code=config.get("trust_remote_code", False),
            token=config.get("token") or os.environ.get("HF_TOKEN"),
            max_records=config.get("max_records"),
        )

        self._dataset = None
        self._schema = config.get("schema_mapping", {})

    def iter_records(self) -> Iterator[dict]:
        """
        Iterate over records from the Hugging Face dataset.

        Yields raw record dictionaries with standardized fields.
        Uses lazy streaming - does not download the full dataset.
        """
        if not self.enabled:
            logger.warning(f"Source {self.name} is disabled")
            return

        if not self._validate_config():
            return

        try:
            import datasets
        except ImportError:
            logger.error("datasets library not installed. Install with: pip install datasets")
            return

        try:
            logger.info(
                f"Loading HF dataset: {self.hf_config.dataset_id} "
                f"(revision: {self.hf_config.revision}, split: {self.hf_config.split})"
            )

            # Prepare load_dataset kwargs
            load_kwargs = {
                "path": self.hf_config.dataset_id,
                "name": self.hf_config.config_name,
                "split": self.hf_config.split,
                "revision": self.hf_config.revision,
                "streaming": self.hf_config.streaming,
                "download_mode": self.hf_config.download_mode,
                "trust_remote_code": self.hf_config.trust_remote_code,
            }

            # Add token if provided
            if self.hf_config.token:
                load_kwargs["token"] = self.hf_config.token

            # Load dataset with streaming
            dataset = datasets.load_dataset(**load_kwargs)

            # Handle DatasetDict vs Dataset
            if isinstance(dataset, dict):
                # DatasetDict - use the configured split
                dataset = dataset.get(self.hf_config.split)
                if dataset is None:
                    available_splits = list(dataset.keys()) if dataset else "unknown"
                    raise ValueError(
                        f"Split '{self.hf_config.split}' not found in dataset. "
                        f"Available splits: {available_splits}"
                    )

            # Iterate over records lazily
            record_count = 0
            for idx, record in enumerate(dataset):
                # Check max_records limit
                if self.hf_config.max_records is not None:
                    if record_count >= self.hf_config.max_records:
                        logger.info(
                            f"Reached max_records limit ({self.hf_config.max_records}), "
                            f"stopping iteration"
                        )
                        break

                try:
                    yield self._transform_record(record, idx)
                    record_count += 1
                except Exception as e:
                    logger.warning(f"Failed to transform record {idx}: {e}")
                    continue

        except datasets.exceptions.DatasetNotFoundError as e:
            logger.error(f"HF dataset not found: {self.hf_config.dataset_id}")
            raise ValueError(f"Dataset not found: {self.hf_config.dataset_id}") from e

        except datasets.exceptions.DatasetGenerationError as e:
            if "gated" in str(e).lower() or "private" in str(e).lower():
                logger.error(
                    f"Authentication required for dataset: {self.hf_config.dataset_id}. "
                    f"Provide HF_TOKEN environment variable or token in config."
                )
                raise PermissionError(
                    f"Authentication required for dataset: {self.hf_config.dataset_id}"
                ) from e
            logger.error(f"Failed to generate dataset: {e}")
            raise

        except Exception as e:
            logger.error(f"Failed to load HF dataset {self.hf_config.dataset_id}: {e}")
            raise

    def _validate_config(self) -> bool:
        """Validate the adapter configuration."""
        if not self.hf_config.dataset_id:
            logger.error(f"Source {self.name}: No dataset_id specified")
            return False
        if not self.hf_config.text_column:
            logger.warning(f"Source {self.name}: No text_column specified, using 'text'")
        if not self.hf_config.category_column:
            logger.warning(
                f"Source {self.name}: No category_column specified, using 'category'"
            )
        return True

    def _transform_record(self, record: dict, idx: int) -> dict:
        """Transform a raw HF record into a standardized format."""
        # Extract text
        text = record.get(self.hf_config.text_column, "")
        if not text or not isinstance(text, str):
            text = ""

        # Extract category/label
        category = record.get(self.hf_config.category_column, "")
        if not category or not isinstance(category, str):
            category = ""

        # Generate stable document ID
        document_id = self._generate_document_id(record, idx)

        # Build standardized record
        record_data = {
            "text": str(text).strip(),
            "category": str(category).strip(),
            "source": self.name,
            "original_category": str(category).strip(),
            "document_id": document_id,
            "dataset_version": f"hf:{self.hf_config.revision}",
            "source_url": f"https://huggingface.co/datasets/{self.hf_config.dataset_id}",
            "raw_metadata": {
                "hf_dataset_id": self.hf_config.dataset_id,
                "hf_revision": self.hf_config.revision,
                "hf_split": self.hf_config.split,
                "hf_config_name": self.hf_config.config_name,
                "original_index": idx,
            },
        }

        # Add optional fields if configured and present in record
        if self.hf_config.title_column and self.hf_config.title_column in record:
            record_data["title"] = record[self.hf_config.title_column]

        if self.hf_config.skills_column and self.hf_config.skills_column in record:
            skills = record[self.hf_config.skills_column]
            if isinstance(skills, list):
                record_data["skills"] = skills
            elif isinstance(skills, str):
                # Try to parse as comma-separated or JSON
                import json
                try:
                    parsed = json.loads(skills)
                    if isinstance(parsed, list):
                        record_data["skills"] = parsed
                except (json.JSONDecodeError, TypeError):
                    record_data["skills"] = [s.strip() for s in skills.split(",") if s.strip()]

        if self.hf_config.education_column and self.hf_config.education_column in record:
            record_data["education"] = record[self.hf_config.education_column]

        if self.hf_config.experience_column and self.hf_config.experience_column in record:
            record_data["experience"] = record[self.hf_config.experience_column]

        # Apply schema mapping if provided
        if self._schema:
            for target_field, source_field in self._schema.items():
                if source_field in record:
                    record_data[target_field] = record[source_field]

        return record_data

    def _generate_document_id(self, record: dict, idx: int) -> str:
        """Generate a stable document ID for the record."""
        # Priority 1: Use configured id_column if present
        if self.hf_config.id_column and self.hf_config.id_column in record:
            id_val = record[self.hf_config.id_column]
            if id_val:
                return f"{self.hf_config.dataset_id.replace('/', '_')}_{id_val}"

        # Priority 2: Check for common ID fields in the record
        for id_field in ("id", "document_id", "uuid", "record_id", "_id"):
            if id_field in record and record[id_field]:
                return f"{self.hf_config.dataset_id.replace('/', '_')}_{record[id_field]}"

        # Priority 3: Use deterministic hash of text content
        text = record.get(self.hf_config.text_column, "")
        if text and isinstance(text, str):
            import hashlib
            text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
            return f"{self.hf_config.dataset_id.replace('/', '_')}_{text_hash}"

        # Fallback: Use dataset_id + index (stable for same revision/split)
        return f"{self.hf_config.dataset_id.replace('/', '_')}_{idx}"

    def get_metadata(self) -> dict:
        """Return metadata about this source."""
        return {
            "name": self.name,
            "provider": "huggingface",
            "dataset_id": self.hf_config.dataset_id,
            "revision": self.hf_config.revision,
            "split": self.hf_config.split,
            "config_name": self.hf_config.config_name,
            "streaming": self.hf_config.streaming,
            "enabled": self.enabled,
            "text_column": self.hf_config.text_column,
            "category_column": self.hf_config.category_column,
            "max_records": self.hf_config.max_records,
        }

    def get_metadata_detailed(self) -> dict:
        """Get detailed metadata for reporting."""
        return {
            "source": self.name,
            "provider": "huggingface",
            "dataset_id": self.hf_config.dataset_id,
            "revision": self.hf_config.revision,
            "split": self.hf_config.split,
            "config_name": self.hf_config.config_name,
            "text_column": self.hf_config.text_column,
            "category_column": self.hf_config.category_column,
            "id_column": self.hf_config.id_column,
            "title_column": self.hf_config.title_column,
            "skills_column": self.hf_config.skills_column,
            "education_column": self.hf_config.education_column,
            "experience_column": self.hf_config.experience_column,
            "streaming": self.hf_config.streaming,
            "download_mode": self.hf_config.download_mode,
            "trust_remote_code": self.hf_config.trust_remote_code,
            "max_records": self.hf_config.max_records,
            "enabled": self.enabled,
        }

    def validate_config(self) -> bool:
        """Validate the adapter configuration."""
        return self._validate_config()