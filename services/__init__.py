# services/__init__.py
"""SmartScreen AI services package."""

from services.backend import (
    load_backend,
    save_temp,
    save_temp_bytes,
    cleanup_temp,
    check_health,
    load_model_meta,
    process_single,
    process_batch,
    process_zip,
)
from services.batch_processor import (
    BatchProcessor,
    BatchProgress,
    FileProgress,
    create_batch_processor,
    render_batch_progress,
)
from services.file_watcher import (
    get_file_watcher,
    watch_history_file,
    watch_model_meta_file,
    check_file_changes,
    auto_refresh_fragment,
)
from services.async_backend import (
    AsyncBackendProcessor,
    ProcessingStage,
    ProgressUpdate,
    ProgressCallback,
    create_async_processor,
    ModelReloader,
    get_model_reloader,
    reload_model_with_progress,
)

__all__ = [
    "load_backend",
    "save_temp",
    "save_temp_bytes",
    "cleanup_temp",
    "check_health",
    "load_model_meta",
    "process_single",
    "process_batch",
    "process_zip",
    "BatchProcessor",
    "BatchProgress",
    "FileProgress",
    "create_batch_processor",
    "render_batch_progress",
    "get_file_watcher",
    "watch_history_file",
    "watch_model_meta_file",
    "check_file_changes",
    "auto_refresh_fragment",
    "AsyncBackendProcessor",
    "ProcessingStage",
    "ProgressUpdate",
    "ProgressCallback",
    "create_async_processor",
    "ModelReloader",
    "get_model_reloader",
    "reload_model_with_progress",
]