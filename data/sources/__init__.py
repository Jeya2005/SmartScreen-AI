# data/sources/__init__.py
"""
Data Sources Package for SmartScreen AI.

Provides a modular source-adapter architecture for streaming
tech-only resume data from various remote sources.
"""

from data.sources.registry import SourceRegistry, SourceConfig
from data.sources.base import SourceAdapter, ResumeRecord
from data.sources.huggingface import HuggingFaceAdapter
from data.sources.local import LocalFileAdapter
from data.sources.manual import ManualFileAdapter

__all__ = [
    "SourceRegistry",
    "SourceConfig",
    "SourceAdapter",
    "ResumeRecord",
    "HuggingFaceAdapter",
    "LocalFileAdapter",
    "ManualFileAdapter",
]