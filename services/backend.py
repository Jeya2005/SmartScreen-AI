# services/backend.py
"""Backend service loader and utilities for SmartScreen AI.

Thin Streamlit-friendly wrapper around api.dependencies, so there's a single
source of truth for backend loading/reload logic shared by both the FastAPI
app and the Streamlit app (when run in the same process/import space).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Callable, Optional, Tuple

import streamlit as st

from api.dependencies import (
    load_backend as _load_backend_core,
    reset_backend_cache as _reset_backend_cache,
)
from core.temp_files import track, cleanup as _cleanup_temp


# ─── Backend Loader ──────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner="Loading AI model...")
def load_backend() -> Tuple[
    Optional[Callable], Optional[Callable], Optional[Callable], bool | str
]:
    """Load backend processing functions via the shared api.dependencies loader.

    Returns:
        Tuple of (process_resume_file, process_resume_batch, reload_artifacts, success_flag)
    """
    backend = _load_backend_core()
    module_loaded = backend.get("module_loaded", backend.get("loaded", False))
    if not module_loaded:
        return None, None, None, backend.get("error") or "Backend module unavailable"
    if not backend.get("model_ready", False):
        return None, None, None, "Model artifacts are not ready"
    return (
        backend["process_resume_file"],
        backend["process_resume_batch"],
        backend["reload_artifacts"],
        True,
    )


def reload_backend() -> bool:
    """Force a reload of backend artifacts, keeping Streamlit's cache in sync."""
    _reset_backend_cache()
    st.cache_resource.clear()  # drop Streamlit's cached tuple too
    _, _, _, ok = load_backend()
    return ok is True


# ─── Temp File Management ────────────────────────────────────────────────────────

def save_temp(uploaded_file) -> str:
    """Save uploaded file to a temporary location and track for cleanup.

    Args:
        uploaded_file: Streamlit UploadedFile object

    Returns:
        Path to temporary file
    """
    suffix = Path(uploaded_file.name).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        f.write(uploaded_file.read())
        fp = f.name
        track(fp)
        return fp


def save_temp_bytes(data: bytes, suffix: str = ".tmp") -> str:
    """Save raw bytes to a temporary file.

    Args:
        data: File bytes
        suffix: File extension

    Returns:
        Path to temporary file
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        f.write(data)
        fp = f.name
        track(fp)
        return fp


def cleanup_temp(fp: str) -> None:
    """Remove a specific temp file and stop tracking it."""
    _cleanup_temp(fp)


# ─── Health Check ────────────────────────────────────────────────────────────────

def check_health() -> Tuple[bool, str]:
    """Check backend health status, via the shared api.dependencies loader."""
    backend = _load_backend_core()
    if not backend.get("module_loaded", backend.get("loaded", False)):
        return False, backend.get("error") or "Backend module unavailable"
    check_fn = backend["check_health"]
    if check_fn is None:
        return False, "Health check function not available"
    try:
        return check_fn()
    except Exception as e:
        return False, f"Health check failed: {e}"


# ─── Model Metadata ──────────────────────────────────────────────────────────────

def load_model_meta() -> dict:
    """Load model training metadata."""
    meta_path = Path("models/artifacts/training_meta.json")
    if meta_path.exists():
        try:
            import json
            return json.loads(meta_path.read_text())
        except Exception:
            pass
    return {}


# ─── Processing Helpers ──────────────────────────────────────────────────────────

def process_single(
    uploaded_file,
    jd: str = "",
) -> dict:
    """Process a single resume file.

    Args:
        uploaded_file: Streamlit UploadedFile
        jd: Optional job description text

    Returns:
        Processing result dict
    """
    process_file, _, _, ok = load_backend()
    if not ok or process_file is None:
        return {"error": "Backend not available"}

    tmp_path = save_temp(uploaded_file)
    try:
        return process_file(tmp_path, jd)
    finally:
        cleanup_temp(tmp_path)


def process_batch(
    uploaded_files: list,
    jd: str = "",
    max_files: int = 50,
    max_workers: int = 4,
) -> list[dict]:
    """Stage Streamlit uploads then delegate to the canonical parallel pipeline."""
    _, process_batch_fn, _, ok = load_backend()
    selected_files = uploaded_files[:max_files]
    if not ok or process_batch_fn is None:
        return [{"error": "Backend not available"} for _ in selected_files]

    staged: list[tuple[str, str]] = []
    try:
        for upload in selected_files:
            staged.append((save_temp(upload), upload.name))
        paths = [path for path, _ in staged]
        results = process_batch_fn(paths, jd, max_workers=max_workers)
        display_names = {Path(path).name: name for path, name in staged}
        for result in results:
            temp_name = Path(str(result.get("filename", ""))).name
            result["_filename"] = display_names.get(temp_name, result.get("filename", ""))
            result["filename"] = result["_filename"]
        return results
    finally:
        for path, _ in staged:
            cleanup_temp(path)


def process_zip(
    zip_file,
    jd: str = "",
    max_files: int = 50,
    max_workers: int = 4,
) -> list[dict]:
    """Delegate ZIP screening to the shared progress-aware batch processor."""
    from services.batch_processor import create_batch_processor

    _, _, _, ok = load_backend()
    if not ok:
        return [{"error": "Backend not available"}]
    processor = create_batch_processor(max_workers=max_workers, max_files=max_files)
    return processor.process_zip(zip_file, jd)

