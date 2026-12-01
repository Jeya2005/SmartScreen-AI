# api/dependencies.py
import os
import sys
import tempfile
import importlib.util
import logging
import threading
from pathlib import Path
from typing import Optional, Tuple
from fastapi import Depends, HTTPException, UploadFile
import atexit

logger = logging.getLogger(__name__)

# Try to import magic, with fallback for Windows
try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False
    magic = None

_temp_files = []


def _cleanup_temp_files():
    for fp in _temp_files:
        try:
            if os.path.exists(fp):
                os.remove(fp)
        except OSError:
            pass


atexit.register(_cleanup_temp_files)

# Allowed MIME types for resume uploads
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'image/png',
    'image/jpeg',
}

# Magic byte signatures for file type validation
MAGIC_SIGNATURES = {
    'application/pdf': [b'%PDF'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': [b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'],  # ZIP-based (DOCX)
    'text/plain': [],  # No specific magic bytes for plain text
    'image/png': [b'\x89PNG\r\n\x1a\n'],
    'image/jpeg': [b'\xff\xd8\xff'],
}

# Maximum file size (16 MB)
MAX_FILE_SIZE = 16 * 1024 * 1024


def validate_file_content(file: UploadFile) -> tuple[bool, Optional[str]]:
    """
    Validate file content using magic bytes.
    Returns (is_valid, error_message).
    """
    header = file.file.read(8192)
    file.file.seek(0)  # Reset pointer so save_temp() can read the full file
    return validate_file_content_from_bytes(header, file.filename)


def validate_file_content_from_bytes(content: bytes, filename: str) -> tuple[bool, Optional[str]]:
    """
    Validate file content from bytes using magic bytes.
    Returns (is_valid, error_message).
    """
    header = content[:8192]
    
    if not header:
        return False, "Empty file"
    
    # Detect MIME type using python-magic if available
    mime_type = None
    if HAS_MAGIC and magic:
        try:
            mime_type = magic.from_buffer(header, mime=True)
        except Exception:
            pass
    
    # Fallback: basic extension check
    if not mime_type:
        ext = Path(filename).suffix.lower()
        mime_map = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.txt': 'text/plain',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
        }
        mime_type = mime_map.get(ext, 'application/octet-stream')
    
    if mime_type not in ALLOWED_MIME_TYPES:
        return False, f"Unsupported file type: {mime_type}"
    
    # Verify magic bytes for known types
    signatures = MAGIC_SIGNATURES.get(mime_type, [])
    if signatures:
        matched = any(header.startswith(sig) for sig in signatures)
        # For DOCX, check for PK header anywhere in the first chunk
        if mime_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
            matched = any(sig in header for sig in signatures)
        if not matched:
            return False, f"File content does not match declared type ({mime_type})"
    
    return True, None


def save_temp(uploaded_file: UploadFile) -> str:
    """Save uploaded file to temp location with streaming to handle large files."""
    suffix = Path(uploaded_file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        # Stream in chunks to avoid memory issues
        chunk_size = 1024 * 1024  # 1 MB chunks
        total_size = 0
        while True:
            chunk = uploaded_file.file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > MAX_FILE_SIZE:
                # Clean up partial file
                os.unlink(f.name)
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large: {total_size / (1024*1024):.2f} MB (max {MAX_FILE_SIZE / (1024*1024)} MB)",
                )
            f.write(chunk)
        fp = f.name
        # Note: services.py deletes the file immediately after processing via _cleanup().
        # Do NOT append to _temp_files here — that list only grows and is never pruned.
        return fp


_backend_cache = {
    "process_resume_file": None,
    "process_resume_batch": None,
    "reload_artifacts": None,
    "check_health": None,
    "error": None,
    # `loaded` is retained as a compatibility alias for module_loaded.
    "loaded": False,
    "module_loaded": False,
    "model_ready": False,
}
_backend_lock = threading.RLock()


def _import_services_module():
    """Import app/services.py directly without triggering app/__init__.py.

    Registered under a namespaced sys.modules key (not "services") to avoid
    clobbering the real `services/` package used by the Streamlit app.
    """
    services_path = Path(__file__).parent.parent / "app" / "services.py"
    spec = importlib.util.spec_from_file_location("app_services_internal", services_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["app_services_internal"] = module
    spec.loader.exec_module(module)
    return module


def load_backend() -> dict:
    """Import the processing module once and determine model readiness separately."""
    with _backend_lock:
        if _backend_cache["module_loaded"]:
            return dict(_backend_cache)

        try:
            services = _import_services_module()
            _backend_cache["process_resume_file"] = services.process_resume_file
            _backend_cache["process_resume_batch"] = services.process_resume_batch
            _backend_cache["reload_artifacts"] = services.reload_artifacts
            _backend_cache["check_health"] = services._check_health
            _backend_cache["error"] = None
            _backend_cache["loaded"] = True
            _backend_cache["module_loaded"] = True
            try:
                ready, _message = services._check_health()
                _backend_cache["model_ready"] = bool(ready)
            except Exception as exc:
                logger.error("Backend readiness check failed (%s)", type(exc).__name__)
                _backend_cache["model_ready"] = False
        except Exception as exc:
            logger.exception("FastAPI processing module initialization failed")
            _backend_cache["error"] = type(exc).__name__
            _backend_cache["loaded"] = False
            _backend_cache["module_loaded"] = False
            _backend_cache["model_ready"] = False

        return dict(_backend_cache)



def reset_backend_cache():
    """Invalidate module and readiness state before a controlled model reload."""
    with _backend_lock:
        _backend_cache["loaded"] = False
        _backend_cache["module_loaded"] = False
        _backend_cache["model_ready"] = False
        _backend_cache["error"] = None


def get_backend():
    backend = load_backend()
    module_loaded = backend.get("module_loaded", backend.get("loaded", False))
    if not module_loaded:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "Backend unavailable",
                "message": "The screening backend could not be initialized.",
                "hint": "Check server logs and verify the model installation.",
            },
        )
    if not backend.get("model_ready", False):
        raise HTTPException(
            status_code=503,
            detail={
                "error": "Model not ready",
                "message": "The screening model is not ready to process resumes.",
                "hint": "Verify model artifacts and backend configuration on the server.",
            },
        )
    return backend



async def validate_file_size(file: UploadFile, max_mb: int = 16) -> UploadFile:
    """Validate an upload in bounded chunks without retaining its full content."""
    max_bytes = max_mb * 1024 * 1024
    total_size = 0
    try:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds the maximum allowed size ({max_mb} MB)",
                )
    finally:
        await file.seek(0)
    return file


def get_device() -> str:
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"